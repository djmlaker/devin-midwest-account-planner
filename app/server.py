"""FastAPI server: JSON API over generated account plans + the static dashboard."""
import json
import os
import re
import threading
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import ingest, sources
from .analyze import WEIGHTS, plan_markdown
from .companies import BY_ID, COMPANIES
from .taxonomy import PERSONAS, THEMES, USE_CASES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "static")
REFRESH_HOURS = float(os.environ.get("REFRESH_HOURS", "24"))
ALLOW_REFRESH = os.environ.get("ALLOW_REFRESH", "1") == "1"
INGEST_WORKERS = int(os.environ.get("INGEST_WORKERS", "4"))
THEME_RX = {k: re.compile(v["kw"], re.I) for k, v in THEMES.items()}



@asynccontextmanager
async def lifespan(_app):
    threading.Thread(target=_scheduler, daemon=True).start()
    yield


app = FastAPI(title="Devin Account Planner", lifespan=lifespan)


def _read(path):
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def _account(cid):
    if cid not in BY_ID:
        raise HTTPException(404, "Unknown account")
    a = _read(os.path.join(ingest.OUT_DIR, f"{cid}.json"))
    if not a:
        raise HTTPException(404, "Account not ingested yet")
    a["news"] = [n for n in a.get("news", []) if not sources.NEWS_NOISE.search(n.get("title", ""))]
    for n in a["news"]:
        n["themes"] = [k for k, rx in THEME_RX.items() if rx.search(n.get("title", ""))]
    return a


@app.get("/api/summary")
def summary():
    s = _read(os.path.join(sources.DATA_DIR, "summary.json")) or {"generated_at": None, "accounts": []}
    have = {a["id"] for a in s["accounts"]}
    s["pending"] = [dict(id=c["id"], name=c["name"], state=c["state"], f500_rank=c["rank"])
                    for c in COMPANIES if c["id"] not in have]
    return s


@app.get("/api/meta")
def meta():
    return dict(
        weights=WEIGHTS,
        themes={k: dict(label=v["label"], kind=v["kind"]) for k, v in THEMES.items()},
        use_cases={k: v["name"] for k, v in USE_CASES.items()},
        personas={k: p["role"] for k, p in PERSONAS.items()},
        states={"MN": "Minnesota", "IL": "Illinois", "WI": "Wisconsin", "IA": "Iowa"},
        universe=len(COMPANIES),
        refresh_hours=REFRESH_HOURS,
        allow_refresh=ALLOW_REFRESH,
    )


@app.get("/api/accounts/{cid}")
def account(cid: str):
    return _account(cid)


@app.get("/api/accounts/{cid}/plan.md", response_class=PlainTextResponse)
def account_md(cid: str):
    a = _account(cid)
    return PlainTextResponse(plan_markdown(a), headers={
        "Content-Disposition": f'attachment; filename="{cid}-devin-account-plan.md"'})


@app.get("/api/status")
def status():
    st = dict(ingest.STATUS)
    st["log"] = st.get("log", [])[-30:]
    return st


class RefreshReq(BaseModel):
    ids: list[str] | None = None
    force: bool = False


@app.post("/api/refresh")
def refresh(req: RefreshReq, bg: BackgroundTasks):
    if not ALLOW_REFRESH:
        raise HTTPException(403, "Manual refresh is disabled on this deployment; data refreshes automatically.")
    if ingest.STATUS["running"]:
        return {"started": False, "reason": "A refresh is already running"}
    ids = [i for i in (req.ids or []) if i in BY_ID] or None
    bg.add_task(ingest.run, ids, req.force, INGEST_WORKERS)
    return {"started": True}


def _scheduler():
    while True:
        time.sleep(60)
        s = _read(os.path.join(sources.DATA_DIR, "summary.json")) or {}
        ts = s.get("generated_at")
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(ts)).total_seconds() / 3600 if ts else 1e9
        if REFRESH_HOURS > 0 and age >= REFRESH_HOURS and not ingest.STATUS["running"]:
            ingest.run(force=True, workers=INGEST_WORKERS)


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"))


app.mount("/static", StaticFiles(directory=STATIC), name="static")
