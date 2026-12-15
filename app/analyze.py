"""Turn raw public documents into initiatives, Devin use cases, scores and outreach."""
import math
import re
from collections import defaultdict
from datetime import date, datetime

from .taxonomy import (THEMES, INVEST_VERBS, BOILERPLATE, USE_CASES, THEME_TO_USE_CASES, JOB_TO_USE_CASES,
                       industry_profile, PERSONAS, THEME_QUESTIONS, QUALIFYING_QUESTIONS)

THEME_RX = {k: re.compile(v["kw"], re.I) for k, v in THEMES.items()}
INVEST_RX = re.compile(INVEST_VERBS, re.I)
BOILER_RX = re.compile(BOILERPLATE, re.I)
MONEY_RX = re.compile(r"\$\s?\d[\d,.]*\s?(million|billion)", re.I)
SECTION_WEIGHT = {"Business": 1.0, "MD&A": 1.0, "Cybersecurity": 0.6, "Risk factors": 0.35, "Earnings release": 1.3,
                  "Quarterly MD&A": 1.0, "Other": 0.5}

# ---------------------------------------------------------------- text helpers

ITEM_RX = re.compile(r"^\s*item\s+(\d{1,2}[abc]?)\s*[.:\-–—]?\s*(.{0,80})$", re.I | re.M)
SECTION_NAMES = {"1": "Business", "1a": "Risk factors", "1c": "Cybersecurity", "7": "MD&A", "2": "MD&A"}


def split_sections(text, form="10-K"):
    marks = [(m.start(), m.group(1).lower()) for m in ITEM_RX.finditer(text)]
    body = []
    for i, (pos, item) in enumerate(marks):
        nxt = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        if nxt - pos > 1500:
            body.append((pos, nxt, item))
    out = []
    for s, e, item in body:
        if form == "10-Q":
            name = "Quarterly MD&A" if item == "2" else "Other"
        else:
            name = SECTION_NAMES.get(item, "Other") if item != "2" else "Other"
        out.append((name, text[s:e]))
    if not out:
        out = [("Other", text)]
    return out


def sentences(text):
    text = re.sub(r"\s*\n\s*", " \n ", text)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z“\"(])|\s\n\s(?=[A-Z•●◦])", text)
    out = []
    for p in parts:
        p = re.sub(r"\s+", " ", p).strip(" •●◦-")
        if 60 <= len(p) <= 480 and sum(c.isalpha() for c in p) > 0.6 * len(p):
            out.append(p)
    return out


def extract_executives(text):
    execs = []
    for m in re.finditer(r"(information about our executive officers|executive officers of the (registrant|company)|our executive officers|executive officers)\s*\n", text, re.I):
        window = text[m.end(): m.end() + 12000]
        if window.count("Chief") < 2:
            continue
        lines = [l.strip() for l in window.split("\n") if l.strip()]
        name_rx = re.compile(r"^([A-Z][a-zA-Z'’\-]+(?:\s+(?:[A-Z]\.|[A-Z][a-zA-Z'’\-]+|de|van|von|del)){1,3})(?:,\s*(?:Jr\.|Sr\.|III|II))?$")
        inline_rx = re.compile(r"^([A-Z][a-zA-Z'’.\-]+(?:\s+[A-Z][a-zA-Z'’.\-]+){1,3}),?\s+(\d{2}),?\s+(.{8,200})$")
        title_rx = re.compile(r"(chief|president|officer|vice president|treasurer|controller|counsel|chair)", re.I)
        for i, l in enumerate(lines):
            if len(execs) >= 20:
                break
            mi = inline_rx.match(l)
            if mi and title_rx.search(mi.group(3)):
                execs.append({"name": mi.group(1), "title": _clean_title(mi.group(3))})
                continue
            mn = name_rx.match(l)
            if mn and len(l) < 40 and not title_rx.search(l) and l.lower() not in ("name", "age"):
                for nxt in lines[i + 1:i + 4]:
                    if title_rx.search(nxt):
                        execs.append({"name": mn.group(1), "title": _clean_title(nxt)})
                        break
        if len(execs) >= 3:
            break
        execs = []
    seen, uniq = set(), []
    for e in execs:
        if e["name"] not in seen and len(e["title"]) > 5:
            seen.add(e["name"])
            uniq.append(e)
    return uniq


def _clean_title(t):
    t = re.split(r"\s+(since|from|effective|beginning|\(since)\s", t)[0]
    t = re.split(r"[.;]\s", t)[0]
    return t.strip(" ,.;")[:120]


# ---------------------------------------------------------------- per-account analysis

THEME_INDUSTRY = {"energy": r"utilit|energy|machinery|automation|chemical", "products": r"machinery|automation|industrial|technology|medical|communications"}


def analyze_documents(docs, industry=""):
    """docs: list of {type, title, date, url, sections:[(name,text)]}. Returns theme evidence and stats."""
    theme_score = defaultdict(float)
    theme_hits = defaultdict(list)
    investments, programs = [], {}
    seen = set()
    for doc in docs:
        for sec_name, sec_text in doc["sections"]:
            w_sec = SECTION_WEIGHT.get(sec_name, 0.5)
            for s in sentences(sec_text):
                key = s[:90].lower()
                if key in seen:
                    continue
                seen.add(key)
                boiler = bool(BOILER_RX.search(s))
                invest = bool(INVEST_RX.search(s))
                matched = [k for k, rx in THEME_RX.items() if rx.search(s)]
                if not matched:
                    continue
                w = w_sec * (0.4 if boiler else 1.0) * (1.5 if invest else 1.0)
                for k in matched:
                    n = len(THEME_RX[k].findall(s))
                    wk = w if (k not in THEME_INDUSTRY or re.search(THEME_INDUSTRY[k], industry, re.I)) else w * 0.3
                    theme_score[k] += wk * min(n, 3)
                    theme_hits[k].append({"text": s, "weight": round(w * min(n, 3) + (0.5 if MONEY_RX.search(s) else 0), 2),
                                          "source": doc["title"], "type": doc["type"], "date": doc["date"], "url": doc["url"], "section": sec_name})
                if MONEY_RX.search(s) and invest and not boiler and any(k in matched for k in ("ai", "cloud", "legacy", "erp", "data", "security", "devex", "digital", "products", "supply")):
                    investments.append({"text": s, "source": doc["title"], "date": doc["date"], "url": doc["url"], "themes": matched})
                for pm in re.finditer(r"\b(?:our|the)\s+((?:[A-Z][\w&'’\-]+\s){1,4})(initiative|program|programme|strategy|transformation|plan|platform)\b", s):
                    name = pm.group(1).strip()
                    if len(name) > 3 and not re.match(r"^(Company|Board|Plan|Credit|Notes|Agreement|Term|Revolving|Senior|Corporation|Inc|Our|The|U\.S|United|Federal|Annual|Common|Stock|Pension|Employee|Retirement|Securities|Exchange|Act)\b", name):
                        p = programs.setdefault(name + " " + pm.group(2).lower(), {"name": name + " " + pm.group(2).lower(), "count": 0, "example": s, "source": doc["title"], "url": doc["url"]})
                        p["count"] += 1
    for k in theme_hits:
        theme_hits[k].sort(key=lambda h: -h["weight"])
    investments.sort(key=lambda x: -len(x["themes"]))
    progs = sorted([p for p in programs.values() if p["count"] >= 2], key=lambda p: -p["count"])[:8]
    return dict(theme_score=dict(theme_score), theme_hits=theme_hits, investments=investments[:10], programs=progs)


def analyze_news(items):
    score = defaultdict(float)
    hits = defaultdict(list)
    for it in items:
        for k, rx in THEME_RX.items():
            if rx.search(it["title"]):
                score[k] += 2.0
                hits[k].append(it)
    return dict(score), hits


def recent_count(items, days):
    today = date.today()
    n = 0
    for it in items:
        if it.get("date"):
            if (today - date.fromisoformat(it["date"])).days <= days:
                n += 1
    return n


def build_raw_account(company, docs, fin, jobs, news_items, execs, coverage):
    a = analyze_documents(docs, company["industry"])
    news_score, news_hits = analyze_news(news_items)
    combined = defaultdict(float)
    for k, v in a["theme_score"].items():
        combined[k] += v
    for k, v in news_score.items():
        combined[k] += v
    job_counts = (jobs or {}).get("counts", {})
    job_theme = {"ai": "ai_ml", "cloud": "cloud_devops", "legacy": "legacy", "erp": "erp", "data": "data", "security": "security", "devex": "software"}
    for th, jk in job_theme.items():
        if job_counts.get(jk):
            combined[th] += 3 * math.log1p(job_counts[jk])
    return dict(company=company, financials=fin, jobs=jobs, news=news_items, executives=execs, coverage=coverage,
                documents=[{k: d[k] for k in ("type", "title", "date", "url", "chars")} for d in docs],
                theme_raw=dict(combined), theme_hits={k: v[:8] for k, v in a["theme_hits"].items()},
                news_hits={k: v[:5] for k, v in news_hits.items()}, investments=a["investments"], programs=a["programs"],
                news_recent=recent_count(news_items, 120))


# ---------------------------------------------------------------- cross-account scoring

def _pct(values):
    """Map dict id->value to id->0..100 percentile."""
    items = sorted(values.items(), key=lambda kv: kv[1])
    n = len(items)
    out = {}
    for i, (k, v) in enumerate(items):
        # ties share the lowest rank
        j = i
        while j > 0 and items[j - 1][1] == v:
            j -= 1
        out[k] = 100.0 * j / max(n - 1, 1)
    return out


WEIGHTS = {"engineering_scale": 0.25, "modernization": 0.25, "ai_digital": 0.20, "capacity": 0.15, "urgency": 0.15}
COMPONENT_LABELS = {"engineering_scale": "Engineering scale", "modernization": "Modernization pressure",
                    "ai_digital": "AI & digital intent", "capacity": "Budget capacity", "urgency": "Urgency & catalysts"}


def score_accounts(raws):
    ids = [r["company"]["id"] for r in raws]
    by = {r["company"]["id"]: r for r in raws}
    rev = {}
    for i in ids:
        r = by[i]
        v = (r["financials"] or {}).get("revenue", {}).get("value")
        rev[i] = v if v else r["company"].get("rank_revenue_est", 0)
    # engineering scale: tech job postings; impute when no board
    eng_obs = {}
    for i in ids:
        j = by[i]["jobs"]
        if j and j.get("counts"):
            c = j["counts"]
            eng_obs[i] = math.log1p(sum(c.get(k, 0) for k in ("software", "data", "cloud_devops", "ai_ml", "security", "qa")))
    intens = {i: industry_profile(by[i]["company"]["industry"])["intensity"] for i in ids}
    if eng_obs:
        # simple model: eng ~ a + b*log(revenue) + c*intensity, fit on observed
        xs = [(math.log(max(rev[i], 1e9)), intens[i], eng_obs[i]) for i in eng_obs]
        mean_e = sum(x[2] for x in xs) / len(xs)
        mean_r = sum(x[0] for x in xs) / len(xs)
        mean_t = sum(x[1] for x in xs) / len(xs)
    eng, eng_est = {}, {}
    for i in ids:
        if i in eng_obs:
            eng[i] = eng_obs[i]
            eng_est[i] = False
        else:
            base = mean_e if eng_obs else 0
            eng[i] = base + 0.6 * (math.log(max(rev[i], 1e9)) - (mean_r if eng_obs else 0)) + 2.0 * (intens[i] - (mean_t if eng_obs else 0))
            eng_est[i] = True
    tr = {i: by[i]["theme_raw"] for i in ids}

    def t(i, *ks):
        return sum(math.log1p(tr[i].get(k, 0)) for k in ks)
    modern = {i: t(i, "legacy", "cloud", "erp") + 0.5 * t(i, "security") for i in ids}
    aidig = {i: t(i, "ai", "data", "digital") + 0.5 * t(i, "products") for i in ids}
    cap = {}
    for i in ids:
        f = by[i]["financials"] or {}
        tech_spend = sum((f.get(k) or {}).get("value", 0) or 0 for k in ("rnd", "software_capex"))
        cap[i] = math.log(max(rev[i], 1e9)) + 0.15 * math.log1p(tech_spend / 1e6) + 1.5 * intens[i]
    urg = {}
    for i in ids:
        f = by[i]["financials"] or {}
        growth = f.get("revenue_growth")
        pressure = 0.6 if (growth is not None and growth < 0) else 0
        urg[i] = t(i, "cost", "mna", "regulatory") + 0.5 * t(i, "security") + 0.4 * math.log1p(by[i]["news_recent"]) + pressure
    comps = {"engineering_scale": _pct(eng), "modernization": _pct(modern), "ai_digital": _pct(aidig), "capacity": _pct(cap), "urgency": _pct(urg)}
    results = {}
    for i in ids:
        breakdown = {k: round(comps[k][i], 1) for k in WEIGHTS}
        total = sum(WEIGHTS[k] * breakdown[k] for k in WEIGHTS)
        # coverage penalty: thin public data lowers confidence, not the opportunity; small nudge only
        conf = by[i]["coverage"]["confidence"]
        total = total * (0.92 + 0.08 * conf)
        results[i] = dict(score=round(total, 1), breakdown=breakdown, eng_estimated=eng_est[i], revenue_used=rev[i])
    ranked = sorted(ids, key=lambda i: -results[i]["score"])
    for n, i in enumerate(ranked, 1):
        s = results[i]["score"]
        results[i]["rank"] = n
        results[i]["tier"] = "Tier 1" if s >= 65 else ("Tier 2" if s >= 45 else "Tier 3")
    # theme strengths (0-100 within account set, per theme)
    theme_pct = {k: _pct({i: tr[i].get(k, 0) for i in ids}) for k in THEMES}
    for i in ids:
        results[i]["theme_pct"] = {k: round(theme_pct[k][i], 1) for k in THEMES}
    return results


# ---------------------------------------------------------------- plan generation

def _fmt_money(v):
    if v is None:
        return "n/a"
    if abs(v) >= 1e9:
        return f"${v / 1e9:,.1f}B"
    if abs(v) >= 1e6:
        return f"${v / 1e6:,.0f}M"
    return f"${v:,.0f}"


def _short(s, n=230):
    s = s.strip()
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(" ", 1)[0]
    return cut + "…"


def _source_label(h):
    t = h.get("type")
    d = h.get("date") or ""
    if t == "10-K":
        return f"10-K filed {d}"
    if t == "10-Q":
        return f"10-Q filed {d}"
    if t == "Earnings":
        return f"earnings release ({d})"
    return h.get("source", "public source")


def build_plan(raw, sc):
    c = raw["company"]
    prof = industry_profile(c["industry"])
    tp = sc["theme_pct"]
    tr = raw["theme_raw"]
    # initiatives: themes ranked by blend of within-account weight and cross-account percentile
    tot = sum(tr.values()) or 1
    theme_rank = sorted(THEMES, key=lambda k: -(0.5 * tp[k] + 50 * tr.get(k, 0) / tot * 4))
    initiatives = []
    for k in theme_rank:
        if tr.get(k, 0) <= 0:
            continue
        ev = raw["theme_hits"].get(k, [])[:4]
        nw = raw["news_hits"].get(k, [])[:3]
        strength = round(0.6 * tp[k] + 40 * min(1, tr.get(k, 0) / tot * 4), 1)
        if strength < 15 and initiatives:
            continue
        initiatives.append(dict(theme=k, label=THEMES[k]["label"], kind=THEMES[k]["kind"], strength=strength,
                                evidence=ev, news=nw))
    business = [i for i in initiatives if i["kind"] == "business"][:5]
    engineering = [i for i in initiatives if i["kind"] == "engineering"][:5]
    top_themes = [i["theme"] for i in initiatives[:6]]

    # use cases
    ucs = defaultdict(float)
    reasons = defaultdict(list)
    for i in initiatives[:8]:
        for uc, w in THEME_TO_USE_CASES[i["theme"]]:
            ucs[uc] += w * i["strength"]
            if i["label"] not in reasons[uc]:
                reasons[uc].append(i["label"])
    jc = (raw["jobs"] or {}).get("counts", {})
    for jk, uc in JOB_TO_USE_CASES.items():
        if jc.get(jk):
            ucs[uc] += 6 * math.log1p(jc[jk])
            reasons[uc].append(f"{jc[jk]:,} open '{jk.replace('_', '/')}' roles")
    if prof["regulated"]:
        ucs["compliance_docs"] += 15
        reasons["compliance_docs"].append("Regulated industry")
    top_uc = sorted(ucs, key=lambda u: -ucs[u])[:5]
    mx = max([ucs[u] for u in top_uc] or [1])
    use_cases = []
    for u in top_uc:
        d = USE_CASES[u]
        ev = None
        for th in top_themes:
            if any(x == u for x, _ in THEME_TO_USE_CASES[th]) and raw["theme_hits"].get(th):
                ev = raw["theme_hits"][th][0]
                break
        use_cases.append(dict(id=u, name=d["name"], fit=round(100 * ucs[u] / mx), summary=d["summary"], tasks=d["tasks"],
                              metric=d["metric"], drivers=reasons[u][:4], evidence=ev,
                              domain=f"For {c['name']}, this applies to {prof['flavor']}."))

    # personas & executives
    execs = raw["executives"] or []
    personas = []
    wanted = ["cio", "vpe"]
    if any(t in top_themes[:4] for t in ("ai", "data", "digital")):
        wanted.insert(1, "cdao")
    if "security" in top_themes[:5] or prof["regulated"]:
        wanted.append("ciso")
    if "cost" in top_themes[:4]:
        wanted.append("cfo")
    for p in wanted:
        pdef = PERSONAS[p]
        match = None
        if pdef["rx"]:
            for e in execs:
                if re.search(pdef["rx"], e["title"], re.I):
                    match = e
                    break
        personas.append(dict(id=p, role=pdef["role"], angle=pdef["angle"], name=match["name"] if match else None,
                             title=match["title"] if match else None))

    lead = initiatives[0] if initiatives else None
    lead_uc = use_cases[0] if use_cases else None
    hook = (lead["evidence"][0] if lead and lead["evidence"] else None)
    prog = raw["programs"][0]["name"] if raw["programs"] else None
    outreach = [_outreach_for(c, p, lead, lead_uc, use_cases, hook, prog, prof, initiatives) for p in personas]

    questions = []
    for t in top_themes[:5]:
        for q in THEME_QUESTIONS.get(t, [])[:2]:
            questions.append(dict(theme=THEMES[t]["label"], q=q))
    for u in use_cases[:2]:
        questions.append(dict(theme=u["name"], q=f"If Devin took on '{u['tasks'][0].lower()}', which team and repository would be the best first proving ground?"))
    for q in QUALIFYING_QUESTIONS:
        questions.append(dict(theme="Qualification", q=q))

    pilot = _pilot(c, use_cases, prof)
    why_now = []
    if lead and hook:
        why_now.append(f"{lead['label']} is the strongest signal in {c['name']}'s public disclosures ({_source_label(hook)}).")
    f = raw["financials"] or {}
    if f.get("revenue_growth") is not None:
        g = f["revenue_growth"]
        why_now.append(f"Revenue {'grew' if g >= 0 else 'declined'} {abs(g) * 100:.1f}% in the latest fiscal year ({_fmt_money(f['revenue']['value'])}), " +
                       ("funding room for engineering investment." if g >= 0 else "raising pressure to deliver more with flat engineering budgets."))
    if jc.get("software"):
        why_now.append(f"{jc['software']:,} open roles match 'software engineer' on its careers site ({jc.get('all', 0):,} total openings), showing ongoing engineering demand.")
    if jc.get("legacy"):
        why_now.append(f"{jc['legacy']:,} open roles mention mainframe/COBOL, a direct modernization signal.")
    if raw["news_recent"]:
        why_now.append(f"{raw['news_recent']} technology-related news items in the last 120 days.")
    if raw["investments"]:
        why_now.append(f"Disclosed technology investment: “{_short(raw['investments'][0]['text'], 180)}”")
    return dict(initiatives=initiatives, business_initiatives=business, engineering_investments=engineering,
                use_cases=use_cases, personas=personas, outreach=outreach, discovery_questions=questions, pilot=pilot,
                why_now=why_now, top_themes=top_themes, industry_profile=prof)


PROOF = (
    "Nubank used Devin to migrate its multi-million-line ETL monolith and reported an 8-12x "
    "engineering-time efficiency gain and over 20x cost savings (devin.ai/customers/nubank)"
)


def _outreach_for(c, persona, lead, lead_uc, use_cases, hook, prog, prof, initiatives):
    first = persona["name"].split()[0] if persona["name"] else "[First name]"
    who = persona["name"] or f"[{persona['role']}]"
    lead_label = lead["label"].lower() if lead else "your technology roadmap"
    uc = lead_uc
    if persona["id"] == "ciso":
        uc = next((u for u in use_cases if u["id"] == "security_fix"), uc)
    if persona["id"] == "cdao":
        uc = next((u for u in use_cases if u["id"] in ("ai_apps", "data_eng")), uc)
    uc_name = uc["name"].lower() if uc else "engineering backlog work"
    quote = f"In your {_source_label(hook)}, {c['name']} said: “{_short(hook['text'], 200)}”" if hook else \
        f"{c['name']}'s recent disclosures point to significant investment in {lead_label}."
    prog_line = f" and the {prog}" if prog else ""
    subject = f"{c['name']}: {lead['label'] if lead else 'engineering capacity'} without adding headcount"
    body = (f"Hi {first},\n\n{quote}\n\n"
            f"Programs like this{prog_line} usually stall on engineering capacity, not ideas. Cognition's Devin is an autonomous AI software engineer "
            f"that teams use for {uc_name}: it takes tickets from Jira or Slack, works in parallel sessions inside your repos, and opens tested pull requests your engineers review.\n\n"
            f"For context, {PROOF}.\n\n"
            f"Given your focus on {persona['angle']}, would a 30-minute conversation make sense to scope a 4-6 week pilot where Devin would {(uc['tasks'][0][0].lower() + uc['tasks'][0][1:]) if uc else 'work a real backlog'}? "
            f"{'We can deploy in your VPC to meet regulatory requirements. ' if prof['regulated'] else ''}\n\nBest,\n[Your name]\nCognition")
    follow_up = (f"Hi {first}, following up with one idea: pick a single repo with a known backlog in {lead_label}. "
                 f"Devin works it for two weeks and we measure merged PRs, cycle time and engineer hours saved. If the numbers aren't compelling, you've lost nothing. Open to it?")
    linkedin = (f"Hi {first} — I've been reading {c['name']}'s plans around {lead_label}. I work with engineering leaders using Devin (Cognition's AI engineer) "
                f"for {uc_name}. Would love to compare notes.")
    call = [f"Open: reference {c['name']}'s {lead_label} ({_source_label(hook) if hook else 'recent disclosures'}).",
            f"Problem: ask where {lead_label} is constrained by engineering capacity or legacy code.",
            f"Value: Devin for {uc_name}; {uc['metric'].lower() if uc else 'measurable throughput gains'}.",
            "Proof: Nubank migration case study; Windsurf adoption across the engineering org.",
            "Ask: 30-minute scoping session with the platform/engineering lead to pick a pilot repo."]
    return dict(persona=persona["id"], role=persona["role"], recipient=who, subject=subject, email=body,
                follow_up=follow_up, linkedin=linkedin, call_track=call)


def _pilot(c, use_cases, prof):
    if not use_cases:
        return None
    a = use_cases[0]
    b = use_cases[1] if len(use_cases) > 1 else None
    return dict(
        title=f"{c['name']} × Devin pilot: {a['name']}",
        phases=[
            dict(name="Days 0–30: land", items=[f"Pick 1–2 repositories tied to {a['name'].lower()}", "Connect GitHub/GitLab, Jira and Slack; set up Devin Wiki on target repos",
                                                    f"Baseline metrics: {a['metric'].lower()}", ("Security review: VPC deployment, SSO, audit logging" if prof["regulated"] else "Security review: SSO, data handling, audit logging")]),
            dict(name="Days 31–60: prove", items=[f"Devin executes: {a['tasks'][0].lower()}", "Weekly readout of merged PRs, review time and engineer hours saved",
                                                     "Create playbooks for the repeatable task patterns"]),
            dict(name="Days 61–90: expand", items=[(f"Add second workstream: {b['name'].lower()}" if b else "Expand to additional teams"),
                                                      "Roll out Windsurf to the pilot engineering group", "Executive business review and enterprise rollout plan"]),
        ],
        success=[a["metric"], "≥70% of Devin PRs merged with minor or no edits", "Engineer satisfaction (survey) ≥ 4/5"])


def plan_markdown(acct):
    c = acct["company"]
    s = acct["score"]
    p = acct["plan"]
    L = [f"# Strategic account plan: {c['name']}", "",
         f"**HQ:** {c['hq']} · **Industry:** {c['industry']} · **Fortune 500 rank:** {c.get('rank') or 'n/a'} · **Devin fit score:** {s['score']} ({s['tier']}, #{s['rank']} of {acct['universe']})", ""]
    L += ["## Why now", *[f"- {w}" for w in p["why_now"]], ""]
    L += ["## Strategic business initiatives"]
    for i in p["business_initiatives"]:
        L.append(f"- **{i['label']}** (strength {i['strength']})")
        for e in i["evidence"][:2]:
            L.append(f"  - “{_short(e['text'], 260)}” — {_source_label(e)}")
    L += ["", "## Engineering investments"]
    for i in p["engineering_investments"]:
        L.append(f"- **{i['label']}** (strength {i['strength']})")
        for e in i["evidence"][:2]:
            L.append(f"  - “{_short(e['text'], 260)}” — {_source_label(e)}")
    L += ["", "## Devin use cases"]
    for u in p["use_cases"]:
        L += [f"### {u['name']} (fit {u['fit']})", u["summary"], u["domain"], f"- Drivers: {', '.join(u['drivers'])}",
              *[f"- Example: {t}" for t in u["tasks"]], f"- Success metric: {u['metric']}", ""]
    L += ["## Executive outreach"]
    for o in p["outreach"]:
        L += [f"### {o['role']} — {o['recipient']}", f"**Subject:** {o['subject']}", "", o["email"], "", f"**Follow-up:** {o['follow_up']}", "",
              f"**LinkedIn:** {o['linkedin']}", "", "**Call track:**", *[f"1. {x}" for x in o["call_track"]], ""]
    L += ["## Discovery questions", *[f"- *{q['theme']}*: {q['q']}" for q in p["discovery_questions"]], ""]
    if p["pilot"]:
        L += [f"## {p['pilot']['title']}"]
        for ph in p["pilot"]["phases"]:
            L += [f"**{ph['name']}**", *[f"- {x}" for x in ph["items"]]]
        L += ["**Success criteria**", *[f"- {x}" for x in p["pilot"]["success"]], ""]
    L += ["## Sources", *[f"- {d['type']}: [{d['title']}]({d['url']}) ({d['date']})" for d in acct["documents"]]]
    return "\n".join(L)
