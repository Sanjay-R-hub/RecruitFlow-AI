# RecruitFlow AI | Recruitment Operations Automation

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
- Dataset: 500 fictional candidate rows.
- Expected: 20 invalid emails, 20 duplicate email+role records, 20 stage normalization cases, 20 date normalization cases.
- Local machine-only validation: median **7.381 ms** over 10 runs (user-reported measurement).
- Initial human review: **23 minutes**; application upload/validation/review: **2 seconds** (user-reported).
- Observed time difference: **99.86%**. This is a preliminary task-time comparison, **not** a verified end-to-end organizational efficiency gain. Real production use would require matched workflow outputs, repeat trials, and privacy/security controls.
- No claim is made about improvements within Remoat Teams.

## Architecture
- `app.py`: Streamlit UI
- `logic.py`: CSV validation and operational metrics
- `db.py`: SQLite schema, persistence and audit operations
- `tests/`: unit and regression tests
- `benchmark_recruitflow.py`: synthetic validation benchmark (if copied into project)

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
