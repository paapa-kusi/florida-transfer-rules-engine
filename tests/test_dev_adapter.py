"""Synthetic evidence tests. No real capture, benchmark label or holdout fixture is read."""

from dataclasses import replace
from hashlib import sha256
import json
import unittest

from dev_adapter import ClaimSpans, evaluate_packet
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
        self.review = ClaimSpans("AS_NONE", "Reviewed section", ((3, 3 + len(SPAN), digest(SPAN)),))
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
                self.assertEqual((result["status"], result["output"]), (reason, None))

    def test_claim_span_must_match_bytes_and_clause_role(self):
        for review in (replace(self.review, spans=((3, 5, digest(SPAN)),)),
                       replace(self.review, role="GUARANTEE_AND_PROGRAM_SCOPE")):
            result = self.run_case(review=review)
            self.assertEqual(result["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")
            self.assertEqual(result["source_issues"], {SOURCE: "CLAIM_SPAN_NOT_VERIFIED"})

    def test_cutoff_and_forged_artifact_do_not_admit_evidence(self):
        early = {"evidence_cutoff_date": "2026-06-30"}
        result = self.run_case(changes=early)
        self.assertEqual(result["status"], "ABSTAIN")
        self.assertEqual(result["output"]["cited_clause_ids"], [])
        forged = self.run_case(changes={**early, "pre_cutoff_artifact_sha256": digest(BODY)})
        self.assertEqual((forged["status"], forged["output"]),
                         ("UNSUPPORTED_SYNTHETIC_OR_UNVERIFIED_ARTIFACT", None))

    def test_issuer_publication_does_not_override_later_wording_modification(self):
        partner = next(clause for clause in self.registry.clauses if clause.role == "PARTNER_TERM")
        partner = replace(partner, source_sha256=digest(BODY))
        contact = {**self.source, "source_id": OPTIONAL, "url": partner.source_url,
                   "publication_date": "2025-10-20", "last_modified_date": "2025-10-21"}
        spans = replace(self.review, role=partner.role)
        for cutoff, status in (("2025-10-19", "ABSTAIN"), ("2025-10-20", "ABSTAIN"),
                               ("2025-10-21", "PRELAUNCH_NOT_AVAILABLE")):
            with self.subTest(cutoff=cutoff):
                raw = packet(changes={"source_tags": [OPTIONAL], "question": "PARTNER_ROUTE",
                                      "question_as_of": "TARGET_TERM", "target_term": "Summer 2025",
                                      "evidence_cutoff_date": cutoff}, sources=[contact])
                row = evaluate_packet(raw, {OPTIONAL: BODY}, expected_sha256=digest(raw),
                                      registry=tp.Registry([partner]), reviewed_claims={partner.clause_id: spans})["rows"][0]
                self.assertEqual(row["status"], status)
                self.assertEqual(row["output"]["cited_clause_ids"],
                                 [partner.clause_id] if cutoff == "2025-10-21" else [])

    def test_release_digest_and_facts_only_schema_are_required(self):
        with self.assertRaisesRegex(ValueError, "release digest"):
            self.run_case(expected="0" * 64)
        with self.assertRaisesRegex(ValueError, "development facts keys"):
            self.run_case(changes={"expected_status": "CREDENTIAL_OUTSIDE_ROUTE"})


if __name__ == "__main__":
    unittest.main()
