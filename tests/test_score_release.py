"""Fictional release custody tests. No benchmark inputs are opened."""

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import prediction_bridge as bridge
import score_release as release
import score_typed
import typed_policy
from test_dev_adapter import packet


def encoded(value):
    return bridge.canonical(value) + b"\n"


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.out = self.root / "out"
        self.location = self.root / "release.json"
        self.packet = json.loads(packet(sources=[]))
        self.packet["split"] = self.packet["cases"][0]["split"] = "holdout"
        self.fact_asset = self.write("facts.json", self.packet)
        self.review = dict(schema_version=1, split="holdout", packet_sha256=self.fact_asset["sha256"],
                           canonical_roles=[], shared_mappings=[])
        review_asset = self.write("review.json", self.review)
        material = bridge._engine_sources()
        self.engines = bridge._engine_pins(material)
        authority = dict(schema_version=2, manifest_sha256=review_asset["sha256"],
                         canonical_roles={}, verified_shared_mapping={},
                         native_registry_sha256=self.engines["native_registry_sha256"])
        row = self.packet["cases"][0]
        self.gold = dict(schema_version=1, fixture_sha256=self.fact_asset["sha256"],
                         registry_sha256=release.digest(bridge.canonical(authority)), registry_clause_ids=[],
                         rows=[dict(case_id=row["case_id"], input_sha256=row["fact_hash"], family_id="fictional",
                                    source="synthetic", eligible=True, exclusion_reason=None, ambiguity_receipt=None,
                                    status="ABSTAIN", polarity="ABSTAIN", abstain_reason="INSUFFICIENT_EVIDENCE",
                                    controlling_clause_ids=[], allowed_version_ids=[])])
        self.manifest = dict(schema_version=1, split="holdout", facts=self.fact_asset, review_manifest=review_asset,
                             cases={row["case_id"]: row["fact_hash"]}, engine_pins=self.engines,
                             bridge_sha256=release.digest((bridge.ROOT/"prediction_bridge.py").read_bytes()),
                             scorer_sha256=release.digest((bridge.ROOT/"score_typed.py").read_bytes()),
                             authority_sha256=self.gold["registry_sha256"],
                             gold=self.write("gold.json", self.gold), captures=[])

    def write(self, path, value):
        raw = value if isinstance(value, bytes) else encoded(value)
        (self.root / path).write_bytes(raw)
        return dict(path=path, sha256=release.digest(raw))

    def run_release(self, pin=None):
        asset = self.write("release.json", self.manifest)
        return release.run(self.location, self.out, expected_sha256=pin or asset["sha256"])

    def run_isolated(self, manifest=None, out=None):
        asset = self.write("release.json", self.manifest if manifest is None else manifest)
        result = subprocess.run(
            [sys.executable, "-I", "-S", "-B", "score_release.py", str(self.location),
             str(self.out if out is None else out), "--manifest-sha256", asset["sha256"]],
            cwd=bridge.ROOT, capture_output=True, text=True,
        )
        return result, self.root / f".release-attempt-{asset['sha256']}"

    def test_isolated_cli_completes_fictional_release_and_consumes_the_attempt(self):
        result, marker = self.run_isolated()
        self.assertEqual(result.returncode, 0, result.stderr)
        custody_path = self.out / "result" / "custody.json"
        self.assertEqual(result.stdout.strip(), str(custody_path))
        custody = json.loads(custody_path.read_bytes())
        self.assertTrue(custody["custody_verified"])
        seal = self.out / "predictions" / "seal.json"
        self.assertEqual(custody["prediction_seal_sha256"], release.digest(seal.read_bytes()))
        for name, digest in json.loads(seal.read_bytes())["artifacts"].items():
            self.assertEqual(release.digest((seal.parent / name).read_bytes()), digest)
        score = self.out / "result" / "score.json"
        self.assertEqual(custody["score_sha256"], release.digest(score.read_bytes()))
        self.assertEqual(json.loads(score.read_bytes())["report_kind"], "diagnostic_metrics")
        self.assertEqual(json.loads(marker.with_suffix(".json").read_bytes())["status"], "started")

        # If the retry ran prediction or gold validation, the modified bytes would fail their pins.
        self.write("facts.json", b"changed fictional facts")
        self.write("gold.json", b"changed fictional gold")
        retry, _ = self.run_isolated(out=self.root / "second")
        self.assertEqual(retry.returncode, 2, retry.stderr)
        self.assertIn(marker.name, retry.stderr)
        self.assertNotIn("SHA-256", retry.stderr)
        self.assertFalse((self.root / "second").exists())
        self.assertFalse(marker.with_suffix(".failed.json").exists())

    def test_isolated_cli_rejects_malformed_bootstrap_json_before_seal(self):
        (self.root / "gold.json").unlink()
        for raw, diagnostic in (
            (b'{"split":"dev","split":"holdout"}', "duplicate JSON key"),
            (b'{"nested":[1e999]}', "Non-finite JSON number"),
            (b'{"nested":[NaN]}', "Non-finite JSON number"),
            (b"[" * 80 + b"]" * 80, "nesting"),
            (b"[" * 5000 + b"]" * 5000, "nesting"),
        ):
            with self.subTest(diagnostic=diagnostic, size=len(raw)):
                result, marker = self.run_isolated(manifest=raw)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(diagnostic, result.stderr)
                self.assertFalse(self.out.exists())
                self.assertTrue(marker.with_suffix(".json").exists())
                self.assertEqual(json.loads(marker.with_suffix(".failed.json").read_bytes())["error_type"], "ValueError")
        self.manifest["facts"] = self.write("facts.json", b"[" * 80 + b"]" * 80)
        result, marker = self.run_isolated()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("nesting", result.stderr)
        self.assertTrue(marker.with_suffix(".failed.json").exists())
        self.assertFalse(self.out.exists())

    def test_isolated_cli_checks_malformed_gold_after_sealing(self):
        self.manifest["gold"] = self.write("gold.json", b"[" * 80 + b"]" * 80)
        result, marker = self.run_isolated()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("nesting", result.stderr)
        self.assertTrue((self.out / "predictions" / "seal.json").is_file())
        self.assertFalse((self.out / "result").exists())
        self.assertEqual(json.loads(marker.with_suffix(".failed.json").read_bytes())["error_type"], "ValueError")

    def assert_never_reads(self, denied, action):
        original = release._read_input

        def checked(root_fd, asset):
            self.assertNotIn(asset["path"], denied)
            return original(root_fd, asset)

        with patch.object(release, "_read_input", side_effect=checked):
            action()

    def test_seal_precedes_gold_and_another_output_cannot_repeat(self):
        original = release._read_input

        def check_order(root_fd, asset):
            if asset["path"] == "gold.json":
                seal = json.loads((self.out / "predictions" / "seal.json").read_bytes())
                for name, expected in seal["artifacts"].items():
                    self.assertEqual(release.digest((self.out / "predictions" / name).read_bytes()), expected)
                self.assertFalse((self.out / "result").exists())
            return original(root_fd, asset)

        with patch.object(release, "_read_input", side_effect=check_order), \
             patch.object(bridge, "predict", side_effect=AssertionError("ambient bridge")), \
             patch.object(score_typed, "score", side_effect=AssertionError("ambient scorer")):
            custody = self.run_release()
        first = self.out
        self.out = self.root / "second"
        def retry():
            with self.assertRaisesRegex(FileExistsError, "attempt"):
                self.run_release()
        self.assert_never_reads({"facts.json", "gold.json"}, retry)
        self.assertFalse(self.out.exists())
        self.assertTrue(custody["custody_verified"])
        report = json.loads((first/"result"/"score.json").read_bytes())
        self.assertEqual(report["report_kind"], "diagnostic_metrics")
        self.assertEqual(report["promotion"]["status"], "unverified")
        self.assertEqual(report["splits"]["primary"]["metrics"]["unsupported"]["candidate"]["numerator"], 1)

    def test_wrong_hashes_case_pins_and_engine_pins_stop_before_gold(self):
        original = copy.deepcopy(self.manifest)

        def reject(pin=None):
            with self.assertRaises(ValueError):
                self.run_release(pin)
            self.assertFalse(self.out.exists())

        self.assert_never_reads({"gold.json"}, lambda: reject("0" * 64))
        for field, value in (
            ("cases", {"different-case": next(iter(original["cases"].values()))}),
            ("cases", {"synthetic": "0" * 64}),
            ("facts", original["facts"] | {"sha256": "0" * 64}),
            ("engine_pins", {}),
            ("engine_pins", None),
            ("bridge_sha256", "0" * 64),
            ("scorer_sha256", "0" * 64),
            ("authority_sha256", "0" * 64),
        ):
            with self.subTest(field=field, value=value):
                self.manifest = original | {field: value}
                self.assert_never_reads({"gold.json"}, reject)

    def test_duplicate_case_or_rehashed_packet_with_changed_facts_is_rejected(self):
        bad_packet = copy.deepcopy(self.packet)
        bad_packet["cases"][0]["facts"]["target_term"] = "Fall 2027"
        duplicate = self.packet | {"cases": self.packet["cases"] * 2, "case_count": 2}
        for value in (bad_packet, duplicate):
            with self.subTest(case_count=value["case_count"]):
                self.manifest["facts"] = self.write("facts.json", value)
                self.review["packet_sha256"] = self.manifest["facts"]["sha256"]
                self.manifest["review_manifest"] = self.write("review.json", self.review)

                def reject():
                    with self.assertRaisesRegex(ValueError, "fact_hash|Duplicate case"):
                        self.run_release()
                    self.assertFalse(self.out.exists())

                self.assert_never_reads({"gold.json"}, reject)

    def test_duplicate_or_extra_capture_plan_fails_before_capture_access(self):
        asset = dict(path="capture.html", sha256="a" * 64, source_id="fictional-extra")
        for items in ([asset], [asset, asset | {"path": "other.html"}],
                      [asset, asset | {"source_id": "another"}], [asset | {"path": "../capture.html"}]):
            with self.subTest(items=items):
                self.manifest["captures"] = items

                def reject():
                    with self.assertRaises(ValueError):
                        self.run_release()

                self.assert_never_reads({"capture.html", "other.html", "../capture.html", "gold.json"}, reject)

    def test_capture_hash_mismatch_stops_before_gold(self):
        candidate = typed_policy.default_registry()
        clause = next(clause for clause in candidate.clauses if clause.clause_id == bridge.IRSC_AS)
        import dev_adapter
        review = dev_adapter.REVIEWED_CLAIMS[clause.clause_id]
        self.packet["official_sources"] = [dict(source_id=clause.source_id, url=clause.source_url,
            sha256=clause.source_sha256, bytes=5, http_status=200, section=review.section,
            source_origin="official_verified", is_official_source=True, publication_date=None,
            last_modified_date=clause.last_modified_date.isoformat(),
            source_observed_date=clause.source_observed_date.isoformat())]
        self.manifest["facts"] = self.write("facts.json", self.packet)
        self.review["packet_sha256"] = self.manifest["facts"]["sha256"]
        self.manifest["review_manifest"] = self.write("review.json", self.review)
        (self.root/"capture.html").write_bytes(b"wrong")
        self.manifest["captures"] = [dict(path="capture.html", sha256=clause.source_sha256, source_id=clause.source_id)]

        def reject():
            with self.assertRaisesRegex(ValueError, "capture.html.*SHA-256"):
                self.run_release()

        self.assert_never_reads({"gold.json"}, reject)

    def test_pinned_gold_hash_and_semantic_alignment_fail_after_seal(self):
        self.manifest["gold"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "gold.json.*SHA-256"):
            self.run_release()
        self.assertTrue((self.out/"predictions"/"seal.json").exists())
        self.assertFalse((self.out/"result").exists())
        failed, = self.root.glob(".release-attempt-*.failed.json")
        self.assertEqual(json.loads(failed.read_bytes())["status"], "failed")
        self.out = self.root / "alignment"
        self.gold["rows"][0]["input_sha256"] = "0" * 64
        self.manifest["gold"] = self.write("gold.json", self.gold)
        with self.assertRaisesRegex(ValueError, "input_sha256"):
            self.run_release()
        self.assertTrue((self.out/"predictions"/"seal.json").exists())
        self.assertFalse((self.out/"result").exists())

    def test_cancellation_during_gold_keeps_the_seal_without_result(self):
        original = release._read_input

        def cancel(root_fd, asset):
            if asset["path"] == "gold.json":
                raise KeyboardInterrupt
            return original(root_fd, asset)

        with patch.object(release, "_read_input", side_effect=cancel), self.assertRaises(KeyboardInterrupt):
            self.run_release()
        self.assertTrue((self.out/"predictions"/"seal.json").exists())
        self.assertFalse((self.out/"result").exists())
        cancelled, = self.root.glob(".release-attempt-*.cancelled.json")
        self.assertEqual(json.loads(cancelled.read_bytes())["status"], "cancelled")
        self.out = self.root / "retry"
        with self.assertRaisesRegex(FileExistsError, "attempt"):
            self.run_release()
        self.assertFalse(self.out.exists())

    def test_prediction_tampering_during_result_staging_prevents_publication(self):
        original = release._sync_directory

        def tamper(path):
            if path.name == "result":
                (self.out/"predictions"/"baseline.json").write_bytes(b"changed")
            return original(path)

        with patch.object(release, "_sync_directory", side_effect=tamper):
            with self.assertRaisesRegex(ValueError, "baseline.json.*SHA-256"):
                self.run_release()
        self.assertFalse((self.out/"result").exists())

    def test_preexisting_result_directory_is_not_replaced(self):
        original = release._read_input

        def create_result(root_fd, asset):
            if asset["path"] == "gold.json":
                (self.out/"result").mkdir()
            return original(root_fd, asset)

        with patch.object(release, "_read_input", side_effect=create_result):
            with self.assertRaisesRegex(FileExistsError, "stage already exists"):
                self.run_release()
        self.assertEqual(list((self.out/"result").iterdir()), [])

    def test_sync_failure_after_result_rename_records_failed_attempt(self):
        original = release._sync_directory

        def fail_after_rename(path):
            if path == self.out and (path / "result").exists():
                raise OSError("fictional result directory sync failure")
            return original(path)

        with patch.object(release, "_sync_directory", side_effect=fail_after_rename):
            with self.assertRaisesRegex(OSError, "result directory sync failure"):
                self.run_release()
        self.assertTrue((self.out / "result" / "custody.json").is_file())
        failed, = self.root.glob(".release-attempt-*.failed.json")
        self.assertEqual(json.loads(failed.read_bytes())["status"], "failed")
        self.out = self.root / "retry"
        with self.assertRaisesRegex(FileExistsError, "attempt"):
            self.run_release()

    def test_run_root_must_be_private_canonical_and_contain_the_output(self):
        manifest = self.write("release.json", self.manifest)
        alias = self.root / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(OSError):
            release.run(alias / "release.json", alias / "out", expected_sha256=manifest["sha256"])
        self.root.chmod(0o750)
        try:
            with self.assertRaisesRegex(ValueError, "private"):
                self.run_release()
        finally:
            self.root.chmod(0o700)
        self.out = self.root / "nested" / "out"
        with self.assertRaisesRegex(ValueError, "direct child"):
            self.run_release()
        self.assertFalse(list(self.root.glob(".release-attempt-*")))

    def test_release_root_rejects_a_second_active_custodian(self):
        root_fd = release._open_release_root(self.root)
        try:
            with self.assertRaisesRegex(BlockingIOError, "active custodian"):
                self.run_release()
        finally:
            os.close(root_fd)
        self.assertFalse(list(self.root.glob(".release-attempt-*")))

    def test_symlinked_input_and_reused_output_are_rejected(self):
        (self.root/"review.json").rename(self.root/"indirect.json")
        (self.root/"review.json").symlink_to("indirect.json")
        with self.assertRaises(OSError):
            self.run_release()
        self.assertFalse(self.out.exists())
        self.out.mkdir()
        with self.assertRaises(FileExistsError):
            self.run_release()


if __name__ == "__main__":
    unittest.main()
