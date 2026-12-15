"""Ingestion pipeline: fetch public sources for every account, analyze, score, rank and persist."""
import json
import os
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from . import sources
from .analyze import split_sections, extract_executives, build_raw_account, score_accounts, build_plan
from .companies import COMPANIES, BY_ID

OUT_DIR = os.path.join(sources.DATA_DIR, "accounts")
RAW_DIR = os.path.join(sources.DATA_DIR, "raw")
STATUS = {"running": False, "done": 0, "total": 0, "current": [], "errors": {}, "started": None, "finished": None, "log": []}
_lock = threading.Lock()


def _log(msg):
    with _lock:
        STATUS["log"] = (STATUS["log"] + [f"{datetime.now().strftime('%H:%M:%S')} {msg}"])[-200:]
    print(msg, flush=True)


def fetch_company(c, force=False):
    docs, fin, execs = [], {}, []
    cov = {"sec": False, "earnings": False, "tenq": False, "jobs": False, "news": False}
    if c.get("cik"):
        _, rows = sources.recent_filings(c["cik"], force)
        tenk = next((r for r in rows if r["form"] in ("10-K", "10-K405")), None)
        if tenk:
            url = sources.doc_url(c["cik"], tenk["accession"], tenk["doc"])
            text = sources.html_to_text(sources.sec_get(url))
            docs.append(dict(type="10-K", title=f"Form 10-K ({tenk['date']})", date=tenk["date"], url=url, chars=len(text),
                             sections=split_sections(text, "10-K")))
            execs = extract_executives(text)
            cov["sec"] = True
        tenq = next((r for r in rows if r["form"] == "10-Q"), None)
        if tenq and (not tenk or tenq["date"] > tenk["date"]):
            url = sources.doc_url(c["cik"], tenq["accession"], tenq["doc"])
            text = sources.html_to_text(sources.sec_get(url))
            docs.append(dict(type="10-Q", title=f"Form 10-Q ({tenq['date']})", date=tenq["date"], url=url, chars=len(text),
                             sections=[s for s in split_sections(text, "10-Q") if s[0] != "Other"] or [("Other", text)]))
            cov["tenq"] = True
        ers = [r for r in rows if r["form"] == "8-K" and "2.02" in r["items"]][:2]
        for er in ers:
            try:
                url, text = sources.earnings_exhibit(c["cik"], er)
                docs.append(dict(type="Earnings", title=f"Earnings release, 8-K ({er['date']})", date=er["date"], url=url,
                                 chars=len(text), sections=[("Earnings release", text)]))
                cov["earnings"] = True
            except Exception as e:
                _log(f"{c['id']}: earnings exhibit failed: {e}")
        fin = sources.financials(c["cik"])
    jobs = None
    try:
        jobs = sources.jobs_profile(c, force)
        cov["jobs"] = bool(jobs)
    except Exception as e:
        _log(f"{c['id']}: jobs failed: {e}")
    try:
        news_items = sources.news(c, force)
        cov["news"] = bool(news_items)
    except Exception as e:
        news_items = []
        _log(f"{c['id']}: news failed: {e}")
    cov["confidence"] = round((0.45 * cov["sec"] + 0.2 * cov["earnings"] + 0.1 * cov["tenq"] + 0.15 * cov["jobs"] + 0.1 * cov["news"]), 2)
    raw = build_raw_account(c, docs, fin, jobs, news_items, execs, cov)
    raw["fetched_at"] = datetime.now(timezone.utc).isoformat()
    os.makedirs(RAW_DIR, exist_ok=True)
    with open(os.path.join(RAW_DIR, f"{c['id']}.json"), "w") as f:
        json.dump(raw, f)
    return raw


def load_raws():
    raws = []
    for c in COMPANIES:
        p = os.path.join(RAW_DIR, f"{c['id']}.json")
        if os.path.exists(p):
            with open(p) as f:
                r = json.load(f)
            r["company"] = c  # keep config current
            raws.append(r)
    return raws


def rebuild_outputs():
    raws = load_raws()
    if not raws:
        return
    scores = score_accounts(raws)
    os.makedirs(OUT_DIR, exist_ok=True)
    summary = []
    for r in raws:
        cid = r["company"]["id"]
        sc = scores[cid]
        plan = build_plan(r, sc)
        acct = dict(company=r["company"], score=sc, plan=plan, financials=r["financials"], jobs=r["jobs"], news=r["news"],
                    executives=r["executives"], coverage=r["coverage"], documents=r["documents"], investments=r["investments"],
                    programs=r["programs"], fetched_at=r.get("fetched_at"), universe=len(raws))
        with open(os.path.join(OUT_DIR, f"{cid}.json"), "w") as f:
            json.dump(acct, f)
        jc = (r["jobs"] or {}).get("counts", {})
        summary.append(dict(id=cid, name=r["company"]["name"], state=r["company"]["state"], hq=r["company"]["hq"],
                            industry=r["company"]["industry"], f500_rank=r["company"].get("rank"), ticker=r["company"].get("ticker"),
                            score=sc["score"], rank=sc["rank"], tier=sc["tier"], breakdown=sc["breakdown"],
                            revenue=(r["financials"] or {}).get("revenue", {}).get("value"),
                            top_initiative=plan["initiatives"][0]["label"] if plan["initiatives"] else None,
                            top_use_case=plan["use_cases"][0]["name"] if plan["use_cases"] else None,
                            use_cases=[u["name"] for u in plan["use_cases"][:3]],
                            themes=sc["theme_pct"], tech_jobs=jc.get("software"), total_jobs=jc.get("all"),
                            eng_estimated=sc["eng_estimated"], confidence=r["coverage"]["confidence"], coverage=r["coverage"],
                            news_recent=r["news_recent"]))
    summary.sort(key=lambda x: x["rank"])
    with open(os.path.join(sources.DATA_DIR, "summary.json"), "w") as f:
        json.dump({"generated_at": datetime.now(timezone.utc).isoformat(), "accounts": summary}, f)


def run(ids=None, force=False, workers=4):
    targets = [BY_ID[i] for i in ids] if ids else COMPANIES
    with _lock:
        if STATUS["running"]:
            return False
        STATUS.update(running=True, done=0, total=len(targets), current=[], errors={},
                      started=datetime.now(timezone.utc).isoformat(), finished=None)

    def one(c):
        with _lock:
            STATUS["current"].append(c["name"])
        t = time.time()
        try:
            fetch_company(c, force)
            _log(f"{c['id']}: ok ({time.time() - t:.0f}s)")
        except Exception as e:
            STATUS["errors"][c["id"]] = str(e)
            _log(f"{c['id']}: FAILED {e}")
            traceback.print_exc()
        finally:
            with _lock:
                STATUS["current"].remove(c["name"])
                STATUS["done"] += 1
    try:
        with ThreadPoolExecutor(workers) as ex:
            list(ex.map(one, targets))
        rebuild_outputs()
    finally:
        with _lock:
            STATUS.update(running=False, finished=datetime.now(timezone.utc).isoformat())
    return True


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--rebuild" in sys.argv:
        rebuild_outputs()
    else:
        run(args or None, force="--force" in sys.argv)
