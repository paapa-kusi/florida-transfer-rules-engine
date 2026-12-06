"""Exercise the seal gate without reading any evaluation questions or labels."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from benchmarks.copilot.run_qa_holdout import _rows_for_holdout, prediction_artifact


class HoldoutSealTests(unittest.TestCase):
    def test_substituted_manifest_or_missing_holdout_ids_are_rejected(self):
        with TemporaryDirectory() as location:
            root = Path(location)
            manifest = root / "split_manifest.json"
            seal = root / "seal.json"
            manifest.write_text(json.dumps({"sha256": {}, "source_family": {"holdout": ["A", "B"]}}))
            truth = {"manifest_sha256": sha256(manifest.read_bytes()).hexdigest(), "holdout_ids": ["A"], "gold_sha256": "a" * 64}
            seal.write_text(json.dumps(truth))
            digest = sha256(seal.read_bytes()).hexdigest()
            with patch("benchmarks.copilot.run_qa_holdout._verified_packet") as open_rows:
                with self.assertRaisesRegex(ValueError, "exact held-out"):
                    _rows_for_holdout(manifest, seal, digest)
                with self.assertRaisesRegex(ValueError, "expected digest"):
                    _rows_for_holdout(manifest, seal, "f" * 64)
                open_rows.assert_not_called()

    def test_interrupted_attempt_consumes_reservation_without_publishing_output(self):
        with TemporaryDirectory() as location:
            output = Path(location) / "predictions.jsonl"
            with self.assertRaises(TimeoutError), prediction_artifact(output) as stage:
                stage.write("incomplete")
                raise TimeoutError
            self.assertFalse(output.exists())
            self.assertEqual(output.with_suffix(".jsonl.partial").read_text(), "incomplete")
            with self.assertRaises(FileExistsError), prediction_artifact(output):
                self.fail("The interrupted attempt must retain its reservation")
