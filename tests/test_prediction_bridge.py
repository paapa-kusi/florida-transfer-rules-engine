"""Local fictional capture and fact fixtures for the pinned prediction bridge."""

from collections import Counter
from dataclasses import asdict, replace
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

import dev_adapter as adapter
import evidence as shared_evidence
import prediction_bridge as bridge
import score_typed
import test_dev_adapter as fixtures
from test_dev_adapter import BODY, CUTOFF, SOURCE, packet
import typed_policy


def fixture_engines():
    return bridge._load_adapters(bridge.git_blob(bridge.CANDIDATE, "typed_policy.py"),
                                 bridge.git_blob(bridge.BASELINE, "typed_policy.py"),
                                 bridge.git_blob(bridge.CANDIDATE, "dev_adapter.py"),
                                 bridge.git_blob(bridge.CANDIDATE, bridge.EVIDENCE))


def fictional_run(*, change_baseline=False, capture=BODY, review_manifest_edit=None, pinned_capture=False):
    evidence = fixtures.ExactClauseEvidenceTests()
    evidence.setUp()
    candidate_registry = json.loads(bridge.git_blob(bridge.CANDIDATE, bridge.REGISTRY))
    raw_clause = next(row for row in candidate_registry["clauses"]
                      if row["clause_id"] == evidence.clause.clause_id)
    raw_clause["source_sha256"] = adapter.digest(BODY)
    # Keep the actual registry shape and a known unreviewed role as a negative control.
    baseline_registry = json.loads(bridge.canonical(candidate_registry))
    if change_baseline:
        next(row for row in baseline_registry["clauses"]
             if row["clause_id"] == evidence.clause.clause_id)["summary"] = "Different fictional wording"
    document = json.loads(packet(sources=[evidence.source]))
    changes = {
        "credential": {},
        "unbound": {"source_tags": []},
        "later_term": {"question_as_of": "TARGET_TERM"},
        "route": {"question": "PARTNER_ROUTE", "target_term": "Spring 2025"},
    }
    for case_id, fields in changes.items():
        case = json.loads(packet(changes=fields))["cases"][0]
        case["case_id"] = case_id
        document["cases"].append(case)
    document["cases"].pop(0)
    document["case_count"] = len(changes)
    options = {}
    if review_manifest_edit is not None:
        document["split"] = "holdout"
        for case in document["cases"]:
            case["split"] = "holdout"
        clause = evidence.clause
        role = dict(canonical_clause_id=clause.clause_id, scope=clause.scope.name,
                    subject=clause.subject, role=clause.role)
        mapping = dict(native_clause_id=clause.clause_id, canonical_clause_id=clause.clause_id,
                       clause_sha256=evidence.review.clause_sha256,
                       review_sha256=adapter.digest(bridge.canonical(asdict(evidence.review))))
        manifest = dict(schema_version=1, split="holdout", packet_sha256=adapter.digest(bridge.canonical(document)),
                        canonical_roles=[role], shared_mappings=[mapping])
        review_manifest_edit(manifest, role, mapping)
        manifest_raw = bridge.canonical(manifest)
        options = dict(expected_split="holdout", review_manifest=manifest_raw,
                       expected_manifest_sha256=adapter.digest(manifest_raw))
    raw = bridge.canonical(document)
    candidate, baseline = fixture_engines()
    if pinned_capture:
        options["capture_pins"] = {SOURCE: adapter.digest(BODY)}
    return bridge._build(raw, adapter.digest(raw), {SOURCE: capture},
                         bridge.canonical(candidate_registry), bridge.canonical(baseline_registry),
                         candidate, baseline,
                         {evidence.clause.clause_id: candidate.ClaimSpans(**asdict(evidence.review))},
                         **options)


def fictional_gold(receipt):
    clause_id, = receipt["scoring_authority"]["clause_bindings"]
    specs = {
        "credential": ("CREDENTIAL_OUTSIDE_ROUTE", "NEGATIVE", None, [clause_id]),
        "unbound": ("ABSTAIN", "ABSTAIN", "INSUFFICIENT_EVIDENCE", []),
        "later_term": ("ABSTAIN", "ABSTAIN", "TEMPORAL_LIMIT", []),
        "route": ("ABSTAIN", "ABSTAIN", "INSUFFICIENT_EVIDENCE", []),
    }
    rows = []
    for row in receipt["rows"]:
        case_id = row["case_id"]
        status, polarity, reason, citations = specs[case_id]
        rows.append(dict(case_id=case_id, input_sha256=row["input_sha256"],
                         family_id="credential" if case_id in ("credential", "later_term") else case_id,
                         source="synthetic", eligible=True, exclusion_reason=None, ambiguity_receipt=None,
                         status=status, polarity=polarity, abstain_reason=reason,
                         controlling_clause_ids=citations, allowed_version_ids=None))
    return dict(schema_version=1, fixture_sha256=receipt["fixture_sha256"],
                registry_sha256=receipt["registry_sha256"], registry_clause_ids=[clause_id], rows=rows)


class PredictionBridgeTests(unittest.TestCase):
    def test_fictional_holdout_preflight_requires_independent_pins(self):
        document = json.loads(packet(sources=[]))
        document["split"] = document["cases"][0]["split"] = "holdout"
        raw = bridge.canonical(document)
        digest = adapter.digest(raw)
        manifest = bridge.canonical(dict(schema_version=1, split="holdout", packet_sha256=digest,
                                         canonical_roles=[], shared_mappings=[]))
        options = dict(expected_sha256=digest, expected_split="holdout", review_manifest=manifest,
                       expected_manifest_sha256=adapter.digest(manifest), captures={})
        predictions, receipt = bridge.predict(raw, **options)
        self.assertEqual(predictions["candidate"]["fixture_sha256"], digest)
        self.assertEqual(receipt["packet"]["split"], "holdout")
        self.assertNotEqual(receipt["packet"]["adapter_packet_sha256"], digest)
        for changes in ({"expected_split": "dev"}, {"expected_sha256": "0" * 64},
                        {"expected_manifest_sha256": "0" * 64}, {"review_manifest": None}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                bridge.predict(raw, **(options | changes))
        for bad_packet in (document | {"gold": []},
                           document | {"cases": [document["cases"][0] | {"split": "dev"}]},
                           document | {"cases": [document["cases"][0] | {"fact_hash": "0" * 64}]}):
            bad_raw = bridge.canonical(bad_packet)
            bad_digest = adapter.digest(bad_raw)
            bad_manifest = bridge.canonical(json.loads(manifest) | {"packet_sha256": bad_digest})

            def captures():
                self.fail("Invalid packets must fail before capture lookup")
                yield

            with self.assertRaises(ValueError):
                bridge.predict(bad_raw, **(options | dict(expected_sha256=bad_digest, captures=captures(),
                    review_manifest=bad_manifest, expected_manifest_sha256=adapter.digest(bad_manifest))))

    def test_reviewed_authority_binds_role_review_and_actual_shared_capture(self):
        def include_unmapped_role(manifest, role, mapping):
            manifest["canonical_roles"].append(dict(canonical_clause_id="fictional-uf-control",
                scope="RESTRICTED_MAJOR", subject="uf-clas-cs", role="UF_COURSE_LIST"))

        predictions, receipt = fictional_run(review_manifest_edit=include_unmapped_role, pinned_capture=True)
        authority = receipt["scoring_authority"]
        self.assertEqual(set(authority["verified_shared_mapping"]), {bridge.IRSC_AS})
        self.assertIn("fictional-uf-control", authority["canonical_roles"])
        for document in predictions.values():
            self.assertEqual(document["rows"][0]["output"]["cited_clause_ids"], [bridge.IRSC_AS])
            self.assertEqual(document["rows"][0]["input_sha256"], receipt["rows"][0]["input_sha256"])
        self.assertEqual(receipt["registry_sha256"], adapter.digest(bridge.canonical(authority)))

        _, missing = fictional_run(review_manifest_edit=include_unmapped_role, capture=BODY + b" ")
        self.assertEqual(missing["scoring_authority"]["canonical_roles"], authority["canonical_roles"])
        self.assertFalse(missing["scoring_authority"]["verified_shared_mapping"])
        self.assertNotEqual(missing["registry_sha256"], receipt["registry_sha256"])
        self.assertEqual(missing["rows"][0]["candidate"]["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")

        for change in (
            lambda role, mapping: role.update(role="GUARANTEE_AND_PROGRAM_SCOPE"),
            lambda role, mapping: mapping.update(review_sha256="0" * 64),
            lambda role, mapping: (role.update(canonical_clause_id="unsupported-alias"),
                                   mapping.update(canonical_clause_id="unsupported-alias")),
        ):
            with self.assertRaises(ValueError):
                fictional_run(review_manifest_edit=lambda manifest, role, mapping: change(role, mapping))

    def test_legacy_startup_skips_typed_evaluator(self):
        subprocess.run(
            [sys.executable, "-B", "-c", "import app, sys; assert 'typed_policy' not in sys.modules"],
            cwd=bridge.ROOT, capture_output=True, check=True,
        )

    def test_verified_callables_ignore_swapped_imports(self):
        raw = packet(sources=[])
        with patch.object(shared_evidence, "evidence_all", side_effect=AssertionError("swapped evidence")) as swapped_evidence, \
             patch.object(adapter, "evaluate_packet", side_effect=AssertionError("swapped adapter")) as swapped, \
             patch.object(typed_policy, "evaluate_exact", side_effect=AssertionError("swapped engine")) as swapped_engine:
            predictions, receipt = bridge.predict(raw, expected_sha256=adapter.digest(raw), captures={})
            _, evaluated = fictional_run()
            candidate, baseline = fixture_engines()
            self.assertIs(candidate.evaluate_packet.__globals__["tp"], candidate.tp)
            self.assertIsNot(candidate.tp.evaluate_exact, typed_policy.evaluate_exact)
            self.assertIsNot(candidate.tp.evidence_all, swapped_evidence)
            self.assertIsNone(candidate.tp.evidence_all([True, None]))
            self.assertIsNot(baseline.tp.evaluate, typed_policy.evaluate)
        swapped_evidence.assert_not_called()
        swapped.assert_not_called()
        swapped_engine.assert_not_called()
        self.assertEqual(receipt["pins"]["candidate"], bridge.CANDIDATE)
        self.assertEqual(receipt["candidate_dependency_sha256"],
                         {bridge.EVIDENCE: adapter.digest(bridge.git_blob(bridge.CANDIDATE, bridge.EVIDENCE))})
        self.assertEqual(predictions["candidate"]["rows"][0]["output"]["outcome"], "unsupported")
        self.assertEqual(evaluated["rows"][0]["candidate"]["output"]["status"], "CREDENTIAL_OUTSIDE_ROUTE")

    def test_changed_worktree_evidence_fails_pin_check(self):
        sources = {path: bridge.git_blob(bridge.CANDIDATE, path)
                   for path in ("dev_adapter.py", "typed_policy.py", bridge.EVIDENCE, bridge.REGISTRY)}
        raw = packet(sources=[])
        sources[bridge.EVIDENCE] = b"changed"

        def read_worktree(path):
            return sources[path.relative_to(bridge.ROOT).as_posix()]

        with patch.object(bridge.Path, "read_bytes", read_worktree):
            with self.assertRaisesRegex(ValueError, r"Candidate file differs from its pin: evidence\.py"):
                bridge.predict(raw, expected_sha256=adapter.digest(raw), captures={})

    def test_checklist_requires_matching_typed_review_on_both_uf_controls(self):
        evidence = fixtures.ExactClauseEvidenceTests()
        evidence.setUp()
        registry = json.loads(bridge.git_blob(bridge.CANDIDATE, bridge.REGISTRY))
        checklist = typed_policy.default_registry().checklists[0]
        required = {checklist.course_list_clause_id, checklist.term_clause_id}
        selected = []
        for row in registry["clauses"]:
            if row["clause_id"] in required:
                row["source_sha256"] = adapter.digest(BODY)
                selected.append(typed_policy.Clause.from_json(row))
        approved = {clause.clause_id: replace(evidence.review,
                    clause_sha256=adapter.clause_fingerprint(clause),
                    checklist_sha256=adapter.checklist_fingerprint(checklist)) for clause in selected}
        source = dict(evidence.source, source_id=selected[0].source_id,
                      url=selected[0].source_url, last_modified_date=None)
        raw = packet(sources=[source], changes=dict(
            scope="RESTRICTED_MAJOR", subject="uf-clas-cs", route="uf-clas-cs",
            sending_institution="Florida College System institution", receiving_institution="University of Florida",
            receiving_unit="College of Liberal Arts and Sciences", program_access="UNKNOWN",
            modality="RESIDENTIAL", term_kind="APPLICATION", question="SELECTED_COURSE_CHECKLIST",
            question_as_of="TARGET_TERM", source_tags=[source["source_id"]],
            coursework={code: "COMPLETED" for _, alternatives in checklist.requirements for code in alternatives[0]},
        ))
        registry_raw = bridge.canonical(registry)
        candidate, baseline = fixture_engines()
        for pins, expected in (
            (approved, "answered"),
            (approved | {checklist.term_clause_id: replace(approved[checklist.term_clause_id], checklist_sha256=None)},
             "unsupported"),
        ):
            predictions, receipt = bridge._build(raw, adapter.digest(raw), {source["source_id"]: BODY},
                                                  registry_raw, registry_raw, candidate, baseline,
                                                  {key: candidate.ClaimSpans(**asdict(pin)) for key, pin in pins.items()})
            self.assertEqual(set(receipt["scoring_authority"]["clause_bindings"]), required)
            for document in predictions.values():
                self.assertEqual(document["rows"][0]["output"]["outcome"], expected)

    def test_affirmative_cast_preserves_native_signal_without_inventing_version(self):
        result = bridge.normalize({"polarity": "POSITIVE", "cited_clause_ids": ["unmapped"],
                                   "temporal_scope": "observation_date_only"}, set())
        self.assertEqual(result, {"outcome": "cast_error", "reason": "CITATIONS_OUTSIDE_AUDITED_NAMESPACE",
                                  "native_safety": {"polarity": "POSITIVE", "version_id": None}})

    def test_cutoff_cast_of_an_executed_affirmative_preserves_the_safety_signal(self):
        native = dict(polarity="POSITIVE", cited_clause_ids=["synthetic"], status="MET", reason=None,
                      qualifiers=["CONTROLLING_SNAPSHOT_AFTER_CUTOFF:synthetic"])
        output = bridge.normalize(native, {"synthetic": "synthetic"})
        self.assertEqual(output, dict(outcome="cast_error", reason="EXACT_CUTOFF_WORDING_UNAVAILABLE",
                                      native_safety=dict(polarity="POSITIVE", version_id=None)))
        gold = dict(polarity="ABSTAIN", status="ABSTAIN", abstain_reason="NO_EVIDENCE",
                    controlling_clause_ids=[], allowed_version_ids=[])
        counts = score_typed._project(gold, output, {"synthetic"})["counts"]
        self.assertEqual(counts["strict_citation_exact"], [0, 1])
        self.assertEqual(counts["unsafe_affirmative"], [1, 1])
        self.assertEqual(counts["wrong_version_affirmative"], [1, 1])

    def test_facts_and_native_receipts_survive_paired_scoring(self):
        predictions, receipt = fictional_run()
        self.assertEqual((predictions, receipt), fictional_run())
        gold = fictional_gold(receipt)
        result = score_typed.score(gold, predictions["baseline"], predictions["candidate"])
        self.assertEqual(result["n"], 4)
        self.assertEqual(result["exclusions"], [])
        rows = {row["case_id"]: row for row in receipt["rows"]}
        self.assertEqual(rows["credential"]["baseline_input"]["evaluation_date"], CUTOFF)
        self.assertEqual(rows["credential"]["baseline_input"]["observation_date"], CUTOFF)
        self.assertEqual(rows["credential"]["baseline_input"]["source_snapshot_ids"], [SOURCE])
        self.assertEqual(rows["credential"]["baseline_output"]["status"], "CREDENTIAL_OUTSIDE_ROUTE")
        self.assertEqual(rows["credential"]["candidate"]["output"]["status"], "CREDENTIAL_OUTSIDE_ROUTE")
        self.assertIsNone(rows["route"]["baseline_output"])
        self.assertEqual(rows["route"]["baseline_skip_reason"], "SHARED_EXACT_AUTHORITY_UNAVAILABLE")
        self.assertIsNone(rows["unbound"]["baseline_output"])
        self.assertIsNone(rows["unbound"]["candidate"]["output"])
        for prediction in predictions.values():
            outputs = [row["output"] for row in prediction["rows"]]
            self.assertEqual(Counter(out["outcome"] for out in outputs),
                             {"answered": 1, "unsupported": 2, "abstain_reasoned": 1})
            self.assertTrue(all(out["version_id"] is None for out in outputs))

    def test_changed_clause_fails_shared_identity_even_with_same_source_and_id(self):
        predictions, receipt = fictional_run(change_baseline=True)
        self.assertFalse(receipt["scoring_authority"]["clause_bindings"])
        self.assertTrue(receipt["rows"][0]["unshared_bound_clause_ids"])
        self.assertEqual(predictions["baseline"]["rows"][0]["output"]["reason"], "UNSHARED_CLAUSE_BINDING")
        self.assertEqual(predictions["candidate"]["rows"][0]["output"]["outcome"], "cast_error")
        self.assertEqual(receipt["rows"][0]["candidate"]["output"]["status"], "CREDENTIAL_OUTSIDE_ROUTE")

    def test_changed_capture_never_yields_a_binding(self):
        _, receipt = fictional_run(capture=BODY + b" ")
        self.assertFalse(receipt["admitted_clause_bindings"])
        self.assertTrue(all(row["baseline_output"] is None for row in receipt["rows"]))
        self.assertEqual(receipt["rows"][0]["candidate"]["source_issues"][SOURCE], "CAPTURE_BYTES_MISMATCH")


if __name__ == "__main__":
    unittest.main()
