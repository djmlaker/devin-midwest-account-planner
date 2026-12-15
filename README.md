# Devin Account Planner

Generates and ranks strategic account plans for selling Cognition's Devin to Fortune 500 companies headquartered in Minnesota, Illinois, Wisconsin and Iowa.

- **Ingest**: SEC EDGAR 10-K, 10-Q and 8-K earnings releases, XBRL financials, public Workday job postings, Google News technology announcements (`app/sources.py`, `app/ingest.py`).
- **Analyze**: strategic business initiatives and engineering investments with cited evidence, mapped to Devin use cases, scored and ranked (`app/analyze.py`, `app/taxonomy.py`).
- **Generate**: persona-specific executive outreach, discovery questions and a 30/60/90-day pilot plan.
- **Dashboard**: ranked table, filters, initiative heatmap and per-account plans (`static/`), served by FastAPI (`app/server.py`).

```bash
pip install -r requirements.txt
python3 -m app.ingest            # fetch all accounts (or: python3 -m app.ingest tgt usb)
python3 -m app.ingest --rebuild  # re-score from cached raw data
uvicorn app.server:app --port 8000
pytest -q
```

Set `SEC_USER_AGENT` to a contact string per SEC fair-access policy. Data refreshes every `REFRESH_HOURS` (default 24).
