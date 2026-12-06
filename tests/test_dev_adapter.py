"""Synthetic evidence tests. No real capture, benchmark label or holdout fixture is read."""

from contextlib import redirect_stderr
from dataclasses import replace
from datetime import date
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import dev_adapter

from dev_adapter import ClaimSpans, checklist_fingerprint, clause_fingerprint, evaluate_packet
import typed_policy as tp


def digest(raw):
    return sha256(raw).hexdigest()


SOURCE = "SRC-IRSC-DC-PAGE"
BODY = b"<p>synthetic reviewed credential exclusion</p>"
SPAN = b"synthetic reviewed credential exclusion"
OPTIONAL = "SRC-UCF-NEWS-2025-10-20"
CUTOFF = "2026-12-06"


def packet(*, changes=None, sources=None):
    facts = dict(
        scope="INSTITUTION_PARTNER", subject="irsc->ucf", route="irsc->ucf",
        sending_institution="Indian River State College", receiving_institution="University of Central Florida",
        receiving_unit="Institutional General Admission", program_access="NOT_LIMITED_ACCESS",
        modality="NOT_APPLICABLE", term_kind="ENTRY", target_term="Spring 2027",
        question="CREDENTIAL_QUALIFIES", question_as_of="OBSERVATION_DATE",
        evaluation_date=CUTOFF, observation_date=CUTOFF, source_origin="official_verified",
        pre_cutoff_artifact_sha256=None, source_tags=[SOURCE], coursework={},
        award={"kind": "AS_OTHER", "status": "AWARDED", "award_term": "Fall 2026"}, unmodeled_context={},
    )
    facts.update(changes or {})
    packed = json.dumps(facts, sort_keys=True, separators=(",", ":")).encode()
    return json.dumps(dict(
        schema_version="florida-overnight-facts.v1", split="dev", is_synthetic=True,
        contains_labels_or_predictions=False, official_sources=sources, case_count=1,
        cases=[dict(case_id="synthetic", split="dev", is_synthetic=True, facts=facts, fact_hash=digest(packed))],
    )).encode()


class ExactClauseEvidenceTests(unittest.TestCase):
    def setUp(self):
        base = tp.default_registry()
        clause = next(c for c in base.clauses if c.role == "AS_NONE")
        self.clause = replace(clause, source_sha256=digest(BODY))
        self.registry = tp.Registry([self.clause, *(c for c in base.clauses if c.role == "PARTNER_TERM")])
        self.review = ClaimSpans(clause_fingerprint(self.clause), "Reviewed section", ((3, 3 + len(SPAN), digest(SPAN)),))
        self.source = dict(
            source_id=SOURCE, url=self.clause.source_url, sha256=digest(BODY), bytes=len(BODY),
            http_status=200, is_official_source=True, section=self.review.section, source_origin="official_verified",
            publication_date=None, last_modified_date="2026-07-01", source_observed_date=CUTOFF,
        )

    def run_case(self, *, changes=None, sources=None, captures=None, review=None, expected=None):
        raw = packet(changes=changes, sources=[self.source] if sources is None else sources)
        return evaluate_packet(raw, {SOURCE: BODY} if captures is None else captures, registry=self.registry,
                               reviewed_claims={self.clause.clause_id: review or self.review},
                               expected_sha256=expected or digest(raw))["rows"][0]

    def test_exact_claim_can_control_with_an_unsupported_optional_tag(self):
        optional = {**self.source, "source_id": OPTIONAL, "url": "https://example.invalid/"}
        result = self.run_case(changes={"source_tags": [OPTIONAL, SOURCE]}, sources=[self.source, optional])
        self.assertEqual(result["status"], "CREDENTIAL_OUTSIDE_ROUTE")
        self.assertEqual(result["output"]["cited_clause_ids"], [self.clause.clause_id])
        self.assertEqual(result["output"]["context_clause_ids"], [])
        self.assertEqual(result["source_issues"], {OPTIONAL: "CAPTURE_METADATA_MISMATCH"})

        route = self.run_case(changes={"question": "PARTNER_ROUTE", "source_tags": [OPTIONAL, SOURCE]},
                              sources=[self.source, optional])
        self.assertEqual(route["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")
        self.assertEqual(route["output"]["cited_clause_ids"], [])

    def test_source_capture_does_not_supply_unregistered_clauses_from_same_page(self):
        result = self.run_case(changes={"question": "LIMITED_ACCESS_ADMISSION", "program_access": "LIMITED_ACCESS",
                                        "receiving_unit": "Limited-Access Major Unit"})
        self.assertEqual(result["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")
        self.assertEqual(result["output"]["cited_clause_ids"], [])

    def test_wrong_institution_source_span_or_bytes_cannot_support_a_decision(self):
        for changes, sources, captures, reason in (
            ({"sending_institution": "Valencia College"}, None, None, "UNSUPPORTED_INSTITUTION_SCOPE"),
            ({"receiving_institution": "University of Florida"}, None, None, "UNSUPPORTED_INSTITUTION_SCOPE"),
            ({}, [{**self.source, "url": "https://example.invalid/"}], None, "UNSUPPORTED_REQUIRED_EVIDENCE"),
            ({}, [{**self.source, "section": "Wrong span"}], None, "UNSUPPORTED_REQUIRED_EVIDENCE"),
            ({}, [{**self.source, "sha256": "0" * 64}], None, "UNSUPPORTED_REQUIRED_EVIDENCE"),
            ({}, None, {SOURCE: BODY.replace(b"reviewed", b"invented")}, "UNSUPPORTED_REQUIRED_EVIDENCE"),
            ({}, None, {}, "UNSUPPORTED_REQUIRED_EVIDENCE"),
            ({"source_tags": []}, None, None, "UNSUPPORTED_REQUIRED_EVIDENCE"),
        ):
            with self.subTest(changes=changes, sources=sources, captures=captures):
                result = self.run_case(changes=changes, sources=sources, captures=captures)
                self.assertEqual(result["status"], reason)
                if captures is None:
                    self.assertIsNone(result["output"])
                else:
                    self.assertEqual(result["output"]["cited_clause_ids"], [])
                    self.assertIn(f"EXACT_CUTOFF_WORDING_UNAVAILABLE:{self.clause.clause_id}",
                                  result["output"]["qualifiers"])

    def test_claim_span_must_match_bytes_and_clause_role(self):
        for review in (replace(self.review, spans=((3, 5, digest(SPAN)),)),
                       replace(self.review, clause_sha256="0" * 64)):
            result = self.run_case(review=review)
            self.assertEqual(result["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")
            self.assertEqual(result["source_issues"], {SOURCE: "CLAIM_SPAN_NOT_VERIFIED"})

    def test_review_cannot_be_rebound_to_a_different_clause_or_capture(self):
        for fields, contact, body in (
            ({"source_id": "OTHER"}, {"source_id": "OTHER"}, BODY),
            ({"source_url": "https://example.invalid"}, {"url": "https://example.invalid"}, BODY),
            ({"source_sha256": digest(BODY + b" ")}, {"sha256": digest(BODY + b" "), "bytes": len(BODY) + 1}, BODY + b" "),
            ({"scope": tp.Scope.RESTRICTED_MAJOR}, {}, BODY),
            ({"subject": "valencia->ucf"}, {}, BODY),
            ({"tense": tp.Tense.DATED_STATEMENT}, {}, BODY),
            ({"publication_date": date(2026, 5, 1)}, {"publication_date": "2026-05-01"}, BODY),
            ({"last_modified_date": None}, {"last_modified_date": None}, BODY),
            ({"source_observed_date": date(2026, 6, 1)}, {"source_observed_date": "2026-06-01"}, BODY),
            ({"provenance_status": "UNVERIFIED"}, {}, BODY),
        ):
            with self.subTest(fields=fields):
                rebound = replace(self.clause, **fields)
                self.registry = tp.Registry([rebound])
                row = self.run_case(changes={"source_tags": [rebound.source_id]},
                                    sources=[{**self.source, **contact}], captures={rebound.source_id: body})
                self.assertEqual(row["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")
                self.assertEqual(row["source_issues"], {rebound.source_id: "CLAIM_SPAN_NOT_VERIFIED"})
        unverified = replace(self.clause, provenance_status="UNVERIFIED")
        self.registry = tp.Registry([unverified])
        row = self.run_case(review=replace(self.review, clause_sha256=clause_fingerprint(unverified)))
        self.assertEqual(row["bound_clause_ids"], [])

    def test_plain_values_cannot_be_injected_in_typed_clause_fields(self):
        for field, value in (
            ("scope", self.clause.scope.name), ("tense", self.clause.tense.name),
            ("event_kind", self.clause.event_kind.name), ("term_kind", "ENTRY"), ("from_term", "Fall 2025"),
            ("publication_date", CUTOFF), ("last_modified_date", CUTOFF), ("source_observed_date", CUTOFF),
        ):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                replace(self.clause, **{field: value})
        self.assertNotEqual(clause_fingerprint(self.clause), self.clause.source_sha256)

    def test_injected_bad_date_is_rejected_before_capture_lookup(self):
        invalid = replace(self.clause)
        object.__setattr__(invalid, "source_observed_date", CUTOFF)
        self.registry.clauses = (invalid,)
        with patch.object(dev_adapter, "_claims") as lookup:
            with self.assertRaisesRegex(ValueError, "source_observed_date"):
                self.run_case()
            lookup.assert_not_called()

    def test_reviewed_span_rejects_malformed_pre_cutoff_artifact_claim(self):
        clause = replace(self.clause, pre_cutoff_artifact_sha256="unverified")
        self.registry = tp.Registry([clause])
        row = self.run_case(review=replace(self.review, clause_sha256=clause_fingerprint(clause)))
        self.assertEqual(row["source_issues"], {SOURCE: "CLAIM_SPAN_NOT_VERIFIED"})
        self.assertEqual(row["bound_clause_ids"], [])

    def test_call_uses_snapshots_of_inputs_even_if_caller_rebinds_them(self):
        reviews = {self.clause.clause_id: self.review}
        captures = {SOURCE: BODY}
        raw = packet(sources=[self.source])
        original = dev_adapter._claims

        def rebind(*args):
            self.registry.clauses = ()
            self.registry.checklists = ()
            reviews.clear()
            captures.clear()
            return original(*args)

        with patch.object(dev_adapter, "_claims", side_effect=rebind):
            receipt = evaluate_packet(raw, captures, registry=self.registry, reviewed_claims=reviews, expected_sha256=digest(raw))
        self.assertEqual(receipt["rows"][0]["status"], "CREDENTIAL_OUTSIDE_ROUTE")

    def test_entire_checklist_must_be_pinned_before_it_can_decide(self):
        base = tp.default_registry()
        checklist = base.checklists[0]
        clauses = tuple(replace(clause, source_sha256=digest(BODY)) for clause in base.clauses
                        if clause.clause_id in {checklist.course_list_clause_id, checklist.term_clause_id})
        reviews = {clause.clause_id: replace(self.review, clause_sha256=clause_fingerprint(clause),
                                           checklist_sha256=checklist_fingerprint(checklist)) for clause in clauses}
        source = {**self.source, "source_id": clauses[0].source_id, "url": clauses[0].source_url,
                  "last_modified_date": None}
        facts = dict(scope="RESTRICTED_MAJOR", subject="uf-clas-cs", route="uf-clas-cs",
                     sending_institution="Florida College System institution", receiving_institution="University of Florida",
                     receiving_unit="College of Liberal Arts and Sciences", program_access="UNKNOWN",
                     modality="RESIDENTIAL", term_kind="APPLICATION", question="SELECTED_COURSE_CHECKLIST",
                     question_as_of="TARGET_TERM", source_tags=[source["source_id"]])
        full_courses = {code: "COMPLETED" for _, alternatives in checklist.requirements for code in alternatives[0]}

        def outcome(candidate, coursework, approved=reviews):
            raw = packet(changes={**facts, "coursework": coursework}, sources=[source])
            return evaluate_packet(raw, {source["source_id"]: BODY}, expected_sha256=digest(raw),
                                   registry=tp.Registry(clauses, [candidate]), reviewed_claims=approved)["rows"][0]

        self.assertEqual(outcome(checklist, full_courses)["status"], "MET")
        pending = outcome(checklist, {**full_courses, "MAC2311": "IN_PROGRESS"})
        self.assertEqual(pending["status"], "ABSTAIN")
        self.assertEqual(pending["output"]["reason"], "INSUFFICIENT_EVIDENCE")
        self.assertEqual(pending["output"]["cited_clause_ids"], [])
        shortened = replace(checklist, requirements=checklist.requirements[:1], list_only_requirements=())
        wrong_codes = replace(checklist, requirements=tuple(
            (name, (("COP3502",),)) if name == "MAC2311" else (name, alternatives)
            for name, alternatives in checklist.requirements))
        wrong_reference = replace(checklist, term_clause_id=checklist.course_list_clause_id)
        for candidate in (shortened, wrong_codes, wrong_reference):
            with self.subTest(candidate=candidate.checklist_id, requirements=candidate.requirements):
                row = outcome(candidate, {**full_courses, "COP3502": "COMPLETED"})
                self.assertEqual(row["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")
                self.assertEqual(row["output"]["cited_clause_ids"], [])
        self.assertEqual(outcome(shortened, {"MAC2311": "COMPLETED"})["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")
        missing_pin = {**reviews, checklist.term_clause_id: replace(reviews[checklist.term_clause_id], checklist_sha256=None)}
        self.assertEqual(outcome(checklist, full_courses, missing_pin)["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")

    def test_cutoff_and_forged_artifact_do_not_admit_evidence(self):
        early = {"evidence_cutoff_date": "2026-06-30"}
        result = self.run_case(changes=early)
        self.assertEqual(result["status"], "ABSTAIN")
        self.assertEqual(result["output"]["cited_clause_ids"], [])
        forged = self.run_case(changes={**early, "pre_cutoff_artifact_sha256": digest(BODY)})
        self.assertEqual((forged["status"], forged["output"]),
                         ("UNSUPPORTED_SYNTHETIC_OR_UNVERIFIED_ARTIFACT", None))

    def test_issuer_dates_do_not_authenticate_later_observed_wording(self):
        partner = next(clause for clause in self.registry.clauses if clause.role == "PARTNER_TERM")
        partner = replace(partner, source_sha256=digest(BODY))
        contact = {**self.source, "source_id": OPTIONAL, "url": partner.source_url,
                   "publication_date": "2025-10-20", "last_modified_date": "2025-10-21"}
        spans = replace(self.review, clause_sha256=clause_fingerprint(partner))
        for cutoff, status, qualifier in (
            ("2025-10-19", "UNSUPPORTED_REQUIRED_EVIDENCE", "SOURCE_NOT_YET_PUBLISHED"),
            ("2025-10-20", "UNSUPPORTED_REQUIRED_EVIDENCE", "SOURCE_MODIFIED_AFTER_CUTOFF"),
            ("2025-10-21", "UNSUPPORTED_REQUIRED_EVIDENCE", f"EXACT_CUTOFF_WORDING_UNAVAILABLE:{partner.clause_id}"),
            (CUTOFF, "PRELAUNCH_NOT_AVAILABLE", None),
        ):
            with self.subTest(cutoff=cutoff):
                raw = packet(changes={"source_tags": [OPTIONAL], "question": "PARTNER_ROUTE",
                                      "question_as_of": "TARGET_TERM", "target_term": "Summer 2025",
                                      "evidence_cutoff_date": cutoff}, sources=[contact])
                row = evaluate_packet(raw, {OPTIONAL: BODY}, expected_sha256=digest(raw),
                                      registry=tp.Registry([partner]), reviewed_claims={partner.clause_id: spans})["rows"][0]
                self.assertEqual(row["status"], status)
                self.assertEqual(row["output"]["cited_clause_ids"],
                                 [partner.clause_id] if cutoff == CUTOFF else [])
                if qualifier:
                    self.assertIn(qualifier, row["output"]["qualifiers"])

    def test_malformed_fact_names_case_and_field_before_source_lookup(self):
        for field, value, path in (
            ("subject", [], "subject"), ("scope", "BAD_SCOPE", "scope"),
            ("question", {}, "question"), ("term_kind", "BAD_TERM_KIND", "term_kind"),
            ("program_access", [], "program_access"), ("evaluation_date", "2026-02-30", "evaluation_date"),
            ("award", {"kind": [], "status": "AWARDED", "award_term": None}, "award.kind"),
            ("coursework", {"MAC2311": []}, "coursework.MAC2311"),
            ("unmodeled_context", [], "unmodeled_context"),
        ):
            with self.subTest(field=field), patch.object(dev_adapter, "_claims") as lookup:
                with self.assertRaisesRegex(ValueError, rf"synthetic\.{path}:"):
                    self.run_case(changes={"source_tags": [], field: value})
                lookup.assert_not_called()

    def test_sensitivity_preserves_scope_but_emits_no_nested_evidence(self):
        row = self.run_case(changes={"question_as_of": "TARGET_TERM"})
        self.assertEqual(row["status"], "ABSTAIN")
        self.assertEqual(row["output"]["cited_clause_ids"], [])
        sensitivity = row["output"]["observation_sensitivity"]
        self.assertEqual(sensitivity["status"], "CREDENTIAL_OUTSIDE_ROUTE")
        self.assertFalse(sensitivity["scored"])
        self.assertIn("Observation-date reading", sensitivity["note"])
        self.assertEqual((sensitivity["cited_clause_ids"], sensitivity["qualifiers"]), ([], []))

    def test_facts_only_receipt_binds_each_case_and_its_admitted_clause(self):
        raw = packet(sources=[self.source])
        receipt = evaluate_packet(raw, {SOURCE: BODY}, registry=self.registry,
                                  reviewed_claims={self.clause.clause_id: self.review}, expected_sha256=digest(raw))
        self.assertEqual(receipt["rows"][0]["fact_hash"], json.loads(raw)["cases"][0]["fact_hash"])
        self.assertEqual(receipt["clause_bindings"], {
            self.clause.clause_id: {"source_id": SOURCE, "capture_sha256": digest(BODY),
                                   "clause_sha256": clause_fingerprint(self.clause)},
        })

    def test_malformed_notice_digest_and_capture_numbers_fail_before_lookup(self):
        for changes, contacts, field in (
            ({"scope_notice": {}}, None, "scope_notice"),
            ({"pre_cutoff_artifact_sha256": "z" * 64}, None, "pre_cutoff_artifact_sha256"),
            ({"source_origin": "synthetic_qualification", "pre_cutoff_artifact_sha256": "synthetic-sha256-forged"},
             None, "pre_cutoff_artifact_sha256"),
            ({}, [{**self.source, "http_status": 200.0}], "http_status"),
            ({}, [{**self.source, "bytes": float(len(BODY))}], "bytes"),
            ({}, [{**self.source, "sha256": "z" * 64}], "sha256"),
        ):
            with self.subTest(field=field), patch.object(dev_adapter, "_claims") as lookup:
                with self.assertRaisesRegex(ValueError, field):
                    self.run_case(changes=changes, sources=contacts)
                lookup.assert_not_called()

    def test_json_rejects_duplicate_nonfinite_and_excessively_nested_values(self):
        raw = packet(changes={"unmodeled_context": {"nested": "placeholder"}}, sources=[self.source])
        for invalid, error in (
            (b'{"key":1,"key":2}', "Duplicate JSON key"),
            (b'{"key":NaN}', "Non-finite JSON number"),
            (b'{"key":Infinity}', "Non-finite JSON number"),
            (b'{"key":-1e400}', "Non-finite JSON number"),
            (b"[" * 70 + b"null" + b"]" * 70, "maximum depth"),
            (b"[" * 1200 + b"null" + b"]" * 1200, "maximum depth"),
        ):
            document = raw.replace(b'"placeholder"', invalid)
            with self.subTest(error=error), patch.object(dev_adapter, "_claims") as lookup:
                with self.assertRaisesRegex(ValueError, error):
                    evaluate_packet(document, {SOURCE: BODY}, expected_sha256=digest(document),
                                    registry=self.registry, reviewed_claims={})
                lookup.assert_not_called()

    def test_contact_schema_rejects_malformed_records_without_consuming_captures(self):
        cases = (
            ("official_sources", {**self.source, "source_origin": "official_verifed"}, "source_origin"),
            ("official_sources", {**self.source, "observed_utc": {}}, "observed_utc"),
            ("official_sources", {**self.source, "observed_utc": "2026-12-06"}, "observed_utc"),
            ("official_sources", {**self.source, "page_created_meta_utc": []}, "page_created_meta_utc"),
            ("official_sources", {**self.source, "provenance_limits": [{}]}, "provenance_limits"),
            ("official_sources", {**self.source, "publisher": []}, "publisher"),
            ("official_sources", {**self.source, "reuse_status": None}, "reuse_status"),
            ("official_sources", {**self.source, "verified_fact_summary": {}}, "verified_fact_summary"),
            ("official_sources", {**self.source, "is_official_source": False}, "is_official_source"),
            ("official_sources", {**self.source, "source_origin": "official_registry_report_only"}, "sha256"),
            ("synthetic_qualification_sources", {
                "source_id": SOURCE, "source_origin": "synthetic_qualification", "is_official_source": True,
                "synthetic_source_notice": "Synthetic fixture", "summary": "Synthetic assertion",
                "publication_date": None, "last_modified_date": None, "source_observed_date": CUTOFF,
                "pre_cutoff_artifact_sha256": None,
            }, "is_official_source"),
        )
        for group, contact, field in cases:
            with self.subTest(field=field):
                obj = json.loads(packet(sources=[]))
                obj[group] = [contact]
                raw = json.dumps(obj).encode()
                reads = []

                def captures():
                    reads.append(SOURCE)
                    yield SOURCE, BODY

                with self.assertRaisesRegex(ValueError, rf"{group}\[0\]\.{field}.*synthetic"):
                    evaluate_packet(raw, captures(), expected_sha256=digest(raw), registry=self.registry)
                self.assertEqual(reads, [])

    def test_cli_checks_fact_schema_before_reading_capture_files(self):
        raw = packet(changes={"scope_notice": 7}, sources=[self.source])
        with TemporaryDirectory(dir=Path.cwd()) as directory:
            facts = Path(directory) / "facts.json"
            facts.write_bytes(raw)
            missing = Path(directory) / "missing.html"
            errors = StringIO()
            with redirect_stderr(errors), self.assertRaises(SystemExit) as raised:
                dev_adapter.main([str(facts), "--sha256", digest(raw), "--capture", f"{SOURCE}={missing}"])
            self.assertEqual(raised.exception.code, 2)
            self.assertIn("scope_notice", errors.getvalue())

    def test_release_digest_and_facts_only_schema_are_required(self):
        with self.assertRaisesRegex(ValueError, "release digest"):
            self.run_case(expected="0" * 64)
        with self.assertRaisesRegex(ValueError, "development facts keys"):
            self.run_case(changes={"expected_status": "CREDENTIAL_OUTSIDE_ROUTE"})


if __name__ == "__main__":
    unittest.main()
