"""Initial statistical engine for the AXIOM computation kernel."""
from __future__ import annotations

from typing import Any

import pandas as pd
from scipy import stats

from backend.core.kernel import ComputationContext, ComputationResult


class StatisticsEngine:
    name = "statistics"

    _operations = ("describe", "correlation", "welch_ttest")

    def operations(self) -> list[str]:
        return list(self._operations)

    def supports(self, operation: str) -> bool:
        return operation in self._operations

    def execute(
        self,
        operation: str,
        data: pd.DataFrame,
        parameters: dict[str, Any],
        context: ComputationContext,
    ) -> ComputationResult:
        if operation == "describe":
            result = self._describe(data)
        elif operation == "correlation":
            result = self._correlation(data, parameters)
        elif operation == "welch_ttest":
            result = self._welch_ttest(data, parameters)
        else:
            raise ValueError(f"Unsupported statistics operation: {operation}")

        return ComputationResult(
            engine=self.name,
            operation=operation,
            result=result,
            metadata={
                "dataset_id": context.dataset_id,
                "rows": int(data.shape[0]),
                "columns": int(data.shape[1]),
            },
        )

    @staticmethod
    def _describe(data: pd.DataFrame) -> dict[str, Any]:
        numeric = data.select_dtypes(include="number")
        if numeric.empty:
            return {"columns": [], "warning": "No numeric columns found."}
        summary = numeric.describe().T.reset_index(names="variable")
        summary = summary.replace({float("inf"): None, float("-inf"): None})
        summary = summary.astype(object).where(pd.notna(summary), None)
        return {
            "numeric_columns": [str(column) for column in numeric.columns],
            "summary": summary.to_dict(orient="records"),
        }

    @staticmethod
    def _correlation(
        data: pd.DataFrame, parameters: dict[str, Any]
    ) -> dict[str, Any]:
        columns = parameters.get("columns")
        method = str(parameters.get("method", "pearson")).lower()
        if not isinstance(columns, list) or len(columns) < 2:
            raise ValueError("Select at least two columns for correlation.")
        if method not in {"pearson", "spearman", "kendall"}:
            raise ValueError("Method must be pearson, spearman or kendall.")
        missing = [column for column in columns if column not in data.columns]
        if missing:
            raise ValueError(f"Unknown columns: {missing}")
        numeric = data[columns].apply(pd.to_numeric, errors="coerce")
        matrix = numeric.corr(method=method)
        clean = matrix.astype(object).where(pd.notna(matrix), None)
        return {
            "method": method,
            "columns": [str(column) for column in matrix.columns],
            "matrix": clean.values.tolist(),
        }

    @staticmethod
    def _welch_ttest(
        data: pd.DataFrame, parameters: dict[str, Any]
    ) -> dict[str, Any]:
        outcome = parameters.get("outcome")
        group = parameters.get("group")
        if outcome not in data.columns or group not in data.columns:
            raise ValueError("Select existing outcome and group columns.")
        levels = data[group].dropna().unique().tolist()
        if len(levels) != 2:
            raise ValueError("The grouping variable must have exactly two observed groups.")
        first = pd.to_numeric(
            data.loc[data[group] == levels[0], outcome], errors="coerce"
        ).dropna()
        second = pd.to_numeric(
            data.loc[data[group] == levels[1], outcome], errors="coerce"
        ).dropna()
        if len(first) < 2 or len(second) < 2:
            raise ValueError("Each group needs at least two numeric observations.")
        test = stats.ttest_ind(first, second, equal_var=False)
        return {
            "groups": [
                {"name": str(levels[0]), "n": int(len(first)), "mean": float(first.mean())},
                {"name": str(levels[1]), "n": int(len(second)), "mean": float(second.mean())},
            ],
            "t_statistic": float(test.statistic),
            "p_value": float(test.pvalue),
            "test": "Welch's independent two-sample t-test",
        }
