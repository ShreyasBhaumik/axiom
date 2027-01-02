import unittest

import pandas as pd

from backend.core.kernel import (
    ComputationContext,
    ComputationKernel,
    EngineNotFoundError,
    EngineRegistry,
    UnsupportedOperationError,
)
from backend.engines.statistics import StatisticsEngine


class KernelTests(unittest.TestCase):
    def setUp(self):
        registry = EngineRegistry()
        registry.register(StatisticsEngine())
        self.kernel = ComputationKernel(registry)
        self.frame = pd.DataFrame(
            {"height": [160, 170, 180, 190], "weight": [55, 65, 75, 85]}
        )
        self.context = ComputationContext(dataset_id="demo", request_id="test-1")

    def test_describe_dispatch(self):
        result = self.kernel.execute(
            "statistics", "describe", self.frame, {}, self.context
        )
        self.assertEqual(result.engine, "statistics")
        self.assertEqual(result.operation, "describe")
        self.assertEqual(result.metadata["dataset_id"], "demo")
        self.assertEqual(len(result.result["numeric_columns"]), 2)

    def test_unknown_engine_is_rejected(self):
        with self.assertRaises(EngineNotFoundError):
            self.kernel.execute("unknown", "describe", self.frame, {}, self.context)

    def test_unsupported_operation_is_rejected(self):
        with self.assertRaises(UnsupportedOperationError):
            self.kernel.execute(
                "statistics", "fit_neural_network", self.frame, {}, self.context
            )

    def test_correlation_dispatch(self):
        result = self.kernel.execute(
            "statistics",
            "correlation",
            self.frame,
            {"columns": ["height", "weight"], "method": "pearson"},
            self.context,
        )
        self.assertEqual(result.result["method"], "pearson")
        self.assertEqual(len(result.result["matrix"]), 2)


if __name__ == "__main__":
    unittest.main()
