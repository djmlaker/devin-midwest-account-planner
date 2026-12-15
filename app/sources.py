"""Fetchers for public data: SEC EDGAR (10-K, 10-Q, 8-K earnings releases, XBRL), Workday job boards, Google News RSS."""
import json
import os
import re
import time
import hashlib
import threading
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus

import warnings

import requests
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

DATA_DIR = os.environ.get("DATA_DIR", os.path.join(os.path.dirname(os.path.dirname(__file__)), "data"))
CACHE_DIR = os.path.join(DATA_DIR, "cache")
SEC_UA = os.environ.get("SEC_USER_AGENT", "Devin Account Planner research@cognition.ai")
CACHE_TTL = {"sec": 7 * 86400, "jobs": 86400, "news": 43200}

_sec_lock = threading.Lock()
_sec_last = [0.0]
_session = requests.Session()


def _cache_path(kind, key):
    h = hashlib.sha1(key.encode()).hexdigest()[:20]
    d = os.path.join(CACHE_DIR, kind)
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, h)


def _cached(kind, key, fetch, force=False):
    p = _cache_path(kind, key)
    if not force and os.path.exists(p) and time.time() - os.path.getmtime(p) < CACHE_TTL[kind]:
        with open(p, encoding="utf-8") as f:
            return f.read()
    body = fetch()
    if body is not None:
        with open(p, "w", encoding="utf-8") as f:
            f.write(body)
    return body


# ---------------------------------------------------------------- SEC EDGAR

def sec_get(url, force=False):
    def fetch():
        for attempt in range(4):
            with _sec_lock:  # SEC fair-access: stay well under 10 req/s
                wait = 0.15 - (time.time() - _sec_last[0])
                if wait > 0:
                    time.sleep(wait)
                _sec_last[0] = time.time()
            r = _session.get(url, headers={"User-Agent": SEC_UA, "Accept-Encoding": "gzip, deflate"}, timeout=60)
            if r.status_code == 200:
                return r.text
            if r.status_code in (429, 503):
                time.sleep(2 * (attempt + 1))
                continue
            r.raise_for_status()
        raise RuntimeError(f"SEC fetch failed: {url}")
    return _cached("sec", url, fetch, force)


def doc_url(cik, accession, doc):
    return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}/{doc}"


def recent_filings(cik, force=False):
    data = json.loads(sec_get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json", force))
    r = data["filings"]["recent"]
    rows = []
    for i in range(len(r["form"])):
        rows.append(dict(form=r["form"][i], accession=r["accessionNumber"][i], date=r["filingDate"][i],
                         doc=r["primaryDocument"][i], items=r.get("items", [""] * len(r["form"]))[i] or "",
                         description=r.get("primaryDocDescription", [""] * len(r["form"]))[i] or ""))
    return data, rows


def html_to_text(html):
    soup = BeautifulSoup(html, "lxml")
    for t in soup(["script", "style"]):
        t.decompose()
    for t in soup.find_all(style=re.compile(r"display:\s*none")):
        t.decompose()
    text = soup.get_text("\n")
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text


def earnings_exhibit(cik, filing):
    """Return (url, text) of the press-release exhibit (EX-99.x) attached to an 8-K item 2.02."""
    base = doc_url(cik, filing["accession"], "")
    idx = json.loads(sec_get(base + "index.json"))
    items = idx.get("directory", {}).get("item", [])
    cands = [i for i in items if re.search(r"ex[-_]?99|exhibit[-_]?99|ex99|dex99", i["name"], re.I) and i["name"].lower().endswith((".htm", ".html"))]
    if not cands:
        cands = [i for i in items if i["name"].lower().endswith((".htm", ".html")) and not i["name"].endswith("-index.htm")
                 and i["name"] != filing["doc"]] or [{"name": filing["doc"], "size": 0}]
    cands.sort(key=lambda i: -int(i.get("size") or 0))
    url = base + cands[0]["name"]
    return url, html_to_text(sec_get(url))


FACT_TAGS = {
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
                "RevenuesNetOfInterestExpense", "RevenueFromContractWithCustomerIncludingAssessedTax"],
    "net_income": ["NetIncomeLoss", "ProfitLoss"],
    "rnd": ["ResearchAndDevelopmentExpense", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "software_capex": ["PaymentsToDevelopSoftware", "PaymentsForSoftware"],
    "employees": ["NumberOfEmployees"],
}


def financials(cik):
    try:
        facts = json.loads(sec_get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json"))
    except Exception:
        return {}
    gaap = facts.get("facts", {}).get("us-gaap", {})
    out = {}
    for key, tags in FACT_TAGS.items():
        best = None
        for tag in tags:
            units = gaap.get(tag, {}).get("units", {})
            for unit, vals in units.items():
                for v in vals:
                    if v.get("form") not in ("10-K", "10-K/A") or v.get("fp") != "FY":
                        continue
                    if "start" in v and key not in ("employees",):
                        days = (datetime.fromisoformat(v["end"]) - datetime.fromisoformat(v["start"])).days
                        if days < 340 or days > 380:
                            continue
                    cand = (v["end"], v.get("filed", ""), v["val"])
                    if best is None or cand[:2] > best[:2]:
                        best = cand
        if best:
            out[key] = {"value": best[2], "period_end": best[0]}
    # previous-year revenue for growth
    if "revenue" in out:
        end = out["revenue"]["period_end"]
        prev = None
        for tag in FACT_TAGS["revenue"]:
            for vals in gaap.get(tag, {}).get("units", {}).values():
                for v in vals:
                    if v.get("form") in ("10-K", "10-K/A") and "start" in v:
                        days = (datetime.fromisoformat(v["end"]) - datetime.fromisoformat(v["start"])).days
                        dy = (datetime.fromisoformat(end) - datetime.fromisoformat(v["end"])).days
                        if 340 <= days <= 380 and 350 <= dy <= 380:
                            prev = v["val"]
        if prev:
            out["revenue_growth"] = out["revenue"]["value"] / prev - 1
    return out


# ---------------------------------------------------------------- Workday job boards

JOB_QUERIES = {
    "all": "",
    "software": "software engineer",
    "data": "data engineer",
    "cloud_devops": "cloud devops",
    "ai_ml": "machine learning",
    "security": "cybersecurity",
    "qa": "quality assurance automation",
    "legacy": "mainframe cobol",
    "erp": "SAP",
    "java_net": "java .net",
}
_wd_lock = threading.Lock()
_wd_last = [0.0]


def workday_search(tenant, cluster, site, text, limit=20, force=False):
    url = f"https://{tenant}.{cluster}.myworkdayjobs.com/wday/cxs/{tenant}/{site}/jobs"
    key = url + "|" + text

    def fetch():
        for attempt in range(5):
            with _wd_lock:
                wait = 1.2 - (time.time() - _wd_last[0])
                if wait > 0:
                    time.sleep(wait)
                _wd_last[0] = time.time()
            r = _session.post(url, json={"appliedFacets": {}, "limit": limit, "offset": 0, "searchText": text},
                              headers={"Content-Type": "application/json", "Accept": "application/json"}, timeout=20)
            if r.status_code == 200:
                return r.text
            if r.status_code == 429:
                time.sleep(10 * (attempt + 1))
                continue
            return None
        return None
    body = _cached("jobs", key, fetch, force)
    return json.loads(body) if body else None


def jobs_profile(company, force=False):
    wd = company.get("workday")
    if not wd:
        return None
    tenant, cluster, site = wd
    board = f"https://{tenant}.{cluster}.myworkdayjobs.com/{site}"
    out = {"board": board, "counts": {}, "postings": []}
    seen = set()
    for key, q in JOB_QUERIES.items():
        try:
            res = workday_search(tenant, cluster, site, q, force=force)
        except Exception:
            res = None
        if res is None:
            if key == "all":
                return None
            continue
        total = res.get("total", 0)
        if key == "all" and total == 0:
            return None
        out["counts"][key] = total
        if key != "all":
            for p in res.get("jobPostings", [])[:20]:
                t = p.get("title", "")
                if t in seen:
                    continue
                seen.add(t)
                out["postings"].append({"title": t, "location": p.get("locationsText", ""), "posted": p.get("postedOn", ""),
                                        "category": key, "url": board + p.get("externalPath", "")})
    # Workday falls back to returning every posting when a keyword query doesn't parse; drop those categories.
    total_all = out["counts"].get("all", 0)
    bad = {k for k, v in out["counts"].items() if k != "all" and total_all >= 50 and v >= 0.9 * total_all}
    for k in bad:
        del out["counts"][k]
    out["postings"] = [p for p in out["postings"] if p["category"] not in bad]
    return out


# ---------------------------------------------------------------- News (technology announcements)

NEWS_NOISE = re.compile(r"\bstock\b|shares? (of|in|up|down|rise|fall|slip|jump|drop)|price target|\brating\b|downgrade|upgrade[sd]? (to|by)|"
                        r"\bstake\b|\bshares\b|holdings? (in|of)|position in|\bsells?\b .* shares|\bbuys?\b .* shares|dividend|\bETF\b|options? (activity|trading)|"
                        r"\bearnings (call|preview|beat|miss)|quarterly (report|results)|Q[1-4] (results|earnings)|analyst|valuation|undervalued|overvalued|"
                        r"Xetra|NYSE:|NASDAQ:|stock market|portfolio|investors? (buy|sell)", re.I)


def news(company, force=False):
    from .companies import NEWS_ALIAS
    name, must = NEWS_ALIAS.get(company["id"], (company["name"], None))
    q = f'"{name}" (AI OR "artificial intelligence" OR cloud OR digital OR technology OR software OR data OR cybersecurity OR modernization OR platform OR automation) when:1y'
    url = f"https://news.google.com/rss/search?q={quote_plus(q)}&hl=en-US&gl=US&ceid=US:en"

    def fetch():
        for attempt in range(3):
            r = _session.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
            if r.status_code == 200:
                return r.text
            time.sleep(3 * (attempt + 1))
        return None
    body = _cached("news", url, fetch, force)
    if not body:
        return []
    items = []
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        return []
    if must is None:
        short = re.sub(r"[^a-z0-9 ]", "", name.lower())
        must = [" ".join([t for t in short.split() if t not in ("inc", "corp", "group", "the", "company", "co")][:2])]
    for it in root.iter("item"):
        title = it.findtext("title") or ""
        src = it.findtext("source") or ""
        try:
            dt = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc)
        except Exception:
            dt = None
        if NEWS_NOISE.search(title):
            continue
        low = re.sub(r"[^a-z0-9 ]", "", title.lower().replace("’", "'"))
        if not any(re.sub(r"[^a-z0-9 ]", "", m) in low for m in must):
            continue
        items.append({"title": re.sub(r"\s+-\s+[^-]+$", "", title), "source": src, "url": it.findtext("link"),
                      "date": dt.date().isoformat() if dt else None})
    items.sort(key=lambda x: x["date"] or "", reverse=True)
    return items[:40]
