"""Evidence cutoff and UF CLAS required-course checklist for the typed evaluator.

Every fact here is a synthetic DEVELOPMENT fixture. Nothing reads a frozen packet, a hidden fact or a label.
Literal comparators are used on purpose: the expected status, reason and clause IDs are written out.
"""
import dataclasses
import json
import unittest
from datetime import date, datetime
from pathlib import Path

import typed_policy as tp

ROOT = Path(__file__).resolve().parents[1]
EVAL = date(2026, 12, 6)
BOTH_UF = ("UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE", "UF-CLAS-CS-PREREQ-AND-LAB")
LIST_ONLY, TERM_RULE = "UF-CLAS-CS-PREREQ-AND-LAB", "UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE"
PINNED_AFTER = "8cda7b8828daf7e600d5c3ab89e305b9c1facc18"
C = tp.CourseStatus
ALL_CODES = ("MAC2311", "MAC2312", "MAC2313", "PHY2053", "PHY2053L", "PHY2048", "PHY2048L",
             "PHY2054", "PHY2054L", "PHY2049", "PHY2049L")


def courses(done=(), **others):
    """COMPLETE for the codes in done; others maps a code to a status name."""
    result = {code: C.COMPLETE for code in done}
    result.update({code: C[name] for code, name in others.items()})
    return result


TRACK_A = ("MAC2311", "MAC2312", "MAC2313", "PHY2053", "PHY2053L", "PHY2054", "PHY2054L")


def clas(**changes):
    base = dict(
        case_id="synthetic-clas", scope=tp.Scope.RESTRICTED_MAJOR, subject="uf-clas-cs",
        modality=tp.Modality.RESIDENTIAL, question=tp.Question.REQUIRED_COURSE_CHECKLIST,
        term_kind=tp.TermKind.APPLICATION, target_term=tp.Term(2027, "SPRING"),
        question_as_of=tp.AsOf.TARGET_TERM, evaluation_date=EVAL, observation_date=EVAL,
        course_statuses=courses(TRACK_A))
    base.update(changes)
    return tp.FactRecord(**base)


def irsc(**changes):
    base = dict(
        case_id="synthetic-irsc", scope=tp.Scope.INSTITUTION_PARTNER, subject="irsc->ucf",
        modality=tp.Modality.NOT_APPLICABLE, question=tp.Question.PARTNER_ROUTE,
        term_kind=tp.TermKind.ENTRY, target_term=tp.Term(2025, "SUMMER"),
        question_as_of=tp.AsOf.TARGET_TERM, evaluation_date=EVAL, observation_date=EVAL,
        award=tp.Award(tp.AwardKind.AA, tp.AwardStatus.AWARDED, award_month="2025-05"))
    base.update(changes)
    return tp.FactRecord(**base)


def swap(registry, role, **changes):
    return tp.Registry([dataclasses.replace(c, **changes) if c.role == role else c for c in registry.clauses],
                       checklists=registry.checklists)


class EvidenceCutoffFieldTests(unittest.TestCase):
    def test_later_observation_is_representable(self):
        fact = irsc(observation_date=EVAL, evaluation_date=date(2025, 10, 21))
        self.assertEqual((fact.observation_date, fact.evaluation_date), (EVAL, date(2025, 10, 21)))

    def test_effective_cutoff_is_the_minimum_of_the_two_dates(self):
        day = date(2026, 1, 10)
        self.assertEqual(irsc(evaluation_date=day).effective_cutoff, day)
        self.assertEqual(irsc(evaluation_date=day, evidence_cutoff_date=date(2026, 1, 9)).effective_cutoff, date(2026, 1, 9))
        self.assertEqual(irsc(evaluation_date=day, evidence_cutoff_date=day).effective_cutoff, day)
        self.assertEqual(irsc(evaluation_date=day, evidence_cutoff_date=date(2026, 1, 11)).effective_cutoff, day)

    def test_evidence_cutoff_must_be_a_plain_date(self):
        for bad in ("2026-01-10", datetime(2026, 1, 10, 12), 20260110):
            with self.assertRaises(ValueError):
                irsc(evidence_cutoff_date=bad)

    def test_json_field_is_optional_and_strict(self):
        row = {"case_id": "x", "scope": "RESTRICTED_MAJOR", "subject": "uf-clas-cs", "modality": "RESIDENTIAL",
               "question": "REQUIRED_COURSE_CHECKLIST", "term_kind": "APPLICATION", "target_term": "Spring 2027",
               "question_as_of": "TARGET_TERM", "evaluation_date": "2026-12-06", "observation_date": "2026-12-06",
               "award": {"kind": "NONE", "status": "UNKNOWN", "award_month": None, "award_term": None},
               "physics_ii_lecture": "UNKNOWN", "physics_ii_lab": "UNKNOWN", "program_access": "UNKNOWN",
               "unmodeled_facts": {}, "source_snapshot_ids": []}
        self.assertIsNone(tp.FactRecord.from_json(row).evidence_cutoff_date)
        with_cutoff = tp.FactRecord.from_json({**row, "evidence_cutoff_date": "2026-10-15"})
        self.assertEqual(with_cutoff.effective_cutoff, date(2026, 10, 15))
        for bad in ({**row, "evidence_cutoff_date": "2026-10-5"}, {**row, "evidence_cutoff_date": None},
                    {**row, "evidence_cutoff": "2026-10-15"}):
            with self.assertRaises(ValueError):
                tp.FactRecord.from_json(bad)


class CutoffEnforcementTests(unittest.TestCase):
    """The same registry and the same facts; only the evidence cutoff moves."""

    def test_undated_page_visibility_follows_the_effective_cutoff_earlier_equal_later(self):
        cases = (
            (date(2026, 12, 5), "ABSTAIN", ("SOURCE_NOT_YET_OBSERVED",), ()),
            (date(2026, 12, 6), "MET", (), BOTH_UF),
            (date(2026, 12, 7), "MET", (), BOTH_UF),
        )
        for evidence, status, notes, cited in cases:
            out = tp.evaluate(clas(evidence_cutoff_date=evidence))
            self.assertEqual(out.status.name, status, evidence)
            self.assertEqual(out.cited_clause_ids, cited, evidence)
            for note in notes:
                self.assertIn(note, out.qualifiers)

    def test_a_later_evidence_cutoff_cannot_widen_the_evaluation_date(self):
        out = tp.evaluate(clas(evaluation_date=date(2026, 12, 5), observation_date=date(2026, 12, 5),
                               evidence_cutoff_date=date(2026, 12, 6)))
        self.assertEqual((out.status, out.reason, out.cited_clause_ids), (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE, ()))
        self.assertIn("SOURCE_NOT_YET_OBSERVED", out.qualifiers)

    def test_evaluation_date_after_evidence_cutoff_does_not_widen_either(self):
        out = tp.evaluate(clas(evaluation_date=date(2026, 12, 20), observation_date=date(2026, 12, 6),
                               evidence_cutoff_date=date(2026, 12, 5)))
        self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.ABSTAIN, ()))
        self.assertIn("SOURCE_NOT_YET_OBSERVED", out.qualifiers)

    def test_publication_path_uses_the_effective_cutoff(self):
        for evaluation, evidence in ((date(2025, 10, 25), date(2025, 10, 19)), (date(2025, 10, 19), date(2025, 10, 25))):
            out = tp.evaluate(irsc(evaluation_date=evaluation, evidence_cutoff_date=evidence))
            self.assertEqual((out.status, out.reason, out.cited_clause_ids), (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE, ()))
            self.assertIn("SOURCE_NOT_YET_PUBLISHED", out.qualifiers)

    def test_modification_path_uses_the_effective_cutoff(self):
        # UCF article: published 2025-10-20, modified 2025-10-21, no verified earlier artifact.
        blocked = tp.evaluate(irsc(evaluation_date=date(2025, 10, 25), evidence_cutoff_date=date(2025, 10, 20)))
        self.assertEqual((blocked.status, blocked.cited_clause_ids), (tp.Status.ABSTAIN, ()))
        self.assertIn("SOURCE_MODIFIED_AFTER_CUTOFF", blocked.qualifiers)
        blocked = tp.evaluate(irsc(evaluation_date=date(2025, 10, 20), evidence_cutoff_date=date(2025, 10, 25)))
        self.assertIn("SOURCE_MODIFIED_AFTER_CUTOFF", blocked.qualifiers)
        for evaluation, evidence in ((date(2025, 10, 21), date(2025, 10, 21)), (date(2025, 10, 25), date(2025, 10, 21)),
                                     (date(2025, 10, 21), date(2025, 10, 25))):
            out = tp.evaluate(irsc(evaluation_date=evaluation, evidence_cutoff_date=evidence))
            self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.PRELAUNCH_NOT_AVAILABLE, ("UCF-DC-LAUNCH-FALL2025",)))

    def test_known_publication_does_not_backdate_a_snapshot_observed_later(self):
        # Publication anchors visibility; the clause's own snapshot date is reported, never relabeled earlier.
        for observation in (EVAL, date(2025, 10, 21)):
            out = tp.evaluate(irsc(evaluation_date=date(2025, 10, 21), observation_date=observation))
            self.assertEqual(out.status, tp.Status.PRELAUNCH_NOT_AVAILABLE)
            self.assertIn("CONTROLLING_SNAPSHOT_AFTER_CUTOFF:UCF-DC-LAUNCH-FALL2025", out.qualifiers, observation)
            context = [q for q in out.qualifiers if q.startswith("CONTEXT_SNAPSHOT_AFTER_CUTOFF:")]
            self.assertEqual(context, [f"CONTEXT_SNAPSHOT_AFTER_CUTOFF:{i}" for i in out.context_clause_ids])
            self.assertFalse([q for q in out.qualifiers if q.startswith("CONTROLLING") and "UCF-DC" not in q])
        control = tp.evaluate(irsc())
        self.assertFalse([q for q in control.qualifiers if "SNAPSHOT_AFTER_CUTOFF" in q])

    def test_context_clauses_are_filtered_by_the_effective_cutoff(self):
        early = tp.evaluate(irsc(evidence_cutoff_date=date(2025, 9, 25)))
        self.assertEqual((early.status, early.cited_clause_ids), (tp.Status.ABSTAIN, ()))
        self.assertEqual(early.context_clause_ids, ("UCF-AESC-COMMITTEE-REC-20250922", "VALENCIA-PROPOSAL-MEMO-20250911"))
        self.assertIn("EVIDENCE_CUTOFF_BEFORE_EVALUATION_DATE", early.qualifiers)
        later = tp.evaluate(irsc(target_term=tp.Term(2026, "SPRING"), evidence_cutoff_date=date(2025, 11, 1)))
        self.assertIn("IRSC-DC-ALUMNI-HISTORICAL-AA", later.context_clause_ids)
        self.assertNotIn("EVIDENCE_CUTOFF_BEFORE_EVALUATION_DATE", tp.evaluate(irsc()).qualifiers)

    def test_rescission_path_uses_the_effective_cutoff(self):
        base = tp.default_registry()
        partner = next(c for c in base.clauses if c.role == "PARTNER_TERM")
        rescission = dataclasses.replace(partner, clause_id="SYNTHETIC-RESCISSION", role="RESCISSION",
                                         event_kind=tp.EventKind.RESCISSION, publication_date=date(2025, 11, 1),
                                         last_modified_date=None, term_kind=None, from_term=None)
        registry = tp.Registry(list(base.clauses) + [rescission], checklists=base.checklists)
        hidden = tp.evaluate(irsc(evidence_cutoff_date=date(2025, 10, 31)), registry)
        self.assertEqual((hidden.status, hidden.cited_clause_ids), (tp.Status.PRELAUNCH_NOT_AVAILABLE, ("UCF-DC-LAUNCH-FALL2025",)))
        shown = tp.evaluate(irsc(evidence_cutoff_date=date(2025, 11, 1)), registry)
        self.assertEqual((shown.status, shown.reason), (tp.Status.ABSTAIN, tp.Reason.SOURCE_CONFLICT))
        both_late = tp.evaluate(irsc(evaluation_date=date(2025, 10, 31), evidence_cutoff_date=date(2025, 11, 1)), registry)
        self.assertEqual(both_late.status, tp.Status.PRELAUNCH_NOT_AVAILABLE)


class ObservationDateQuestionTests(unittest.TestCase):
    def credential(self, **changes):
        base = dict(question=tp.Question.CREDENTIAL_QUALIFIES, question_as_of=tp.AsOf.OBSERVATION_DATE,
                    award=tp.Award(tp.AwardKind.AS_ARTICULATED, tp.AwardStatus.AWARDED, award_month="2025-05"))
        base.update(changes)
        return irsc(**base)

    def test_control_answers_when_the_snapshot_is_inside_the_cutoff(self):
        out = tp.evaluate(self.credential())
        self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.CREDENTIAL_OUTSIDE_ROUTE, ("IRSC-DC-LEGAL-AS-NONE-CURRENTLY",)))

    def test_snapshot_after_cutoff_must_abstain(self):
        out = tp.evaluate(self.credential(evidence_cutoff_date=date(2025, 10, 21)))
        self.assertEqual((out.status, out.reason, out.cited_clause_ids), (tp.Status.ABSTAIN, tp.Reason.TEMPORAL_LIMIT, ()))
        self.assertIn("OBSERVATION_AFTER_EVIDENCE_CUTOFF", out.qualifiers)
        out = tp.evaluate(self.credential(evaluation_date=date(2026, 12, 6), observation_date=date(2026, 12, 7)))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.TEMPORAL_LIMIT))

    def test_snapshot_exactly_at_the_cutoff_is_allowed(self):
        out = tp.evaluate(self.credential(evidence_cutoff_date=EVAL))
        self.assertEqual(out.status, tp.Status.CREDENTIAL_OUTSIDE_ROUTE)

    def test_known_publication_cannot_launder_a_later_snapshot(self):
        registry = tp.default_registry()
        dated = swap(registry, "AS_NONE", publication_date=date(2025, 9, 1), last_modified_date=None)
        fact = self.credential(evidence_cutoff_date=date(2025, 10, 21))
        out = tp.evaluate(fact, dated)
        self.assertEqual((out.status, out.reason, out.cited_clause_ids), (tp.Status.ABSTAIN, tp.Reason.TEMPORAL_LIMIT, ()))
        # The same dated clause is perfectly usable for a term question; only the observation-date reading is blocked.
        self.assertEqual(tp.evaluate(irsc(evidence_cutoff_date=date(2025, 10, 21)), dated).status, tp.Status.PRELAUNCH_NOT_AVAILABLE)

    def test_limited_access_and_restricted_major_observation_questions_also_abstain(self):
        limited = irsc(question=tp.Question.LIMITED_ACCESS_ADMISSION, question_as_of=tp.AsOf.OBSERVATION_DATE,
                       program_access=tp.ProgramAccess.LIMITED_ACCESS)
        self.assertEqual(tp.evaluate(limited).status, tp.Status.NOT_IN_SCOPE_OF_ROUTE)
        out = tp.evaluate(dataclasses.replace(limited, evidence_cutoff_date=date(2025, 10, 21)))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.TEMPORAL_LIMIT))
        major = clas(question_as_of=tp.AsOf.OBSERVATION_DATE, evidence_cutoff_date=date(2026, 12, 5))
        self.assertEqual(tp.evaluate(major).reason, tp.Reason.TEMPORAL_LIMIT)
        self.assertEqual(tp.evaluate(clas(question_as_of=tp.AsOf.OBSERVATION_DATE)).status, tp.Status.MET)


class CutoffBypassTests(unittest.TestCase):
    """Review block: nested sensitivity and 'as observed' comparisons must not read a snapshot past the cutoff."""

    def early_as_none(self):
        return swap(tp.default_registry(), "AS_NONE", publication_date=date(2025, 9, 1), last_modified_date=None)

    def test_nested_observation_sensitivity_uses_the_same_guard(self):
        registry = self.early_as_none()
        for question, award, access in ((tp.Question.CREDENTIAL_QUALIFIES, tp.Award(tp.AwardKind.AS_ARTICULATED, tp.AwardStatus.AWARDED, award_month="2025-05"), tp.ProgramAccess.UNKNOWN),
                                        (tp.Question.LIMITED_ACCESS_ADMISSION, tp.Award(tp.AwardKind.AA, tp.AwardStatus.AWARDED, award_month="2025-05"), tp.ProgramAccess.LIMITED_ACCESS)):
            target = irsc(question=question, award=award, program_access=access, target_term=tp.Term(2026, "FALL"),
                          evidence_cutoff_date=date(2025, 10, 21))
            direct = tp.evaluate(dataclasses.replace(target, question_as_of=tp.AsOf.OBSERVATION_DATE), registry)
            out = tp.evaluate(target, registry)
            sensitivity = out.observation_sensitivity
            self.assertEqual((direct.status, direct.reason, direct.cited_clause_ids), (tp.Status.ABSTAIN, tp.Reason.TEMPORAL_LIMIT, ()))
            self.assertEqual((sensitivity["status"], sensitivity["reason"], sensitivity["cited_clause_ids"]),
                             (direct.status.name, direct.reason.name, []), question)
            self.assertFalse(sensitivity["scored"])
        # With the snapshot inside the cutoff the sensitivity block is still the real observation-date reading.
        inside = tp.evaluate(irsc(question=tp.Question.CREDENTIAL_QUALIFIES, target_term=tp.Term(2026, "FALL"),
                                  award=tp.Award(tp.AwardKind.AS_ARTICULATED, tp.AwardStatus.AWARDED, award_month="2025-05")), registry)
        self.assertEqual(inside.observation_sensitivity["status"], "CREDENTIAL_OUTSIDE_ROUTE")

    def test_future_term_gate_cannot_be_disabled_by_a_late_observation(self):
        registry = tp.default_registry()
        bounded = tp.Registry([dataclasses.replace(c, applies_onward=False) if c.role == "UF_PHY2_TERM_RULE" else c
                               for c in registry.clauses], checklists=registry.checklists)
        for question in (tp.Question.REQUIRED_COURSE_CHECKLIST, tp.Question.SELECTED_PHYSICS_II_LAB):
            for observation in (EVAL, date(2027, 6, 1), date(2030, 1, 1)):
                out = tp.evaluate(clas(question=question, target_term=tp.Term(2027, "FALL"), observation_date=observation,
                                       physics_ii_lecture=C.COMPLETE, physics_ii_lab=C.COMPLETE), bounded)
                self.assertEqual((out.status, out.reason, out.cited_clause_ids),
                                 (tp.Status.ABSTAIN, tp.Reason.TEMPORAL_LIMIT, ()), (question, observation))
                self.assertIn("RULE_NOT_STATED_ONWARD", out.qualifiers)

    def test_later_term_limit_reason_is_not_downgraded_by_a_late_observation(self):
        for observation in (EVAL, date(2030, 1, 1)):
            out = tp.evaluate(irsc(question=tp.Question.CREDENTIAL_QUALIFIES, target_term=tp.Term(2027, "SPRING"),
                                   observation_date=observation,
                                   award=tp.Award(tp.AwardKind.AS_ARTICULATED, tp.AwardStatus.AWARDED, award_month="2025-05")))
            self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.TEMPORAL_LIMIT), observation)

    def test_award_state_is_clamped_to_the_effective_cutoff(self):
        planned_term = tp.Award(tp.AwardKind.AA, tp.AwardStatus.AWARDED, award_term=tp.Term(2027, "SPRING"))
        month = tp.Award(tp.AwardKind.AA, tp.AwardStatus.AWARDED, award_month="2027-03")
        for observation in (EVAL, date(2030, 1, 1)):
            self.assertEqual(tp._award_state(irsc(award=planned_term, observation_date=observation)), "FUTURE")
            self.assertEqual(tp._award_state(irsc(award=month, observation_date=observation)), "UNKNOWN")


class RequiredCourseChecklistTests(unittest.TestCase):
    def evaluate(self, done=TRACK_A, registry=None, **changes):
        return tp.evaluate(clas(course_statuses=courses(done, **changes.pop("statuses", {})), **changes), registry)

    def test_complete_list_is_met_with_the_exact_distinct_clause_pair(self):
        out = self.evaluate()
        self.assertEqual((out.status, out.reason, out.cited_clause_ids), (tp.Status.MET, None, BOTH_UF))
        self.assertEqual(out.temporal_scope, "application_term_rule")
        for note in ("SELECTED_CHECK_ONLY", "COURSE_CHECKLIST_ONLY", "APPLICATION_TERM_RULE"):
            self.assertIn(note, out.qualifiers)

    def test_each_level_accepts_either_listed_alternative_independently(self):
        for physics_i, physics_ii in ((("PHY2053", "PHY2053L"), ("PHY2054", "PHY2054L")),
                                      (("PHY2048", "PHY2048L"), ("PHY2049", "PHY2049L")),
                                      (("PHY2048", "PHY2048L"), ("PHY2054", "PHY2054L")),
                                      (("PHY2053", "PHY2053L"), ("PHY2049", "PHY2049L"))):
            out = self.evaluate(("MAC2311", "MAC2312", "MAC2313") + physics_i + physics_ii)
            self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.MET, BOTH_UF), (physics_i, physics_ii))

    def test_a_lab_from_the_other_number_never_completes_an_alternative(self):
        # Lecture PHY2054 with the PHY2049L lab: neither listed alternative is whole, and both are ruled out.
        done = ("MAC2311", "MAC2312", "MAC2313", "PHY2053", "PHY2053L", "PHY2054", "PHY2049L")
        out = self.evaluate(done, statuses={"PHY2054L": "MISSING", "PHY2049": "MISSING"})
        self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.NOT_MET, BOTH_UF))
        self.assertIn("UNMET:PHYSICS_II", out.qualifiers)
        # With the other alternative still unknown, the answer is not a negative and never a positive.
        open_ = self.evaluate(done)
        self.assertEqual((open_.status, open_.reason, open_.cited_clause_ids),
                         (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE, ()))

    def test_decisive_missing_course_is_not_met_when_all_alternatives_are_ruled_out(self):
        # Calculus and Physics I are settled by the course list alone: the term clause is context, not a control.
        out = self.evaluate(("MAC2311", "MAC2312") + TRACK_A[3:], statuses={"MAC2313": "MISSING"})
        self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.NOT_MET, (LIST_ONLY,)))
        self.assertEqual(out.context_clause_ids, (TERM_RULE,))
        self.assertIn("UNMET:MAC2313", out.qualifiers)
        both_out = self.evaluate(TRACK_A[:3], statuses={"PHY2053": "MISSING", "PHY2048L": "MISSING"})
        self.assertEqual((both_out.status, both_out.cited_clause_ids), (tp.Status.NOT_MET, (LIST_ONLY,)))
        self.assertIn("UNMET:PHYSICS_I", both_out.qualifiers)

    def test_one_alternative_ruled_out_and_another_open_is_not_a_negative(self):
        for other in ("IN_PROGRESS", "UNKNOWN"):
            out = self.evaluate(TRACK_A[:5], statuses={"PHY2054": "MISSING", "PHY2049": other})
            self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE), other)
            self.assertEqual(out.cited_clause_ids, ())

    def test_unknown_or_in_progress_without_a_decisive_miss_abstains(self):
        for status in ("IN_PROGRESS", "UNKNOWN"):
            out = self.evaluate(TRACK_A[:6], statuses={"PHY2054L": status})
            self.assertEqual((out.status, out.reason, out.cited_clause_ids),
                             (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE, ()), status)
        absent = self.evaluate(TRACK_A[1:])
        self.assertEqual(absent.status, tp.Status.ABSTAIN)

    def test_a_decisive_miss_stands_even_while_other_courses_are_open(self):
        out = self.evaluate(("MAC2311", "MAC2312"), statuses={"MAC2313": "MISSING", "PHY2054": "IN_PROGRESS"})
        self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.NOT_MET, (LIST_ONLY,)))

    def test_met_requires_a_list_known_complete(self):
        registry = tp.default_registry()
        partial = tp.Registry(registry.clauses, checklists=tuple(
            dataclasses.replace(c, list_complete=False) for c in registry.checklists))
        out = self.evaluate(registry=partial)
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE))
        self.assertIn("COURSE_LIST_NOT_KNOWN_COMPLETE", out.qualifiers)
        missing = self.evaluate(("MAC2311", "MAC2312") + TRACK_A[3:], registry=partial, statuses={"MAC2313": "MISSING"})
        self.assertEqual(missing.status, tp.Status.NOT_MET)

    def test_unregistered_checklist_or_unbound_clause_abstains(self):
        registry = tp.default_registry()
        for blocked in (tp.Registry(registry.clauses), tp.Registry(registry.clauses, checklists=tuple(
                dataclasses.replace(c, course_list_clause_id="OTHER-CLAUSE") for c in registry.checklists))):
            out = self.evaluate(registry=blocked)
            self.assertEqual((out.status, out.reason, out.cited_clause_ids),
                             (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE, ()))
            self.assertIn("CHECKLIST_NOT_REGISTERED", out.qualifiers)

    def test_minimum_criteria_is_never_answered_positive_from_the_course_subset(self):
        # The course statuses are not read by MINIMUM_CRITERIA at all; the legacy Physics II fields stay unknown here.
        out = self.evaluate(question=tp.Question.MINIMUM_CRITERIA)
        self.assertEqual((out.status, out.polarity, out.cited_clause_ids), (tp.Status.ABSTAIN, "ABSTAIN", ()))
        both = clas(question=tp.Question.MINIMUM_CRITERIA, course_statuses=courses(TRACK_A),
                    physics_ii_lecture=C.COMPLETE, physics_ii_lab=C.COMPLETE)
        done = tp.evaluate(both)
        self.assertEqual((done.status, done.reason), (tp.Status.ABSTAIN, tp.Reason.UNSUPPORTED_INPUT))
        self.assertIn("question:MINIMUM_CRITERIA", done.unsupported_fields)

    def test_no_gpa_or_credit_threshold_is_invented(self):
        low = clas(unmodeled_facts=(("overall_gpa", 0.4), ("prerequisite_gpa", 0.1)))
        out = tp.evaluate(low)
        self.assertEqual(out.status, tp.Status.MET)
        self.assertEqual(out.unevaluated_fields, ("overall_gpa", "prerequisite_gpa"))
        self.assertNotIn("gpa", out.explanation.lower().replace("no gpa", ""))
        registry_text = (ROOT / "policy/florida-typed-clauses.json").read_text()
        self.assertEqual(json.loads(registry_text)["checklists"][0]["requirements"].__len__(), 5)
        for requirement in json.loads(registry_text)["checklists"][0]["requirements"]:
            self.assertNotIn("min_grade", requirement)
            self.assertNotIn("gpa", requirement)

    def test_term_and_modality_gates_come_before_the_checklist(self):
        before = self.evaluate(target_term=tp.Term(2026, "FALL"))
        self.assertEqual((before.status, before.reason), (tp.Status.ABSTAIN, tp.Reason.UNKNOWN_VERSION))
        entry = self.evaluate(term_kind=tp.TermKind.ENTRY)
        self.assertEqual(entry.reason, tp.Reason.TERM_KIND_MISMATCH)
        online = self.evaluate(modality=tp.Modality.ONLINE)
        self.assertEqual((online.reason, online.cited_clause_ids), (tp.Reason.OUT_OF_SCOPE, ("UF-CLAS-MODALITY-ONLINE-REDIRECT",)))
        later = self.evaluate(target_term=tp.Term(2027, "FALL"))
        self.assertEqual((later.status, later.cited_clause_ids), (tp.Status.MET, BOTH_UF))
        self.assertIn("FUTURE_TERM_ONWARD_RULE_AS_OBSERVED", later.qualifiers)

    def test_course_status_input_is_validated_and_does_not_read_legacy_fields(self):
        with self.assertRaises(ValueError):
            clas(course_statuses={"mac2311": C.COMPLETE})
        with self.assertRaises(ValueError):
            clas(course_statuses={"MAC2311": "COMPLETE"})
        legacy = clas(course_statuses=courses(TRACK_A[:6]), physics_ii_lecture=C.COMPLETE, physics_ii_lab=C.COMPLETE)
        self.assertEqual(tp.evaluate(legacy).status, tp.Status.ABSTAIN)

    def test_json_carries_course_statuses(self):
        row = {"case_id": "x", "scope": "RESTRICTED_MAJOR", "subject": "uf-clas-cs", "modality": "RESIDENTIAL",
               "question": "REQUIRED_COURSE_CHECKLIST", "term_kind": "APPLICATION", "target_term": "Spring 2027",
               "question_as_of": "TARGET_TERM", "evaluation_date": "2026-12-06", "observation_date": "2026-12-06",
               "award": {"kind": "NONE", "status": "UNKNOWN", "award_month": None, "award_term": None},
               "physics_ii_lecture": "UNKNOWN", "physics_ii_lab": "UNKNOWN", "program_access": "UNKNOWN",
               "unmodeled_facts": {}, "source_snapshot_ids": [],
               "course_statuses": {code: "COMPLETE" for code in TRACK_A}}
        self.assertEqual(tp.evaluate(tp.FactRecord.from_json(row)).status, tp.Status.MET)
        with self.assertRaises(ValueError):
            tp.FactRecord.from_json({**row, "course_statuses": {"MAC2311": "DONE"}})

    def test_cutoff_and_checklist_contrast_on_the_same_course_record(self):
        record = courses(TRACK_A)
        inside = tp.evaluate(clas(course_statuses=record, evidence_cutoff_date=EVAL))
        outside = tp.evaluate(clas(course_statuses=record, evidence_cutoff_date=date(2026, 12, 5)))
        self.assertEqual((inside.status.name, inside.cited_clause_ids), ("MET", BOTH_UF))
        self.assertEqual((outside.status.name, outside.reason.name, outside.cited_clause_ids), ("ABSTAIN", "INSUFFICIENT_EVIDENCE", ()))


class DevelopmentBeforeAfterTests(unittest.TestCase):
    def test_committed_before_after_report_is_reproducible_and_after_matches_every_literal(self):
        # The committed report records the evaluator as of its own commit. It is replayed against that pinned
        # evaluator (loaded from git objects), not the working tree, which has since changed two NOT_MET citations.
        import subprocess
        import sys
        import importlib.util
        import tempfile
        sys.path.insert(0, str(ROOT / "scripts"))
        import historical_cutoff_dev as dev
        try:
            directory = Path(tempfile.mkdtemp(prefix="typed-pinned-after-"))
            (directory / "policy").mkdir()
            for name in ("typed_policy.py", "policy/florida-typed-clauses.json"):
                blob = subprocess.run(["git", "show", f"{PINNED_AFTER}:{name}"], capture_output=True, check=True, cwd=ROOT).stdout
                (directory / name).write_bytes(blob)
            spec = importlib.util.spec_from_file_location("typed_policy_pinned_after", directory / "typed_policy.py")
            pinned = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = pinned
            spec.loader.exec_module(pinned)
            original, dev.after_module = dev.after_module, pinned
            try:
                report = dev.build()
            finally:
                dev.after_module = original
        except subprocess.CalledProcessError:
            self.skipTest("pinned commits are not available in this checkout")
        committed = json.loads((ROOT / "docs/historical-cutoff-checklist-dev-2026-12-06.json").read_text())
        self.assertEqual(report, committed)
        self.assertEqual(report["label"], "DEVELOPMENT")
        self.assertEqual(report["totals"], {"N": 14, "before_equals_expected": 5, "after_equals_expected": 14, "before_errors": 2})


if __name__ == "__main__":
    unittest.main()
