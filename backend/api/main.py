from __future__ import annotations

from io import BytesIO
from uuid import uuid4

import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware
from scipy import stats
from backend.core.kernel import (
    ComputationContext,
    EngineNotFoundError,
    UnsupportedOperationError,
)
from backend.services.dataset_store import DatasetStore
from backend.services.kernel_service import kernel, registry
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.metrics import (
    accuracy_score,
    mean_absolute_error,
    r2_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
import numpy as np

app = FastAPI(title="AXIOM computation API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# SQLite stores original upload bytes, allowing datasets to survive API restarts.
dataset_store = DatasetStore()


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "axiom-api", "version": "0.2.0"}

class ComputeRequest(BaseModel):
    dataset_id: str
    engine: str
    operation: str
    parameters: dict = Field(default_factory=dict)


@app.get("/api/engines")
def list_computation_engines():
    """List computation engines and the operations they currently expose."""
    return {"engines": registry.describe()}


@app.post("/api/compute")
def execute_computation(request: ComputeRequest):
    """Execute a validated operation through the AXIOM computation kernel."""
    frame = get_dataset(request.dataset_id)
    try:
        result = kernel.execute(
            engine_name=request.engine,
            operation=request.operation,
            data=frame,
            parameters=request.parameters,
            context=ComputationContext(
                dataset_id=request.dataset_id,
                request_id=str(uuid4()),
            ),
        )
    except EngineNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (UnsupportedOperationError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return result.to_dict()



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
    dataset_store.save(dataset_id, name, suffix, content)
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
@app.get("/api/datasets")
def list_datasets():
    datasets = []
    for item in dataset_store.list():
        frame = get_dataset(item["dataset_id"])
        datasets.append({
            "dataset_id": item["dataset_id"],
            "name": item["name"],
            "rows": int(frame.shape[0]),
            "columns": int(frame.shape[1]),
            "created_at": item["created_at"],
        })
    return datasets


@app.delete("/api/datasets/{dataset_id}")
def delete_dataset(dataset_id: str):
    if not dataset_store.delete(dataset_id):
        raise HTTPException(status_code=404, detail="Dataset not found.")
    return {"dataset_id": dataset_id, "deleted": True}


def get_dataset(dataset_id: str) -> pd.DataFrame:
    stored = dataset_store.get(dataset_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Dataset not found. Upload it again.")
    try:
        content = BytesIO(stored["content"])
        if stored["file_type"] == "csv":
            return pd.read_csv(content)
        if stored["file_type"] in {"xlsx", "xls"}:
            return pd.read_excel(content)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not reload dataset: {exc}") from exc
    raise HTTPException(status_code=415, detail="Unsupported stored dataset type.")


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

@app.get("/api/datasets/{dataset_id}/statistics")
def descriptive_statistics(dataset_id: str):
    frame = get_dataset(dataset_id)
    numeric = frame.select_dtypes(include=[np.number])
    if numeric.shape[1] == 0:
        return {"columns": [], "warning": "No numeric columns found."}

    summary = []
    for name in numeric.columns:
        series = numeric[name].dropna()
        if series.empty:
            summary.append({"name": str(name), "count": 0})
            continue
        summary.append({
            "name": str(name),
            "count": int(series.count()),
            "mean": float(series.mean()),
            "median": float(series.median()),
            "std": float(series.std(ddof=1)) if len(series) > 1 else 0.0,
            "min": float(series.min()),
            "q1": float(series.quantile(0.25)),
            "q3": float(series.quantile(0.75)),
            "max": float(series.max()),
            "skew": float(series.skew()),
        })
    return {"columns": summary}


@app.get("/api/datasets/{dataset_id}/correlation")
def correlation_matrix(dataset_id: str, method: str = "pearson"):
    frame = get_dataset(dataset_id)
    numeric = frame.select_dtypes(include=[np.number])
    if numeric.shape[1] == 0:
        return {"columns": [], "matrix": []}
    if method not in {"pearson", "spearman"}:
        raise HTTPException(status_code=400, detail="Method must be pearson or spearman.")
    matrix = numeric.corr(method=method).replace([np.inf, -np.inf], np.nan).fillna(0)
    columns = [str(column) for column in matrix.columns]
    rows = [
        {
            "name": str(name),
            **{str(column): float(matrix.loc[name, column]) for column in matrix.columns},
        }
        for name in matrix.index
    ]
    return {"method": method, "columns": columns, "matrix": rows}


class HypothesisRequest(BaseModel):
    column: str
    group_column: str | None = None
    test: str = "ttest"
    population_mean: float | None = None


@app.post("/api/datasets/{dataset_id}/hypothesis-test")
def hypothesis_test(dataset_id: str, request: HypothesisRequest):
    frame = get_dataset(dataset_id)
    if request.column not in frame.columns:
        raise HTTPException(status_code=404, detail="Column not found.")
    values = pd.to_numeric(frame[request.column], errors="coerce").dropna()
    if len(values) < 2:
        raise HTTPException(status_code=400, detail="At least two numeric observations are required.")

    if request.group_column:
        if request.group_column not in frame.columns:
            raise HTTPException(status_code=404, detail="Group column not found.")
        work = pd.DataFrame({
            "value": pd.to_numeric(frame[request.column], errors="coerce"),
            "group": frame[request.group_column].astype(str),
        }).dropna()
        groups = [group["value"].to_numpy() for _, group in work.groupby("group")]
        if len(groups) != 2:
            raise HTTPException(status_code=400, detail="Independent t-test requires exactly two non-empty groups.")
        result = stats.ttest_ind(groups[0], groups[1], equal_var=False)
        test_name = "Welch independent t-test"
    else:
        result = stats.ttest_1samp(values, request.population_mean if request.population_mean is not None else 0)
        test_name = "One-sample t-test"

    return {
        "test": test_name,
        "statistic": float(result.statistic),
        "p_value": float(result.pvalue),
        "significant_at_0_05": bool(result.pvalue < 0.05),
        "observations": int(len(values)),
    }


class TrainRequest(BaseModel):
    target: str
    task: str = "auto"
    test_size: float = Field(default=0.2, ge=0.1, le=0.5)


@app.post("/api/datasets/{dataset_id}/train")
def train_model(dataset_id: str, request: TrainRequest):
    frame = get_dataset(dataset_id)
    if request.target not in frame.columns:
        raise HTTPException(status_code=404, detail="Target column not found.")
    if frame.shape[0] < 10:
        raise HTTPException(status_code=400, detail="At least 10 rows are required for training.")

    y = frame[request.target].dropna()
    x = frame.loc[y.index].drop(columns=[request.target])
    if x.shape[1] == 0:
        raise HTTPException(status_code=400, detail="Add at least one feature column.")

    unique_count = int(y.nunique(dropna=True))
    classification = request.task == "classification" or (
        request.task == "auto" and unique_count <= max(20, frame.shape[0] // 20)
    )
    try:
        train_x, test_x, train_y, test_y = train_test_split(
            x, y, test_size=request.test_size, random_state=42,
            stratify=y if classification and y.nunique() > 1 else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Could not split dataset: {exc}") from exc

    categorical = train_x.select_dtypes(include=["object", "category", "bool"]).columns.tolist()
    numeric = [column for column in train_x.columns if column not in categorical]
    numeric_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    categorical_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore")),
    ])
    preprocessing = ColumnTransformer([
        ("numeric", numeric_pipe, numeric),
        ("categorical", categorical_pipe, categorical),
    ])

    model = LogisticRegression(max_iter=1000) if classification else LinearRegression()
    pipeline = Pipeline([("preprocessing", preprocessing), ("model", model)])
    try:
        pipeline.fit(train_x, train_y)
        predictions = pipeline.predict(test_x)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Model training failed: {exc}") from exc

    if classification:
        metrics = {
            "accuracy": float(accuracy_score(test_y, predictions)),
        }
    else:
        metrics = {
            "r2": float(r2_score(test_y, predictions)),
            "mean_absolute_error": float(mean_absolute_error(test_y, predictions)),
        }
    return {
        "task": "classification" if classification else "regression",
        "target": request.target,
        "features": [str(column) for column in x.columns],
        "train_rows": int(len(train_x)),
        "test_rows": int(len(test_x)),
        "metrics": metrics,
    }


class PlanRequest(BaseModel):
    question: str


@app.post("/api/plan")
def create_analysis_plan(request: PlanRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    return {
        "question": question,
        "plan": [
            "Define the outcome, population, variables, and expected effect.",
            "Clean missing values and inspect data quality and outliers.",
            "Run descriptive statistics and distribution diagnostics.",
            "Select assumptions and a model appropriate to the measurement types.",
            "Validate with hold-out data and report uncertainty and limitations.",
        ],
        "note": "Transparent local planning; no external AI model is used.",
    }
