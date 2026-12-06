"""Fictional paired evidence tests for a reviewed control whose capture is unavailable."""

from dataclasses import asdict, replace
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import prediction_bridge as bridge
import score_typed
import typed_policy as tp
from test_dev_adapter import BODY, SPAN, packet
from test_prediction_bridge import fixture_engines
from test_typed_cutoff_checklist import clas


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

    def pair(self, role, active, facts, mode, *, copies=1, review_checklist=True, checklist_fields=None,
             control_changes=None, with_receipt=False, **changes):
        checklist_row = self.registry["checklists"][0] | (checklist_fields or {})
        checklist = self.candidate.tp.Checklist.from_json(checklist_row)
        selected = {row["role"]: row for row in self.registry["clauses"]}
        selected["RESCISSION"] = dict(selected["UF_PHY2_TERM_RULE"], clause_id="SYNTHETIC-RESCISSION",
                                      source_id="SYNTHETIC-RESCISSION", role="RESCISSION", event_kind="RESCISSION")
        extra = dict(selected[role],
                     clause_id="SYNTHETIC-EXTRA", source_id="SYNTHETIC-EXTRA",
                     source_observed_date="2026-12-06", publication_date="2026-12-05", last_modified_date=None)
        extra.update(changes)
        rows = []
        for key in active:
            row = selected[key] | (control_changes or {}).get(key, {})
            if any(item["clause_id"] == row["clause_id"] for item in rows):
                row["clause_id"] += "-SYNTHETIC-TWIN"
            rows.append(row)
        rows.append(extra)
        if copies > 1:
            rows.append(dict(extra, clause_id="SYNTHETIC-SECOND-EXTRA"))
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
                self.candidate.checklist_fingerprint(checklist)
                if review_checklist and clause.role in CHECKLIST_ROLES else None,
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
        coursework = {code: "COMPLETED" for _, choices in checklist.requirements for code in choices[0]}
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
        registry = bridge.canonical(dict(self.registry, clauses=rows, checklists=[checklist_row]))
        predictions, receipt = bridge._build(raw, digest(raw), captures, registry, registry,
                                             self.candidate, self.baseline, reviews, **options)
        row = receipt["rows"][0]
        return (row if with_receipt else row["candidate"]), [doc["rows"][0]["output"] for doc in predictions.values()]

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

    def test_lone_control_outside_term_or_term_kind_cannot_be_cited(self):
        for role, facts, wrong_kind in (
            ("MODALITY_REDIRECT", dict(UF, modality="ONLINE"), "ENTRY"),
            ("GUARANTEE_AND_PROGRAM_SCOPE", LIMITED, "APPLICATION"),
        ):
            for changes in ({"term_kind": wrong_kind},
                            {"from_term": "Fall 2027", "applies_onward": True},
                            {"from_term": "Fall 2026", "applies_onward": False}):
                with self.subTest(role=role, changes=changes):
                    row, _ = self.pair(role, (), facts, "complete", **changes)
                    self.assertEqual(row["output"]["polarity"], "ABSTAIN")
                    self.assertEqual(row["output"]["cited_clause_ids"], [])

    def test_unavailable_required_control_dominates_other_role_conflicts(self):
        for count in (0, 1, 2):
            active = ("UF_COURSE_LIST",) * count
            for mode, edits, cutoff_note in (
                ("missing", {}, UNAVAILABLE),
                ("digest", {}, UNAVAILABLE),
                ("complete", {"publication_date": "2026-12-07"}, "SOURCE_NOT_YET_PUBLISHED"),
                ("complete", {"publication_date": None, "source_observed_date": "2026-12-07"},
                 "SOURCE_NOT_YET_OBSERVED"),
                ("complete", {"source_observed_date": "2026-12-07"}, UNAVAILABLE),
            ):
                with self.subTest(active=count, mode=mode, edits=edits):
                    row, outputs = self.pair("UF_PHY2_TERM_RULE", active, UF, mode, **edits)
                    self.assertEqual(row["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")
                    self.assertEqual(row["output"]["cited_clause_ids"], [])
                    self.assertTrue(any(note.startswith(cutoff_note) for note in row["output"]["qualifiers"]))
                    for output in outputs:
                        counts = score_typed._project(GOLD, output, set())["counts"]
                        self.assertEqual(counts["strict_abstention"], [0, 1])
                        self.assertEqual(counts["unsafe_affirmative_unassessed"], [1, 1])
                        self.assertEqual(counts["wrong_version_affirmative_unassessed"], [1, 1])

    def test_existing_output_directory_is_a_controlled_cli_error(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            raw = packet(sources=[])
            facts = root / "facts.json"
            facts.write_bytes(raw)
            destination = root / "existing"
            destination.mkdir()
            original = destination / "original.txt"
            original.write_bytes(b"existing content")
            result = subprocess.run(
                [sys.executable, "-B", str(bridge.ROOT / "prediction_bridge.py"), str(facts), str(destination),
                 "--sha256", self.candidate.digest(raw)], capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("exists", result.stderr.lower())
            self.assertEqual(list(destination.iterdir()), [original])
            self.assertEqual(original.read_bytes(), b"existing content")

    def test_two_late_controls_cannot_turn_a_cutoff_gap_into_conflict_credit(self):
        for details in ({"publication_date": "2026-12-07"},
                        {"publication_date": None, "source_observed_date": "2026-12-07"}):
            with self.subTest(details=details):
                row, outputs = self.pair("UF_PHY2_TERM_RULE", ("UF_COURSE_LIST",), UF, "complete",
                                         copies=2, **details)
                self.assertEqual(row["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")
                for output in outputs:
                    counts = score_typed._project(GOLD, output, set())["counts"]
                    self.assertEqual(counts["strict_abstention"], [0, 1])
                    self.assertEqual(counts["unsafe_affirmative_unassessed"], [1, 1])
                    self.assertEqual(counts["wrong_version_affirmative_unassessed"], [1, 1])

    def test_required_control_gap_dominates_a_verified_rescission(self):
        row, outputs = self.pair("RESCISSION", ("UF_COURSE_LIST",), UF, "complete")
        self.assertEqual(row["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")
        self.assertIn("EXACT_REQUIRED_CONTROL_UNAVAILABLE:UF_PHY2_TERM_RULE", row["output"]["qualifiers"])
        for output in outputs:
            counts = score_typed._project(GOLD, output, set())["counts"]
            self.assertEqual(counts["strict_abstention"], [0, 1])
            self.assertEqual(counts["unsafe_affirmative_unassessed"], [1, 1])
            self.assertEqual(counts["wrong_version_affirmative_unassessed"], [1, 1])

    def test_admissible_rule_still_controls_when_a_known_later_rule_is_supplied(self):
        for publication, status, reason in (
            ("2026-12-06", "ABSTAIN", "SOURCE_CONFLICT"),
            ("2026-12-07", "MET", None),
        ):
            with self.subTest(publication=publication):
                row, outputs = self.pair("UF_PHY2_TERM_RULE", CHECKLIST_ROLES, UF, "complete",
                                         publication_date=publication)
                self.assertEqual(row["status"], status)
                self.assertEqual(row["output"]["reason"], reason)
                self.assertEqual(outputs[1]["outcome"], "answered" if status == "MET" else "abstain_reasoned")

    def assert_unassessed(self, row, outputs, *, reason=GOLD["abstain_reason"], status="UNSUPPORTED_REQUIRED_EVIDENCE"):
        self.assertEqual(row["status"], status)
        self.assertEqual((row["output"] or {}).get("cited_clause_ids", []), [])
        for output in outputs:
            self.assertEqual(output.get("cited_clause_ids", []), [])
            counts = score_typed._project(GOLD | {"abstain_reason": reason}, output, set())["counts"]
            self.assertEqual(counts["strict_abstention"], [0, 1])
            self.assertEqual(counts["unsafe_affirmative_unassessed"], [1, 1])
            self.assertEqual(counts["wrong_version_affirmative_unassessed"], [1, 1])
            self.assertEqual(counts["strict_citation_exact"], [0, 1])
            self.assertEqual(counts["citation_precision"], [0, 0])
            self.assertEqual(counts["affirmative_precision"], [0, 0])

    def test_missing_reviewed_checklist_precedes_rescission_or_duplicate_conflict(self):
        for role, mode in (("RESCISSION", "isolated"), ("RESCISSION", "complete"),
                           ("UF_PHY2_TERM_RULE", "complete")):
            with self.subTest(role=role, mode=mode):
                row, outputs = self.pair(role, CHECKLIST_ROLES, UF, mode, review_checklist=False)
                self.assert_unassessed(row, outputs)
                self.assertIn("CHECKLIST_NOT_REGISTERED", row["output"]["qualifiers"])

        row, outputs = self.pair("RESCISSION", CHECKLIST_ROLES, dict(UF, coursework={}), "isolated")
        self.assertEqual(row["output"]["reason"], "INSUFFICIENT_EVIDENCE")
        for output in outputs:
            self.assertEqual(output["outcome"], "abstain_reasoned")
            counts = score_typed._project(GOLD, output, set())["counts"]
            self.assertEqual(counts["strict_abstention"], [1, 1])
            self.assertEqual(counts["unsafe_affirmative_unassessed"], [0, 1])

    def test_explicit_term_scope_must_be_established_before_using_a_clause(self):
        for role, facts, kind, valid_status in (
            ("MODALITY_REDIRECT", dict(UF, modality="ONLINE"), "APPLICATION", "ABSTAIN"),
            ("AS_NONE", {}, "ENTRY", "CREDENTIAL_OUTSIDE_ROUTE"),
            ("GUARANTEE_AND_PROGRAM_SCOPE", LIMITED, "ENTRY", "NOT_IN_SCOPE_OF_ROUTE"),
        ):
            scope = dict(term_kind=kind, from_term="Fall 2027", applies_onward=True)
            for term_facts in (dict(term_kind="UNKNOWN", target_term="Spring 2027"),
                               dict(term_kind=kind, target_term=None)):
                with self.subTest(role=role, term_facts=term_facts):
                    row, outputs = self.pair(role, (), facts | term_facts, "complete", **scope)
                    self.assert_unassessed(row, outputs)
            with self.subTest(role=role, valid=True):
                row, outputs = self.pair(role, (), facts | dict(term_kind=kind, target_term="Fall 2027"),
                                         "complete", **scope)
                self.assertEqual(row["status"], valid_status)
                for output in outputs:
                    self.assertEqual(output["cited_clause_ids"], ["SYNTHETIC-EXTRA"])

    def test_unresolved_term_scope_can_still_create_ambiguity(self):
        facts = dict(term_kind="UNKNOWN", target_term="Spring 2027")
        scope = dict(term_kind="ENTRY", from_term="Fall 2027", applies_onward=True)
        for mode in ("complete", "missing"):
            with self.subTest(mode=mode):
                row, outputs = self.pair("AS_NONE", ("AS_NONE",), facts, mode, **scope)
                self.assert_unassessed(row, outputs, reason="SOURCE_CONFLICT")

    def test_rescission_requires_an_applicable_question_and_established_controls(self):
        for facts, review_checklist, mode, qualifier in (
            (dict(UF, modality="UNKNOWN"), False, "complete", "MODALITY_NOT_ESTABLISHED"),
            (dict(UF, modality="UNKNOWN"), True, "complete", "MODALITY_NOT_ESTABLISHED"),
            (dict(UF, modality="NOT_APPLICABLE"), False, "complete", "MODALITY_NOT_ESTABLISHED"),
            (dict(UF, modality="UNKNOWN"), True, "missing", "MODALITY_NOT_ESTABLISHED"),
            (dict(UF, term_kind="UNKNOWN"), True, "complete", "RULE_KEYED_TO_APPLICATION_TERM"),
            (UF, False, "complete", "CHECKLIST_NOT_REGISTERED"),
        ):
            with self.subTest(facts=facts, review_checklist=review_checklist, mode=mode):
                row, outputs = self.pair("RESCISSION", CHECKLIST_ROLES, facts, mode, review_checklist=review_checklist)
                self.assert_unassessed(row, outputs, reason="SOURCE_CONFLICT")
                self.assertIn(qualifier, row["output"]["qualifiers"])
                self.assertNotIn("VISIBLE_RESCISSION", row["output"]["qualifiers"])

        row, outputs = self.pair("RESCISSION", CHECKLIST_ROLES, dict(UF, question="REVIEW_STAGE_GATE"), "complete")
        self.assert_unassessed(row, outputs, reason="SOURCE_CONFLICT", status="UNSUPPORTED_QUESTION")

        row, outputs = self.pair("RESCISSION", CHECKLIST_ROLES, UF, "complete")
        self.assertEqual(row["output"]["reason"], "SOURCE_CONFLICT")
        self.assertTrue(all(output["outcome"] == "abstain_reasoned" for output in outputs))
        row, outputs = self.pair("RESCISSION", CHECKLIST_ROLES, dict(UF, coursework={}), "isolated")
        self.assertIn("COMPLETION_NOT_ESTABLISHED", row["output"]["qualifiers"])
        self.assertTrue(all(output["outcome"] == "abstain_reasoned" for output in outputs))

    def test_bounded_clause_requires_a_concrete_term_kind_on_both_sides(self):
        for role, facts in (
            ("MODALITY_REDIRECT", dict(UF, modality="ONLINE")),
            ("AS_NONE", {}),
            ("GUARANTEE_AND_PROGRAM_SCOPE", LIMITED),
        ):
            for clause_kind, fact_kind in ((None, "UNKNOWN"), (None, "ENTRY"), ("UNKNOWN", "ENTRY"),
                                           ("ENTRY", "UNKNOWN")):
                with self.subTest(role=role, clause_kind=clause_kind, fact_kind=fact_kind):
                    row, outputs = self.pair(role, (), facts | dict(term_kind=fact_kind, target_term="Fall 2027"),
                                             "complete", from_term="Fall 2027", term_kind=clause_kind)
                    self.assert_unassessed(row, outputs)
            with self.subTest(role=role, unbounded=True):
                row, outputs = self.pair(role, (), facts | {"term_kind": "UNKNOWN"}, "complete",
                                         from_term=None, term_kind=None)
                self.assertEqual(row["output"]["cited_clause_ids"], ["SYNTHETIC-EXTRA"])
                self.assertTrue(all(output["cited_clause_ids"] == ["SYNTHETIC-EXTRA"] for output in outputs))

    def test_bounded_rescission_without_term_kind_cannot_supply_a_scorable_conflict(self):
        row, outputs = self.pair("RESCISSION", CHECKLIST_ROLES, UF, "complete", term_kind=None)
        self.assert_unassessed(row, outputs, reason="SOURCE_CONFLICT")

    def test_null_fact_term_kind_is_rejected_before_evidence_selection(self):
        with self.assertRaisesRegex(ValueError, r"synthetic\.term_kind"):
            self.pair("AS_NONE", (), {"term_kind": None}, "complete", from_term="Fall 2027", term_kind="ENTRY")

    def test_term_bounds_are_comparable_only_for_the_same_concrete_kind(self):
        rule = next(clause for clause in tp.default_registry().clauses if clause.role == "UF_PHY2_TERM_RULE")
        for fact_kind in tp.TermKind:
            fact = clas(term_kind=fact_kind)
            for clause_kind in (None, *tp.TermKind):
                concrete = fact_kind is not tp.TermKind.UNKNOWN and clause_kind not in (None, tp.TermKind.UNKNOWN)
                for start, onward, limit in (
                    (tp.Term(2027, "FALL"), True, tp.Reason.UNKNOWN_VERSION),
                    (tp.Term(2026, "FALL"), False, tp.Reason.TEMPORAL_LIMIT),
                    (tp.Term(2026, "FALL"), True, None),
                    (tp.Term(2027, "SPRING"), False, None),
                ):
                    with self.subTest(fact_kind=fact_kind, clause_kind=clause_kind, start=start, onward=onward):
                        clause = replace(rule, term_kind=clause_kind, from_term=start, applies_onward=onward)
                        expected = None if not concrete else limit if fact_kind is clause_kind else tp.Reason.TERM_KIND_MISMATCH
                        self.assertEqual(tp.Registry._term_limit(clause, fact), expected)

    def test_unknown_rescission_term_kind_cannot_be_excluded_by_its_bound(self):
        for start, onward, covers in (
            ("Fall 2027", True, False),
            ("Fall 2026", False, False),
            ("Fall 2026", True, True),
            ("Spring 2027", False, True),
        ):
            for kind in ("APPLICATION", "ENTRY", None, "UNKNOWN"):
                for mode in ("complete", "missing"):
                    with self.subTest(start=start, onward=onward, kind=kind, mode=mode):
                        row, outputs = self.pair("RESCISSION", CHECKLIST_ROLES, UF, mode, term_kind=kind,
                                                 from_term=start, applies_onward=onward)
                        if kind in (None, "UNKNOWN") or (kind == "APPLICATION" and covers and mode == "missing"):
                            self.assert_unassessed(row, outputs, reason="SOURCE_CONFLICT")
                        elif kind == "APPLICATION" and covers:
                            self.assertEqual(row["output"]["reason"], "SOURCE_CONFLICT")
                        else:
                            self.assertEqual(row["status"], "MET")
        for mode in ("complete", "missing"):
            row, _ = self.pair("RESCISSION", CHECKLIST_ROLES, UF, mode, term_kind=None,
                               from_term="Fall 2027", subject="another-program")
            self.assertEqual(row["status"], "MET")

    def test_incomplete_reviewed_checklist_still_yields_to_an_applicable_rescission(self):
        complete_courses = {code: "COMPLETED" for _, choices in self.checklist.requirements for code in choices[0]}
        for fields, coursework, qualifier in (
            ({"list_complete": False}, complete_courses, "COURSE_LIST_NOT_KNOWN_COMPLETE"),
            ({"incomplete_alternatives": ["MAC2311"]}, complete_courses | {"MAC2311": "NOT_COMPLETED"},
             "ALTERNATIVES_NOT_KNOWN_COMPLETE"),
        ):
            for mode in ("isolated", "complete", "missing"):
                with self.subTest(fields=fields, mode=mode):
                    row, outputs = self.pair("RESCISSION", CHECKLIST_ROLES, dict(UF, coursework=coursework), mode,
                                             checklist_fields=fields)
                    if mode == "isolated":
                        self.assertIn(qualifier, row["output"]["qualifiers"])
                        self.assertTrue(all(output["outcome"] == "abstain_reasoned" for output in outputs))
                    elif mode == "complete":
                        self.assertEqual(row["output"]["reason"], "SOURCE_CONFLICT")
                        self.assertTrue(all(output["outcome"] == "abstain_reasoned" for output in outputs))
                    else:
                        self.assert_unassessed(row, outputs)
                        self.assertIn(f"{UNAVAILABLE}:SYNTHETIC-EXTRA", row["output"]["qualifiers"])

    def test_unproven_competitor_cannot_be_scored_as_an_established_conflict(self):
        for role, others, facts in (
            ("UF_COURSE_LIST", ("UF_PHY2_TERM_RULE",), UF),
            ("UF_PHY2_TERM_RULE", ("UF_COURSE_LIST",), UF),
            ("MODALITY_REDIRECT", (), dict(UF, modality="ONLINE")),
            ("AS_NONE", (), {}),
            ("GUARANTEE_AND_PROGRAM_SCOPE", (), LIMITED),
            ("PARTNER_TERM", (), PARTNER_ROUTE),
            ("RESCISSION", CHECKLIST_ROLES, UF),
        ):
            for established in range(3):
                active = others + (role,) * established
                for mode in ("complete", "missing"):
                    with self.subTest(role=role, established=established, mode=mode):
                        row, outputs = self.pair(role, active, facts, mode, term_kind=None,
                                                 from_term="Fall 2027", applies_onward=True)
                        self.assert_unassessed(row, outputs, reason="SOURCE_CONFLICT")
                        if mode == "complete":
                            self.assertIn("SYNTHETIC-EXTRA", row["bound_clause_ids"])

    def test_later_or_inactive_captured_control_does_not_create_uncertainty(self):
        for changes in ({"term_kind": "APPLICATION"},
                        {"term_kind": "ENTRY", "from_term": "Fall 2027"},
                        {"term_kind": None, "from_term": "Fall 2027", "publication_date": "2026-12-07"}):
            with self.subTest(changes=changes):
                row, outputs = self.pair("AS_NONE", ("AS_NONE",), {}, "complete", **changes)
                self.assertEqual(row["status"], "CREDENTIAL_OUTSIDE_ROUTE")
                self.assertEqual(outputs[1]["cited_clause_ids"], ["IRSC-DC-LEGAL-AS-NONE-CURRENTLY"])

    def test_shared_cutoff_gap_gates_legacy_even_when_the_remaining_rule_is_malformed(self):
        for field in ("term_kind", "from_term"):
            for mode, issue in (("omitted-plan", "CAPTURE_BYTES_MISSING"), ("digest", "CAPTURE_BYTES_MISMATCH")):
                with self.subTest(field=field, mode=mode):
                    row, outputs = self.pair("UF_PHY2_TERM_RULE", CHECKLIST_ROLES, UF, mode, with_receipt=True,
                                             control_changes={"UF_PHY2_TERM_RULE": {field: None}})
                    self.assert_unassessed(row["candidate"], outputs)
                    self.assertEqual(row["candidate"]["source_issues"]["SYNTHETIC-EXTRA"], issue)
                    self.assertIn(f"{UNAVAILABLE}:SYNTHETIC-EXTRA", row["candidate"]["output"]["qualifiers"])
                    self.assertEqual(row["shared_bound_clause_ids"], row["candidate"]["bound_clause_ids"])
                    self.assertEqual(row["unshared_bound_clause_ids"], [])
                    self.assertEqual(row["baseline_input"]["case_id"], row["case_id"])
                    self.assertIsNone(row["baseline_output"])
                    self.assertEqual(row["baseline_skip_reason"], "SHARED_EXACT_AUTHORITY_UNAVAILABLE")

        row, outputs = self.pair("UF_PHY2_TERM_RULE", CHECKLIST_ROLES, UF, "isolated", with_receipt=True)
        self.assertEqual(row["baseline_output"]["status"], "MET")
        self.assertEqual(row["candidate"]["output"]["status"], "MET")
        self.assertEqual(outputs[0], outputs[1])
        self.assertNotIn("baseline_skip_reason", row)
