from __future__ import annotations

from io import BytesIO
from uuid import uuid4

import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="AXIOM computation API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prototype storage: datasets live in memory and are cleared when the API restarts.
DATASETS: dict[str, pd.DataFrame] = {}


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "axiom-api", "version": "0.1.0"}


@app.post("/api/datasets")
async def upload_dataset(file: UploadFile = File(...)):
    name = file.filename or "dataset"
    suffix = name.lower().rsplit(".", 1)[-1] if "." in name else ""
    content = await file.read()
    try:
        if suffix == "csv":
            frame = pd.read_csv(BytesIO(content))
        elif suffix in {"xlsx", "xls"}:
            frame = pd.read_excel(BytesIO(content))
        else:
            raise HTTPException(status_code=415, detail="Upload a CSV or Excel file.")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read dataset: {exc}") from exc

    dataset_id = str(uuid4())
    DATASETS[dataset_id] = frame
    return {
        "dataset_id": dataset_id,
        "name": name,
        "rows": int(frame.shape[0]),
        "columns": int(frame.shape[1]),
        "column_names": [str(c) for c in frame.columns],
        "preview": records_for(frame, 100),
        "profile": profile_frame(frame),
    }


def records_for(frame: pd.DataFrame, limit: int):
    clean = frame.head(limit).astype(object).where(pd.notna(frame.head(limit)), None)
    clean = clean.map(lambda value: value.isoformat() if hasattr(value, "isoformat") else value)
    return clean.to_dict(orient="records")

def profile_frame(frame: pd.DataFrame):
    columns = []
    for name in frame.columns:
        series = frame[name]
        numeric = pd.to_numeric(series, errors="coerce")
        columns.append({
            "name": str(name),
            "dtype": str(series.dtype),
            "missing": int(series.isna().sum()),
            "unique": int(series.nunique(dropna=True)),
            "min": None if numeric.notna().sum() == 0 else float(numeric.min()),
            "max": None if numeric.notna().sum() == 0 else float(numeric.max()),
        })
    return {
        "rows": int(frame.shape[0]),
        "columns": int(frame.shape[1]),
        "missing_cells": int(frame.isna().sum().sum()),
        "duplicate_rows": int(frame.duplicated().sum()),
        "schema": columns,
    }


@app.get("/api/datasets/{dataset_id}/profile")
def dataset_profile(dataset_id: str):
    frame = DATASETS.get(dataset_id)
    if frame is None:
        raise HTTPException(status_code=404, detail="Dataset not found. Upload it again.")
    return profile_frame(frame)


@app.get("/api/datasets/{dataset_id}/preview")
def dataset_preview(dataset_id: str, limit: int = 100):
    frame = DATASETS.get(dataset_id)
    if frame is None:
        raise HTTPException(status_code=404, detail="Dataset not found. Upload it again.")
    limit = max(1, min(limit, 500))
    return {
        "columns": [str(c) for c in frame.columns],
        "rows": records_for(frame, limit),
        "total_rows": int(frame.shape[0]),
    }


class CorrelationRequest(BaseModel):
    columns: list[str] = Field(min_length=2)
    method: str = "pearson"


class WelchRequest(BaseModel):
    outcome: str
    group: str


def get_dataset(dataset_id: str) -> pd.DataFrame:
    frame = DATASETS.get(dataset_id)
    if frame is None:
        raise HTTPException(status_code=404, detail="Dataset not found. Import the dataset again.")
    return frame


@app.get("/api/datasets/{dataset_id}/describe")
def dataset_describe(dataset_id: str):
    frame = get_dataset(dataset_id)
    numeric = frame.select_dtypes(include="number")
    if numeric.empty:
        return {"numeric_columns": [], "summary": []}
    summary = numeric.describe().T.reset_index(names="variable")
    summary = summary.replace({float("inf"): None, float("-inf"): None}).astype(object).where(pd.notna(summary), None)
    return {"numeric_columns": [str(c) for c in numeric.columns], "group_columns": [str(c) for c in frame.columns if frame[c].nunique(dropna=True) == 2], "summary": summary.to_dict(orient="records")}


@app.post("/api/datasets/{dataset_id}/correlation")
def dataset_correlation(dataset_id: str, request: CorrelationRequest):
    frame = get_dataset(dataset_id)
    method = request.method.lower()
    if method not in {"pearson", "spearman", "kendall"}:
        raise HTTPException(status_code=422, detail="Method must be Pearson, Spearman or Kendall.")
    missing = [c for c in request.columns if c not in frame.columns]
    if missing:
        raise HTTPException(status_code=422, detail=f"Unknown columns: {missing}")
    numeric = frame[request.columns].apply(pd.to_numeric, errors="coerce")
    if numeric.shape[1] < 2:
        raise HTTPException(status_code=422, detail="Select at least two numeric columns.")
    matrix = numeric.corr(method=method)
    return {"method": method, "columns": [str(c) for c in matrix.columns], "matrix": matrix.astype(object).where(pd.notna(matrix), None).values.tolist()}


@app.post("/api/datasets/{dataset_id}/welch")
def dataset_welch(dataset_id: str, request: WelchRequest):
    frame = get_dataset(dataset_id)
    from scipy import stats
    if request.outcome not in frame.columns or request.group not in frame.columns:
        raise HTTPException(status_code=422, detail="Select existing columns.")
    levels = frame[request.group].dropna().unique().tolist()
    if len(levels) != 2:
        raise HTTPException(status_code=422, detail="The grouping variable must have exactly two observed groups.")
    first = pd.to_numeric(frame.loc[frame[request.group] == levels[0], request.outcome], errors="coerce").dropna()
    second = pd.to_numeric(frame.loc[frame[request.group] == levels[1], request.outcome], errors="coerce").dropna()
    if len(first) < 2 or len(second) < 2:
        raise HTTPException(status_code=422, detail="Each group needs at least two numeric observations.")
    result = stats.ttest_ind(first, second, equal_var=False)
    return {
        "groups": [{"name": str(levels[0]), "n": len(first), "mean": float(first.mean())}, {"name": str(levels[1]), "n": len(second), "mean": float(second.mean())}],
        "t_statistic": float(result.statistic),
        "p_value": float(result.pvalue),
        "test": "Welch's independent two-sample t-test",
    }
