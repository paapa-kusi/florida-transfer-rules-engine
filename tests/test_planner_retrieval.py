import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from benchmarks.planner import retrieval


class RetrievalReceiptTests(unittest.TestCase):
    def test_recorded_model_rows_cannot_be_removed_or_shortened(self):
        authority, cases, pins = retrieval.load_probe()
        original = (retrieval.HERE / "retrieval-results.json").read_bytes()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "retrieval-results.json"
            with patch.object(retrieval, "HERE", path.parent):
                report = json.loads(original)
                del report["methods"]["colbert:scoped"]
                path.write_text(json.dumps(report))
                with self.assertRaisesRegex(ValueError, "method roster"):
                    retrieval.check_replay(cases, authority, pins)

                report = json.loads(original)
                report["methods"]["colbert:scoped"]["rows"][0]["hits"].pop()
                path.write_text(json.dumps(report))
                with self.assertRaisesRegex(ValueError, "invalid ranking"):
                    retrieval.check_replay(cases, authority, pins)
