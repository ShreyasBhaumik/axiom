# AXIOM 0.1 — Universal Data Science

A no-code-first data science prototype built with Streamlit.

## Features
- CSV and Excel import
- Dataset overview, missingness and duplicate checks
- Natural-language intent routing for common exploratory tasks
- Interactive scatter, histogram, box, line and bar charts
- Descriptive statistics, correlations and Welch's two-sample t-test
- Baseline regression and classification models
- CSV export

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Create and activate a virtual environment (recommended).
4. Install dependencies:

   `pip install -r requirements.txt`

5. Launch:

   `streamlit run app.py`

The app opens in your browser, normally at `http://localhost:8501`.

## Important prototype limitations
- The "Ask AXIOM" panel uses a transparent keyword-based intent router, not a connected LLM.
- Model selection is a basic baseline, not a full AutoML system.
- Statistical results require domain knowledge and assumption checks.
- No data is intentionally sent to a remote service by this application; execution is local when run locally.
- This is an early prototype, not validated clinical, financial or safety-critical software.

## Next development milestones
1. Persistent projects and reusable workflows.
2. More statistical tests and diagnostics.
3. Better method recommendation with explicit assumptions.
4. Causal inference, time-series and scientific simulation modules.
5. Optional, user-controlled AI integration.
6. Desktop packaging and plugin API.
