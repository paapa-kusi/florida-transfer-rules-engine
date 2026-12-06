"""Fictional paired evidence tests for a reviewed control whose capture is unavailable."""

from dataclasses import asdict
import json
import unittest

import prediction_bridge as bridge
import score_typed
from test_dev_adapter import BODY, SPAN, packet
from test_prediction_bridge import fixture_engines


UF = dict(scope="RESTRICTED_MAJOR", subject="uf-clas-cs", route="uf-clas-cs",
          sending_institution="Florida College System institution", receiving_institution="University of Florida",
          receiving_unit="College of Liberal Arts and Sciences", program_access="UNKNOWN", modality="RESIDENTIAL",
          term_kind="APPLICATION", question="SELECTED_COURSE_CHECKLIST", question_as_of="TARGET_TERM")
CHECKLIST_ROLES = ("UF_COURSE_LIST", "UF_PHY2_TERM_RULE")
PARTNER_ROUTE = dict(question="PARTNER_ROUTE", question_as_of="TARGET_TERM", target_term="Spring 2025")
LIMITED = dict(question="LIMITED_ACCESS_ADMISSION", program_access="LIMITED_ACCESS", receiving_unit="Limited-Access Major Unit")
GOLD = dict(polarity="ABSTAIN", status="ABSTAIN", abstain_reason="INSUFFICIENT_EVIDENCE",
            controlling_clause_ids=[], allowed_version_ids=[])
UNAVAILABLE = "EXACT_CUTOFF_WORDING_UNAVAILABLE"


class UnresolvedControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.candidate, cls.baseline = fixture_engines()
        cls.registry = json.loads(bridge.git_blob(bridge.CANDIDATE, bridge.REGISTRY))
        cls.checklist = cls.candidate.tp.Checklist.from_json(cls.registry["checklists"][0])

    def pair(self, role, active, facts, mode, **changes):
        selected = {row["role"]: row for row in self.registry["clauses"]}
        extra = dict(selected[role] if role != "RESCISSION" else selected["UF_PHY2_TERM_RULE"],
                     clause_id="SYNTHETIC-EXTRA", source_id="SYNTHETIC-EXTRA",
                     source_observed_date="2026-12-06", publication_date="2026-12-05", last_modified_date=None)
        if role == "RESCISSION":
            extra.update(role="RESCISSION", event_kind="RESCISSION")
        extra.update(changes)
        rows = [selected[key].copy() for key in active] + [extra]
        digest = self.candidate.digest
        contacts, reviews = {}, {}
        for row in rows:
            row["source_sha256"] = digest(BODY)
            clause = self.candidate.tp.Clause.from_json(row)
            section = "Fictional reviewed section"
            span = (3, 3 + len(SPAN), digest(SPAN))
            if row is extra and mode == "malformed":
                span = (3, len(BODY) + 1, digest(SPAN))
            reviews[clause.clause_id] = self.candidate.ClaimSpans(
                self.candidate.clause_fingerprint(clause), section, (span,),
                self.candidate.checklist_fingerprint(self.checklist) if clause.role in CHECKLIST_ROLES else None,
            )
            contacts[clause.source_id] = dict(
                source_id=clause.source_id, url=clause.source_url, sha256=digest(BODY), bytes=len(BODY),
                http_status=200, is_official_source=True, section=section, source_origin="official_verified",
                publication_date=row["publication_date"], last_modified_date=row["last_modified_date"],
                source_observed_date=row["source_observed_date"],
            )
        captures = dict.fromkeys(contacts, BODY)
        options = {}
        tags = list(contacts)
        if mode in ("missing", "isolated", "omitted-plan"):
            captures.pop(extra["source_id"])
        if mode == "isolated":
            tags.remove(extra["source_id"])
        if mode == "malformed-contact":
            contacts[extra["source_id"]]["bytes"] = "invalid"
        if mode == "digest":
            captures[extra["source_id"]] = BODY[:-1] + b"!"
        coursework = {code: "COMPLETED" for _, choices in self.checklist.requirements for code in choices[0]}
        fact_changes = dict(source_tags=tags, coursework=coursework)
        fact_changes.update(facts)
        raw = packet(sources=list(contacts.values()), changes=fact_changes)
        if mode == "omitted-plan":
            # The independently pinned manifest still identifies the missing control.
            roles = [dict(canonical_clause_id=row["clause_id"], scope=row["scope"], subject=row["subject"],
                          role=row["role"]) for row in rows]
            mappings = [dict(native_clause_id=key, canonical_clause_id=key, clause_sha256=review.clause_sha256,
                             review_sha256=digest(bridge.canonical(asdict(review)))) for key, review in reviews.items()]
            manifest = bridge.canonical(dict(schema_version=1, split="dev", packet_sha256=digest(raw),
                                             canonical_roles=roles, shared_mappings=mappings))
            options.update(capture_pins={tag: digest(content) for tag, content in captures.items()},
                           review_manifest=manifest, expected_manifest_sha256=digest(manifest))
        registry = bridge.canonical(dict(self.registry, clauses=rows))
        predictions, receipt = bridge._build(raw, digest(raw), captures, registry, registry,
                                             self.candidate, self.baseline, reviews, **options)
        return receipt["rows"][0]["candidate"], [doc["rows"][0]["output"] for doc in predictions.values()]

    def test_removing_reviewed_applicable_authority_cannot_resolve_a_conflict(self):
        for role, active, facts, isolated in (
            ("UF_COURSE_LIST", CHECKLIST_ROLES, UF, "MET"),
            ("UF_PHY2_TERM_RULE", CHECKLIST_ROLES, UF, "MET"),
            ("MODALITY_REDIRECT", ("MODALITY_REDIRECT",), dict(UF, modality="ONLINE"), "ABSTAIN"),
            ("AS_NONE", ("AS_NONE",), {}, "CREDENTIAL_OUTSIDE_ROUTE"),
            ("GUARANTEE_AND_PROGRAM_SCOPE", ("GUARANTEE_AND_PROGRAM_SCOPE",), LIMITED, "NOT_IN_SCOPE_OF_ROUTE"),
            ("PARTNER_TERM", ("PARTNER_TERM",), PARTNER_ROUTE, "PRELAUNCH_NOT_AVAILABLE"),
            ("RESCISSION", CHECKLIST_ROLES, UF, "MET"),
        ):
            with self.subTest(role=role):
                row, _ = self.pair(role, active, facts, "isolated")
                self.assertEqual(row["status"], isolated)
                row, _ = self.pair(role, active, facts, "complete")
                self.assertEqual(row["output"]["reason"], "SOURCE_CONFLICT")
            for mode, issue in (("missing", "CAPTURE_BYTES_MISSING"), ("omitted-plan", "CAPTURE_BYTES_MISSING"),
                                ("digest", "CAPTURE_BYTES_MISMATCH"), ("malformed", "CLAIM_SPAN_NOT_VERIFIED")):
                with self.subTest(role=role, mode=mode):
                    row, outputs = self.pair(role, active, facts, mode)
                    self.assertEqual(row["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")
                    self.assertEqual(row["source_issues"]["SYNTHETIC-EXTRA"], issue)
                    self.assertIn(f"{UNAVAILABLE}:SYNTHETIC-EXTRA", row["output"]["qualifiers"])
                    self.assertNotIn("SYNTHETIC-EXTRA", row["bound_clause_ids"])
                    self.assertEqual(row["output"]["cited_clause_ids"], [])
                    for output in outputs:
                        self.assertEqual(output, dict(outcome="cast_error", reason=UNAVAILABLE))
                        counts = score_typed._project(GOLD, output, set())["counts"]
                        self.assertEqual(counts["strict_abstention"], [0, 1])
                        self.assertEqual(counts["unsafe_affirmative_unassessed"], [1, 1])
                        self.assertEqual(counts["wrong_version_affirmative_unassessed"], [1, 1])

    def test_only_authority_for_the_requested_case_can_block(self):
        for role, active, facts, changes, expected in (
            ("UF_PHY2_TERM_RULE", CHECKLIST_ROLES, UF, {"from_term": "Fall 2027"}, "MET"),
            ("UF_PHY2_TERM_RULE", CHECKLIST_ROLES, UF, {"term_kind": "ENTRY"}, "MET"),
            ("UF_PHY2_TERM_RULE", CHECKLIST_ROLES, UF, {"subject": "unrelated"}, "MET"),
            ("UF_PHY2_TERM_RULE", CHECKLIST_ROLES, UF, {"publication_date": "2026-12-07"}, "MET"),
            ("MODALITY_REDIRECT", CHECKLIST_ROLES, UF, {}, "MET"),
            ("AS_NONE", ("PARTNER_TERM",), PARTNER_ROUTE, {}, "PRELAUNCH_NOT_AVAILABLE"),
            ("PARTNER_TERM", ("AS_NONE",), {}, {}, "CREDENTIAL_OUTSIDE_ROUTE"),
            ("GUARANTEE_AND_PROGRAM_SCOPE", ("AS_NONE",), {}, {}, "CREDENTIAL_OUTSIDE_ROUTE"),
            ("AS_NONE", ("AS_NONE",), {}, {"source_observed_date": "2026-12-05"}, "CREDENTIAL_OUTSIDE_ROUTE"),
            ("ALUMNI_AA", ("AS_NONE",), {}, {}, "CREDENTIAL_OUTSIDE_ROUTE"),
            ("UF_PHY2_TERM_RULE", CHECKLIST_ROLES, UF,
             {"publication_date": None, "source_observed_date": "2026-12-07"}, "UNSUPPORTED_REQUIRED_EVIDENCE"),
        ):
            with self.subTest(role=role, changes=changes):
                row, _ = self.pair(role, active, facts, "missing", **changes)
                self.assertEqual(row["status"], expected)

    def test_malformed_contact_is_rejected_before_a_valid_control_can_answer(self):
        with self.assertRaisesRegex(ValueError, r"official_sources\[1\]\.bytes"):
            self.pair("UF_PHY2_TERM_RULE", CHECKLIST_ROLES, UF, "malformed-contact")

    def test_unresolved_metadata_alone_cannot_supply_a_scorable_abstention(self):
        for role, facts in (
            ("PARTNER_TERM", dict(PARTNER_ROUTE, target_term=None)),
            ("AS_NONE", {"question_as_of": "TARGET_TERM"}),
        ):
            with self.subTest(role=role):
                row, outputs = self.pair(role, (), facts, "missing")
                self.assertEqual(row["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")
                self.assertIsNone(row["output"])
                for output in outputs:
                    self.assertEqual(output["outcome"], "unsupported")
                    self.assertIsNone(output["polarity"])
