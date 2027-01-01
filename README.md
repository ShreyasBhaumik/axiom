# AXIOM — Universal Data Science Workstation

AXIOM is a no-code-first scientific computing environment. The current prototype combines a React workstation interface with a Python analytical service.

## Architecture

- **Frontend:** React 18 + Vite. Provides the workstation interface and dataset exploration.
- **Backend:** FastAPI + pandas. Handles dataset ingestion, profiling and preview operations.
- **Analytical foundation:** NumPy, SciPy, scikit-learn and Plotly are retained for the existing Python analysis prototype and future computation services.

The frontend communicates with the Python service through the `/api` route. Vite proxies these requests to `http://127.0.0.1:8000` during development.

## Run in GitHub Codespaces

Open two terminals in the repository root.

### Terminal 1 — Python API

```bash
cd /workspaces/axiom
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.api.main:app --host 0.0.0.0 --port 8000 --reload
```

### Terminal 2 — React workstation

```bash
cd /workspaces/axiom/frontend
npm install
npm run dev -- --host 0.0.0.0
```

Open port **5173** from the Codespaces Ports panel. The frontend sends API requests through the Vite proxy to port **8000**.

## API endpoints

- `GET /api/health` — service health check.
- `GET /api/datasets` — list uploaded datasets.
- `POST /api/datasets` — upload a CSV or Excel dataset and receive a preview and profile.
- `DELETE /api/datasets/{dataset_id}` — remove an uploaded dataset.
- `GET /api/datasets/{dataset_id}/profile` — retrieve dataset quality and schema information.
- `GET /api/datasets/{dataset_id}/preview?limit=100` — retrieve a tabular preview.
- `GET /api/datasets/{dataset_id}/statistics` — descriptive numeric statistics.
- `GET /api/datasets/{dataset_id}/correlation?method=pearson` — correlation matrix.
- `POST /api/datasets/{dataset_id}/hypothesis-test` — one-sample or two-group t-test.
- `POST /api/datasets/{dataset_id}/train` — deterministic classification or regression model validation.
- `POST /api/plan` — transparent local research-plan generation.

## Current limitations

- Dataset storage is in memory and is cleared when the API restarts.
- Authentication, multi-user project storage, workflow scheduling and deployment controls remain future production work.
- Ask AXIOM uses a transparent local planning method rather than an external language model.
- The existing Streamlit application remains available as the original AXIOM 0.1 prototype.

## Next milestones

1. Connect descriptive statistics, correlation and hypothesis tests to API endpoints.
2. Add dataset persistence and project/session management.
3. Build executable workflows and numerical experiment services.
4. Add model training and validation endpoints.
5. Introduce optional, user-controlled AI assistance with transparent method selection and assumptions.
