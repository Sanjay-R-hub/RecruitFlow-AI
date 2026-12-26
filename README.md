# RecruitFlow AI | Recruitment Operations Automation

**Live demo:** https://recruitflow-ai-sanjay.streamlit.app/

## Try it with sample data
1. Download [sample_500_candidates.csv](sample_500_candidates.csv) (fictional data).
2. Open the live demo and go to the **Intake** tab.
3. Upload the file. Expected: 460 valid, 40 invalid/duplicate, 40 normalized.

**Status:** Local-first portfolio application, not production applicant-tracking software.

## Business problem
Recruitment teams can lose time reconciling spreadsheets, identifying duplicates, following up on stalled applications, and preparing operational updates. RecruitFlow AI demonstrates a workflow to reduce manual administrative effort while keeping hiring decisions with people.

## Features
- CSV intake, validation, duplicate detection and normalization
- SQLite persistence, candidate pipeline, stage-change history
- Recruiter assignment, follow-up deadlines, contact logging
- Candidate record editor with correction reasons and audit trail
- Current-stage waiting-time alerts and recruiter workload analytics
- Downloadable operational reports

## Tech stack
Python, Streamlit, Pandas, SQLite. No LLM integration in the current build; the app's summaries are rules-based.

## Run
Python 3.10+ required. From project root:

1. `python -m venv .venv`
2. `python -m pip install -r requirements.txt` (inside activated environment, or use `.venv` Python)
3. `streamlit run app.py`
4. Run tests: `python -m unittest discover -s tests -v`

## Benchmark (synthetic data)
- Dataset: 500 synthetic candidate records.
- Automated validation: approximately 2 seconds.
- Manual Excel review: 23 minutes.
- Results: 460 valid records, 40 invalid/duplicate records, and 40 normalized records.
- Comparison based on one controlled manual-versus-automated test.

## Architecture
- `app.py`: Streamlit UI
- `logic.py`: CSV validation and operational metrics
- `db.py`: SQLite schema, persistence and audit operations
- `tests/`: unit and regression tests
- `benchmark_recruitflow.py`: synthetic validation benchmark  

## Limitations
- No authentication, role-based access, hosted persistence, data-retention controls, or security review.
- SQLite is suitable for a local demo, not a shared production recruiting system.
- Stage ages may be estimated from application dates where historical stage-entry timestamps are unavailable.
- Do not upload real candidate personal data to a public demonstration.

## Suggested demonstration
1. Load fictional data.
2. Upload a sample CSV and inspect exceptions.
3. Change a candidate stage and inspect audit history.
4. Assign a recruiter and record a contact.
5. Inspect waiting-time and workload reports.
