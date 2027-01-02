"""Application-wide computation kernel wiring."""
from backend.core.kernel import ComputationKernel, EngineRegistry
from backend.engines.statistics import StatisticsEngine

registry = EngineRegistry()
registry.register(StatisticsEngine())
kernel = ComputationKernel(registry)
