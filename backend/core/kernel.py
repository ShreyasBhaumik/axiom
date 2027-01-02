"""A small, typed execution kernel for AXIOM scientific computations."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Protocol


@dataclass(frozen=True)
class ComputationContext:
    """Execution context supplied to every engine."""

    dataset_id: str
    request_id: str


@dataclass
class ComputationResult:
    """Serializable result envelope returned by an engine."""

    engine: str
    operation: str
    result: dict[str, Any]
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    executed_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "engine": self.engine,
            "operation": self.operation,
            "result": self.result,
            "warnings": self.warnings,
            "metadata": self.metadata,
            "executed_at": self.executed_at,
        }


class ComputationEngine(Protocol):
    """Contract implemented by each AXIOM computation engine."""

    name: str

    def supports(self, operation: str) -> bool: ...

    def execute(
        self,
        operation: str,
        data: Any,
        parameters: dict[str, Any],
        context: ComputationContext,
    ) -> ComputationResult: ...


class EngineNotFoundError(LookupError):
    """Raised when a requested computation engine is not registered."""


class UnsupportedOperationError(ValueError):
    """Raised when an engine does not support an operation."""


class EngineRegistry:
    """Explicit registry of computation engines; no dynamic imports."""

    def __init__(self) -> None:
        self._engines: dict[str, ComputationEngine] = {}

    def register(self, engine: ComputationEngine) -> None:
        key = engine.name.strip().lower()
        if not key:
            raise ValueError("Engine name cannot be empty.")
        if key in self._engines:
            raise ValueError(f"Engine already registered: {key}")
        self._engines[key] = engine

    def get(self, name: str) -> ComputationEngine:
        try:
            return self._engines[name.strip().lower()]
        except KeyError as exc:
            raise EngineNotFoundError(f"Unknown computation engine: {name}") from exc

    def describe(self) -> list[dict[str, Any]]:
        return [
            {"name": engine.name, "operations": engine.operations()}
            for engine in self._engines.values()
        ]


class ComputationKernel:
    """Validates routing and dispatches work to registered engines."""

    def __init__(self, registry: EngineRegistry) -> None:
        self.registry = registry

    def execute(
        self,
        engine_name: str,
        operation: str,
        data: Any,
        parameters: dict[str, Any],
        context: ComputationContext,
    ) -> ComputationResult:
        engine = self.registry.get(engine_name)
        if not engine.supports(operation):
            raise UnsupportedOperationError(
                f"Engine '{engine_name}' does not support '{operation}'."
            )
        return engine.execute(operation, data, parameters, context)
