import tempfile
import unittest
from pathlib import Path

from backend.services.dataset_store import DatasetStore


class DatasetStoreTests(unittest.TestCase):
    def test_dataset_survives_store_reinitialisation(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "axiom-test.sqlite3"
            first = DatasetStore(database)
            first.save("dataset-1", "sample.csv", "csv", b"x,y\n1,2\n")
            second = DatasetStore(database)
            stored = second.get("dataset-1")
            self.assertIsNotNone(stored)
            self.assertEqual(stored["content"], b"x,y\n1,2\n")
            self.assertEqual(stored["name"], "sample.csv")

    def test_delete_returns_false_for_missing_dataset(self):
        with tempfile.TemporaryDirectory() as directory:
            store = DatasetStore(Path(directory) / "axiom-test.sqlite3")
            self.assertFalse(store.delete("missing"))


if __name__ == "__main__":
    unittest.main()
