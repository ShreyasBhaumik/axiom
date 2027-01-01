from __future__ import annotations

from io import BytesIO
from uuid import uuid4

import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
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
