from app.analyze import build_plan, build_raw_account, extract_executives, score_accounts, split_sections, plan_markdown
from app.sources import NEWS_NOISE

FILLER = " Our company operates across many markets and serves customers through several channels every day." * 20
TEXT_A = (
    "\nItem 1. Business\nWe are investing in a multi-year program to modernize our legacy mainframe applications "
    "and migrate core workloads to the cloud. We expanded our use of generative AI across engineering teams." + FILLER + "\n"
    "Item 1A. Risk Factors\nCyberattacks could harm our business." + FILLER + "\n"
    "Item 7. Management's Discussion and Analysis\nWe invested $2 billion in technology, including our SAP S/4HANA "
    "ERP transformation and new data platform capabilities." + FILLER + "\n"
)
TEXT_B = "\nItem 1. Business\nWe sell products in stores." + FILLER + "\nItem 7. Management's Discussion and Analysis\nSales were flat." + FILLER


def company(cid, rev_rank=1, industry="Retail"):
    return dict(id=cid, name=cid.upper(), state="MN", hq="Minneapolis, MN", rank=rev_rank, ticker=cid.upper(),
                cik=1, industry=industry)


def raw_for(cid, text, revenue, jobs=None):
    docs = [dict(type="10-K", title="Form 10-K (2026-02-01)", date="2026-02-01", url="https://sec.gov/x",
                 chars=len(text), sections=split_sections(text, "10-K"))]
    fin = {"revenue": {"value": revenue, "period_end": "2025-12-31"}, "revenue_growth": 0.05}
    cov = {"sec": True, "earnings": False, "tenq": False, "jobs": bool(jobs), "news": False, "confidence": 0.6}
    r = build_raw_account(company(cid), docs, fin, jobs, [], [], cov)
    r["fetched_at"] = "2026-02-02T00:00:00+00:00"
    return r


def test_sections_and_themes():
    secs = dict(split_sections(TEXT_A, "10-K"))
    assert "Business" in secs and "MD&A" in secs
    r = raw_for("a", TEXT_A, 50e9)
    for theme in ("legacy", "cloud", "ai", "erp"):
        assert r["theme_raw"].get(theme, 0) > 0, theme
    assert r["investments"], "investment sentence should be captured"


def test_scoring_ranks_signal_rich_account_higher():
    jobs = {"counts": {"all": 900, "software": 120, "legacy": 4, "erp": 10}, "postings": [], "board": "x"}
    raws = [raw_for("a", TEXT_A, 50e9, jobs), raw_for("b", TEXT_B, 20e9)]
    scores = score_accounts(raws)
    assert scores["a"]["score"] > scores["b"]["score"]
    assert scores["a"]["rank"] == 1 and scores["b"]["rank"] == 2
    plan = build_plan(raws[0], scores["a"])
    assert plan["use_cases"] and plan["outreach"] and plan["discovery_questions"]
    ids = {u["id"] for u in plan["use_cases"]}
    assert ids & {"legacy_mod", "cloud_migration", "erp_integration"}
    acct = dict(raws[0], score=scores["a"], plan=plan, universe=2)
    assert "Strategic account plan" in plan_markdown(acct)


def test_extract_executives():
    t = ("Information about our Executive Officers\nName\nAge\nPosition\n"
         "Jane Q. Doe\n52\nExecutive Vice President and Chief Information Officer\n"
         "John Smith\n60\nChief Financial Officer\nMary Major\n55\nChief Executive Officer\n")
    execs = {e["name"]: e["title"] for e in extract_executives(t)}
    assert execs.get("Jane Q. Doe") == "Executive Vice President and Chief Information Officer"
    assert "John Smith" in execs and "Mary Major" in execs


def test_news_noise_filter():
    assert NEWS_NOISE.search("Target stock slips 1.41% before Xetra")
    assert NEWS_NOISE.search("Officer proposes selling 2,501 shares")
    assert not NEWS_NOISE.search("Target names Chandhu Nair as first chief AI officer")
