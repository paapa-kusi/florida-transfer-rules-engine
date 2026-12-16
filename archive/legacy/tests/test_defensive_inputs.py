"""Synthetic regressions for exact cutoff authority and malformed local input."""

from dataclasses import replace
from datetime import date
import json
from pathlib import Path
import subprocess
import sys
import unittest

import score_typed
import typed_policy as tp
from test_typed_cutoff_checklist import clas, irsc, swap


class DefensiveInputs(unittest.TestCase):
    def test_native_exact_mode_can_use_a_verified_pre_cutoff_artifact(self):
        cutoff = date(2026, 12, 5)
        artifact = tp.Artifact(b"synthetic cutoff wording", cutoff)
        registry = tp.default_registry()
        clauses = [replace(clause, publication_date=cutoff, pre_cutoff_artifact_sha256=artifact.sha256)
                   for clause in registry.clauses if clause.role in ("UF_COURSE_LIST", "UF_PHY2_TERM_RULE")]
        fact = clas(evidence_cutoff_date=cutoff)
        for artifacts, expected in (((), "ABSTAIN"), ((artifact,), "POSITIVE")):
            scoped = tp.Registry(clauses, registry.checklists, artifacts)
            self.assertEqual(tp.evaluate_exact(fact, scoped).polarity, expected)

    def test_exact_cutoff_blocks_all_decisions_from_later_observed_wording(self):
        cutoff = date(2026, 12, 5)
        registry = swap(tp.default_registry(), "UF_COURSE_LIST", publication_date=cutoff)
        registry = swap(registry, "UF_PHY2_TERM_RULE", publication_date=cutoff)
        for statuses in (clas().course_statuses, {"MAC2311": tp.CourseStatus.MISSING}):
            fact = clas(evidence_cutoff_date=cutoff, course_statuses=statuses)
            legacy = tp.evaluate(fact, registry)
            self.assertNotEqual(legacy.polarity, "ABSTAIN")
            self.assertTrue(any(q.startswith("CONTROLLING_SNAPSHOT_AFTER_CUTOFF:") for q in legacy.qualifiers))
            exact = tp.evaluate_exact(fact, registry)
            self.assertEqual((exact.polarity, exact.cited_clause_ids), ("ABSTAIN", ()))
            self.assertTrue(any(q.startswith("EXACT_CUTOFF_WORDING_UNAVAILABLE:") for q in exact.qualifiers))
            on_observation = replace(fact, evidence_cutoff_date=None)
            self.assertEqual(tp.evaluate_exact(on_observation, registry),
                             tp.evaluate(on_observation, registry))

    def test_inconsistent_award_calendar_years_are_rejected(self):
        for month, year in (("2025-05", 2027), ("2027-05", 2025)):
            with self.subTest(month=month, year=year), self.assertRaisesRegex(ValueError, "award_month.*award_term"):
                tp.Award(tp.AwardKind.AA, tp.AwardStatus.AWARDED, month, tp.Term(year, "SPRING"))
        valid = tp.Award(tp.AwardKind.AA, tp.AwardStatus.AWARDED, "2027-05", tp.Term(2027, "SPRING"))
        self.assertEqual(tp._award_state(irsc(award=valid)), "FUTURE")

    def test_earlier_month_does_not_establish_a_stated_same_year_term(self):
        award = tp.Award(tp.AwardKind.AA, tp.AwardStatus.AWARDED, "2026-01", tp.Term(2026, "FALL"))
        fact = irsc(observation_date=date(2026, 2, 1), award=award)
        self.assertEqual(tp._award_state(fact), "UNKNOWN")
        self.assertEqual(tp._award_state(replace(fact, observation_date=date(2027, 1, 1),
                                                 evaluation_date=date(2027, 1, 1))),
                         "AWARDED_BY_OBSERVATION")

    def test_course_list_controls_only_its_applicable_term(self):
        for edits in (
            dict(term_kind=tp.TermKind.APPLICATION, from_term=tp.Term(2028, "SPRING"), applies_onward=True),
            dict(term_kind=tp.TermKind.ENTRY, from_term=tp.Term(2027, "SPRING"), applies_onward=True),
            dict(term_kind=tp.TermKind.APPLICATION, from_term=tp.Term(2026, "FALL"), applies_onward=False),
        ):
            registry = swap(tp.default_registry(), "UF_COURSE_LIST", **edits)
            answer = tp.evaluate(clas(), registry)
            with self.subTest(edits=edits):
                self.assertEqual((answer.polarity, answer.cited_clause_ids), ("ABSTAIN", ()))

    def test_blank_source_id_rejected_for_a_control_but_allowed_for_context(self):
        registry = tp.default_registry()
        control = next(c for c in registry.clauses if c.role == "GUARANTEE_AND_PROGRAM_SCOPE")
        with self.assertRaisesRegex(ValueError, "source_id"):
            tp.Registry([replace(control, source_id=" ")])
        context = next(c for c in registry.clauses if c.role == "PROPOSAL")
        tp.Registry([replace(context, source_id="")])

    def test_noncanonical_years_and_conflicting_duplicate_course_rows(self):
        for term in ("Spring 02027", "Spring ２０２７"):
            with self.subTest(term=term), self.assertRaises(ValueError):
                tp.parse_term(term)
        with self.assertRaises(ValueError):
            tp.parse_month("２０２７-05")
        with self.assertRaisesRegex(ValueError, "each course code once"):
            clas(course_statuses=[("MAC2311", tp.CourseStatus.COMPLETE), ("MAC2311", tp.CourseStatus.MISSING)])

    def test_canonical_term_season_uses_ascii_letters(self):
        for season in ("Spring", "Summer", "Fall"):
            with self.subTest(season=season):
                self.assertEqual(tp.parse_term(f"{season} 2027"), tp.Term(2027, season.upper()))
        for season in ("Sprıng", "Sprİng", "ſpring"):
            with self.subTest(season=season), self.assertRaises(ValueError):
                tp.parse_term(f"{season} 2027")

    def test_scoring_rejects_invalid_nested_json(self):
        values = ('{"x": [1e999]}', '{"x": [NaN]}', "[" * 80 + "]" * 80, "[" * 5000 + "]" * 5000)
        for value in values:
            with self.subTest(value=value[:24]), self.assertRaises(ValueError):
                score_typed.loads_json(value.encode())

    def test_year_zero_cannot_establish_a_route_award(self):
        for make_award in (
            lambda: tp.Award(tp.AwardKind.AA, tp.AwardStatus.AWARDED, "0000-05"),
            lambda: tp.Award.from_json(json.loads(
                '{"kind":"AA","status":"AWARDED","award_month":"0000-05","award_term":null}')),
        ):
            with self.subTest(make_award=make_award), self.assertRaisesRegex(ValueError, "YYYY-MM"):
                make_award()

    def test_rescission_uncertainty_is_limited_to_the_applicable_scope_and_term(self):
        cutoff = date(2026, 12, 6)
        base = tp.default_registry()
        course = next(clause for clause in base.clauses if clause.role == "UF_COURSE_LIST")
        artifact = tp.Artifact(b"synthetic rescission captured at cutoff", cutoff)
        rescission = replace(course, clause_id="SYNTHETIC-RESCISSION", role="RESCISSION",
                             event_kind=tp.EventKind.RESCISSION, term_kind=tp.TermKind.APPLICATION,
                             from_term=tp.Term(2027, "SPRING"), publication_date=date(2026, 12, 4),
                             last_modified_date=date(2026, 12, 7), source_observed_date=date(2026, 12, 8),
                             pre_cutoff_artifact_sha256=artifact.sha256)
        for changes, artifacts, status, reason, missing in (
            ({}, (), "ABSTAIN", "INSUFFICIENT_EVIDENCE", True),
            ({}, (artifact,), "ABSTAIN", "SOURCE_CONFLICT", False),
            ({"publication_date": date(2026, 12, 7)}, (), "MET", None, False),
            ({"scope": tp.Scope.INSTITUTION_PARTNER}, (), "MET", None, False),
            ({"subject": "fictional-other-program"}, (), "MET", None, False),
            ({"from_term": tp.Term(2027, "FALL")}, (), "MET", None, False),
            ({"from_term": tp.Term(2026, "FALL")}, (), "MET", None, False),
            ({"term_kind": tp.TermKind.ENTRY, "last_modified_date": None}, (), "MET", None, False),
        ):
            with self.subTest(changes=changes, artifacts=artifacts):
                registry = tp.Registry((*base.clauses, replace(rescission, **changes)), base.checklists, artifacts)
                fact = clas(evidence_cutoff_date=cutoff)
                answer = tp.evaluate_exact(fact, registry)
                self.assertEqual((answer.status.name, answer.reason.name if answer.reason else None), (status, reason))
                self.assertEqual(f"EXACT_CUTOFF_WORDING_UNAVAILABLE:{rescission.clause_id}" in answer.qualifiers,
                                 missing)
                if missing:
                    self.assertIn("SOURCE_MODIFIED_AFTER_CUTOFF", answer.qualifiers)
                    self.assertEqual((answer.cited_clause_ids, answer.context_clause_ids), ((), ()))
                    self.assertEqual(tp.evaluate(fact, registry), answer)

    def test_definitely_inapplicable_controls_do_not_create_duplicate_conflicts(self):
        base = tp.default_registry()
        for role in ("UF_COURSE_LIST", "UF_PHY2_TERM_RULE"):
            clause = next(row for row in base.clauses if row.role == role)
            for change, expected in (
                ({"term_kind": tp.TermKind.APPLICATION, "from_term": tp.Term(2028, "SPRING")}, "MET"),
                ({"term_kind": tp.TermKind.ENTRY}, "MET"),
                ({"term_kind": tp.TermKind.APPLICATION, "from_term": tp.Term(2026, "FALL"), "applies_onward": False}, "MET"),
                ({"term_kind": tp.TermKind.APPLICATION, "from_term": tp.Term(2027, "SPRING")}, "ABSTAIN"),
                ({"from_term": None}, "ABSTAIN"),
            ):
                with self.subTest(role=role, change=change):
                    extra = replace(clause, clause_id="SYNTHETIC-TERM-TWIN", **change)
                    registry = tp.Registry((*base.clauses, extra), base.checklists)
                    for evaluate in (tp.evaluate, tp.evaluate_exact):
                        result = evaluate(clas(), registry)
                        self.assertEqual(result.status.name, expected)
                        if expected == "ABSTAIN":
                            unproven = role == "UF_PHY2_TERM_RULE" and change.get("from_term") is None
                            reason = tp.Reason.INSUFFICIENT_EVIDENCE if unproven else tp.Reason.SOURCE_CONFLICT
                            self.assertEqual(result.reason, reason)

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

    def test_legacy_startup_skips_typed_evaluator(self):
        subprocess.run(
            [sys.executable, "-B", "-c", "import app, sys; assert 'typed_policy' not in sys.modules"],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, check=True,
        )
