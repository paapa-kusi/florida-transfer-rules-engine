"""Typed public evaluator: authority handling, lab citation, scope, term kind and date semantics.

All facts are synthetic fixtures. Nothing here reads a frozen case or a gold label.
"""
import dataclasses
import inspect
import json
import unittest
from datetime import date, datetime
from pathlib import Path

import typed_policy as tp
import versions

ROOT = Path(__file__).resolve().parents[1]
BOTH_UF = ("UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE", "UF-CLAS-CS-PREREQ-AND-LAB")
EVAL = date(2026, 12, 6)


def clas(**changes):
    base = dict(
        case_id="synthetic-clas", scope=tp.Scope.RESTRICTED_MAJOR, subject="uf-clas-cs",
        modality=tp.Modality.RESIDENTIAL, question=tp.Question.MINIMUM_CRITERIA,
        term_kind=tp.TermKind.APPLICATION, target_term=tp.Term(2027, "SPRING"),
        question_as_of=tp.AsOf.TARGET_TERM, evaluation_date=EVAL, observation_date=EVAL,
        physics_ii_lecture=tp.CourseStatus.COMPLETE, physics_ii_lab=tp.CourseStatus.MISSING)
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


def without_role(registry, role):
    return tp.Registry([c for c in registry.clauses if c.role != role])


class FactDateTests(unittest.TestCase):
    def test_required_dates_are_validated_at_construction(self):
        for field in ("evaluation_date", "observation_date"):
            for malformed in (None, "2026-12-06", datetime(2026, 12, 6)):
                with self.subTest(field=field, malformed=malformed), self.assertRaisesRegex(ValueError, field):
                    clas(**{field: malformed})

    def test_later_observation_is_kept_but_never_widens_cutoff(self):
        earlier = date(2026, 12, 3)
        fact = clas(evaluation_date=earlier, observation_date=EVAL)
        self.assertEqual(fact.observation_date, EVAL)
        self.assertEqual(fact.reference_date, earlier)


class LabCitationTests(unittest.TestCase):
    def test_missing_lab_cites_both_controlling_clauses_exactly(self):
        out = tp.evaluate(clas())
        self.assertEqual(out.status, tp.Status.NOT_MET)
        self.assertEqual(out.cited_clause_ids, BOTH_UF)
        self.assertEqual(out.temporal_scope, "application_term_rule")

    def test_old_engine_cites_only_the_term_clause(self):
        # Pins the unchanged old behavior the typed engine is meant to improve on.
        old = versions.audit(versions.clas("spring-2027", "missing", "complete"))["screen"]
        self.assertEqual((old["status"], old["sources"]), ("Selected check not met", ["uf-clas-cs-required"]))

    def test_spring_legacy_aggregate_matches_selected_check_with_legacy_citations(self):
        for report, lab, typed_status, rendered in (
            ("complete", tp.CourseStatus.COMPLETE, tp.Status.MET, "Selected check met"),
            ("missing", tp.CourseStatus.MISSING, tp.Status.NOT_MET, "Selected check not met"),
            ("unknown", tp.CourseStatus.UNKNOWN, tp.Status.ABSTAIN, "Insufficient evidence"),
        ):
            with self.subTest(report=report):
                fact = clas(question=tp.Question.SELECTED_PHYSICS_II_LAB, physics_ii_lab=lab)
                self.assertEqual(tp.evaluate(fact).status, typed_status)
                screen = versions.audit(versions.clas("spring-2027", report, "complete"))["screen"]
                self.assertEqual((screen["status"], screen["sources"]), (rendered, ["uf-clas-cs-required"]))

    def test_fall_incoming_cohort_referral_is_separate_from_the_typed_application_term(self):
        for other, expected in (("complete", "Transition review"), ("unknown", "Insufficient evidence"),
                                ("missing", "Selected check not met")):
            with self.subTest(other=other):
                screen = versions.audit(versions.clas("fall-2026", "missing", other))["screen"]
                self.assertEqual((screen["status"], screen["sources"]), (expected, ["uf-clas-cs-transition"]))
        for reported, expected in (("complete", "Selected check met"), ("unknown", "Insufficient evidence")):
            case = {"lane": "uf-clas-cs", "term": "fall-2026", "physics_ii": reported}
            self.assertEqual(versions.audit(case)["screen"]["status"], expected)
        typed = tp.evaluate(clas(question=tp.Question.SELECTED_PHYSICS_II_LAB, target_term=tp.Term(2026, "FALL")))
        self.assertEqual((typed.status, typed.reason, typed.cited_clause_ids), (tp.Status.ABSTAIN, tp.Reason.UNKNOWN_VERSION, ()))

    def test_lab_without_lecture_and_lecture_without_lab_are_both_negative(self):
        for lecture, lab in ((tp.CourseStatus.COMPLETE, tp.CourseStatus.MISSING),
                             (tp.CourseStatus.MISSING, tp.CourseStatus.COMPLETE),
                             (tp.CourseStatus.MISSING, tp.CourseStatus.MISSING)):
            out = tp.evaluate(clas(physics_ii_lecture=lecture, physics_ii_lab=lab))
            self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.NOT_MET, BOTH_UF))

    def test_unfinished_or_unknown_lab_is_not_a_negative(self):
        for lab in (tp.CourseStatus.IN_PROGRESS, tp.CourseStatus.UNKNOWN):
            out = tp.evaluate(clas(physics_ii_lab=lab))
            self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE))
            self.assertEqual(out.cited_clause_ids, ())

    def test_completed_lab_never_becomes_a_full_screen_positive(self):
        out = tp.evaluate(clas(physics_ii_lab=tp.CourseStatus.COMPLETE))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.UNSUPPORTED_INPUT))
        self.assertIn("question:MINIMUM_CRITERIA", out.unsupported_fields)

    def test_selected_check_can_be_met_only_when_asked_as_selected_check(self):
        out = tp.evaluate(clas(question=tp.Question.SELECTED_PHYSICS_II_LAB, physics_ii_lab=tp.CourseStatus.COMPLETE))
        self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.MET, BOTH_UF))
        self.assertIn("SELECTED_CHECK_ONLY", out.qualifiers)

    def test_negative_is_decisive_despite_unmodeled_criteria_which_stay_visible(self):
        out = tp.evaluate(clas(unmodeled_facts=(("overall_gpa", 3.7), ("aa_awarded", True))))
        self.assertEqual(out.status, tp.Status.NOT_MET)
        self.assertEqual(out.unevaluated_fields, ("aa_awarded", "overall_gpa"))


class TermKindAndVersionTests(unittest.TestCase):
    def test_entry_or_unknown_term_kind_is_not_inferred_from_guidance(self):
        for kind in (tp.TermKind.ENTRY, tp.TermKind.UNKNOWN):
            out = tp.evaluate(clas(term_kind=kind))
            self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.TERM_KIND_MISMATCH))
            self.assertEqual(out.cited_clause_ids, ())

    def test_terms_before_the_stated_application_term_are_outside_the_slice(self):
        out = tp.evaluate(clas(target_term=tp.Term(2026, "FALL")))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.UNKNOWN_VERSION))

    def test_later_application_terms_follow_the_starting_with_wording(self):
        self.assertEqual(tp.evaluate(clas(target_term=tp.Term(2027, "FALL"))).status, tp.Status.NOT_MET)

    def test_modality_comes_before_everything_else(self):
        out = tp.evaluate(clas(modality=tp.Modality.ONLINE))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.OUT_OF_SCOPE))
        self.assertEqual(out.cited_clause_ids, ("UF-CLAS-MODALITY-ONLINE-REDIRECT",))
        out = tp.evaluate(clas(modality=tp.Modality.UNKNOWN))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE))

    def test_undated_page_is_invisible_before_it_was_observed(self):
        out = tp.evaluate(clas(evaluation_date=date(2026, 12, 5), observation_date=date(2026, 12, 5)))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE))
        self.assertIn("SOURCE_NOT_YET_OBSERVED", out.qualifiers)

    def test_observation_may_follow_evaluation_but_never_widens_the_evidence(self):
        # Contract change (was: ValueError). A snapshot recorded after the evaluation date is representable;
        # visibility still follows the evaluation date, so the undated page stays invisible.
        fact = clas(question=tp.Question.MINIMUM_CRITERIA, evaluation_date=date(2026, 12, 5), observation_date=date(2026, 12, 6))
        out = tp.evaluate(fact)
        self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.ABSTAIN, ()))
        self.assertIn("SOURCE_NOT_YET_OBSERVED", out.qualifiers)

    def test_unsupported_questions_are_visibly_unsupported_not_unknown(self):
        for question in (tp.Question.REVIEW_STAGE_GATE, tp.Question.APPLICANT_CLASSIFICATION):
            out = tp.evaluate(clas(question=question))
            self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.UNSUPPORTED_INPUT))
            self.assertEqual(out.unsupported_fields, (f"question:{question.name}",))


class AuthorityHandlingTests(unittest.TestCase):
    def setUp(self):
        self.registry = tp.default_registry()

    def test_default_pre_partner_label_cites_only_the_partner_term_statement(self):
        out = tp.evaluate(irsc())
        self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.PRELAUNCH_NOT_AVAILABLE, ("UCF-DC-LAUNCH-FALL2025",)))
        self.assertEqual(out.temporal_scope, "entry_term_before_partner_term")
        self.assertIn("RETROSPECTIVE_PARTNER_STATEMENT", out.qualifiers)
        self.assertIn("NO_EXACT_EFFECTIVE_DATE", out.qualifiers)

    def test_proposal_committee_and_announcement_do_not_establish_a_partner_term(self):
        kinds = {c.event_kind for c in self.registry.clauses}
        self.assertTrue({tp.EventKind.PROPOSAL, tp.EventKind.COMMITTEE_RECOMMENDATION,
                         tp.EventKind.ISSUER_ANNOUNCEMENT, tp.EventKind.PARTNER_TERM_STATEMENT} <= kinds)
        out = tp.evaluate(irsc(), without_role(self.registry, "PARTNER_TERM"))
        self.assertEqual((out.status, out.reason, out.cited_clause_ids),
                         (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE, ()))

    def test_registry_rejects_a_committee_recommendation_posing_as_partner_term(self):
        partner = next(c for c in self.registry.clauses if c.role == "PARTNER_TERM")
        forged = dataclasses.replace(partner, event_kind=tp.EventKind.COMMITTEE_RECOMMENDATION)
        with self.assertRaises(ValueError):
            tp.Registry([forged])

    def test_partner_statement_needs_publication_and_a_clean_modification_history(self):
        for day in (19, 20):
            out = tp.evaluate(irsc(evaluation_date=date(2025, 10, day), observation_date=date(2025, 10, day)))
            self.assertEqual((out.status, out.reason, out.cited_clause_ids), (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE, ()))
        modified = tp.evaluate(irsc(evaluation_date=date(2025, 10, 20), observation_date=date(2025, 10, 20)))
        self.assertIn("SOURCE_MODIFIED_AFTER_CUTOFF", modified.qualifiers)
        out = tp.evaluate(irsc(evaluation_date=date(2025, 10, 21), observation_date=date(2025, 10, 21)))
        self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.PRELAUNCH_NOT_AVAILABLE, ("UCF-DC-LAUNCH-FALL2025",)))

    def test_only_a_verified_pre_cutoff_artifact_overrides_a_later_modification(self):
        # No production row carries an artifact digest, and the default registry holds no artifact bytes.
        self.assertTrue(all(c.pre_cutoff_artifact_sha256 is None for c in self.registry.clauses))
        partner = next(c for c in self.registry.clauses if c.role == "PARTNER_TERM")
        capture = tp.Artifact(b"SYNTHETIC pre-modification capture of the partner statement", date(2025, 10, 20))
        verified = dataclasses.replace(partner, pre_cutoff_artifact_sha256=capture.sha256)
        registry = tp.Registry([verified if c is partner else c for c in self.registry.clauses], artifacts=[capture])
        out = tp.evaluate(irsc(evaluation_date=date(2025, 10, 20), observation_date=date(2025, 10, 20)), registry)
        self.assertEqual(out.status, tp.Status.PRELAUNCH_NOT_AVAILABLE)

    def test_duplicate_visible_same_role_clauses_are_a_conflict_not_first_wins(self):
        partner = next(c for c in self.registry.clauses if c.role == "PARTNER_TERM")
        twin = dataclasses.replace(partner, clause_id="SYNTHETIC-TWIN")
        out = tp.evaluate(irsc(), tp.Registry(list(self.registry.clauses) + [twin]))
        self.assertEqual((out.status, out.reason, out.cited_clause_ids), (tp.Status.ABSTAIN, tp.Reason.SOURCE_CONFLICT, ()))
        self.assertIn("SYNTHETIC-TWIN", out.context_clause_ids)
        self.assertIn("UCF-DC-LAUNCH-FALL2025", out.context_clause_ids)
        course = next(c for c in self.registry.clauses if c.role == "UF_COURSE_LIST")
        uf = tp.evaluate(clas(), tp.Registry(list(self.registry.clauses) + [dataclasses.replace(course, clause_id="SYNTHETIC-COURSE-TWIN")]))
        self.assertEqual((uf.status, uf.reason), (tp.Status.ABSTAIN, tp.Reason.SOURCE_CONFLICT))
        self.assertIn("SYNTHETIC-COURSE-TWIN", uf.context_clause_ids)

    def test_a_visible_rescission_gates_the_restricted_major_scope_too(self):
        course = next(c for c in self.registry.clauses if c.role == "UF_COURSE_LIST")
        rescission = dataclasses.replace(course, clause_id="SYNTHETIC-UF-RESCISSION", role="RESCISSION", event_kind=tp.EventKind.RESCISSION)
        out = tp.evaluate(clas(), tp.Registry(list(self.registry.clauses) + [rescission]))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.SOURCE_CONFLICT))
        self.assertEqual(tp.evaluate(clas()).status, tp.Status.NOT_MET)

    def test_fall_2025_is_not_pre_partner_and_activation_stays_unknown(self):
        out = tp.evaluate(irsc(target_term=tp.Term(2025, "FALL")))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE))
        self.assertIn("ACTIVATION_DATE_UNKNOWN", out.qualifiers)
        self.assertEqual(out.cited_clause_ids, ())

    def test_proposal_and_committee_are_context_never_cited(self):
        out = tp.evaluate(irsc())
        authority = dict(out.context_authority)
        self.assertEqual(authority["VALENCIA-PROPOSAL-MEMO-20250911"], "PROPOSAL")
        self.assertEqual(authority["UCF-AESC-COMMITTEE-REC-20250922"], "COMMITTEE_RECOMMENDATION")
        self.assertEqual(out.cited_clause_ids, ("UCF-DC-LAUNCH-FALL2025",))

    def test_scope_is_the_named_institution_pair(self):
        out = tp.evaluate(irsc(subject="valencia->ucf"))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.OUT_OF_SCOPE))

    def test_application_term_kind_is_rejected_for_the_partner_entry_rule(self):
        out = tp.evaluate(irsc(term_kind=tp.TermKind.APPLICATION))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.TERM_KIND_MISMATCH))

    def test_a_visible_rescission_is_a_conflict_and_absence_is_not_one(self):
        self.assertEqual(tp.evaluate(irsc()).status, tp.Status.PRELAUNCH_NOT_AVAILABLE)
        partner = next(c for c in self.registry.clauses if c.role == "PARTNER_TERM")
        rescission = dataclasses.replace(
            partner, clause_id="SYNTHETIC-RESCISSION", role="RESCISSION", event_kind=tp.EventKind.RESCISSION,
            term_kind=None, from_term=None,
            publication_date=date(2026, 1, 15), source_observed_date=date(2026, 1, 15))
        registry = tp.Registry(list(self.registry.clauses) + [rescission])
        out = tp.evaluate(irsc(), registry)
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.SOURCE_CONFLICT))
        early = tp.evaluate(irsc(evaluation_date=date(2025, 12, 1), observation_date=date(2025, 12, 1)), registry)
        self.assertEqual(early.status, tp.Status.PRELAUNCH_NOT_AVAILABLE)

    def test_later_terms_are_not_validated_by_a_present_tense_page(self):
        out = tp.evaluate(irsc(target_term=tp.Term(2027, "SPRING"), award=tp.Award(tp.AwardKind.AA, tp.AwardStatus.AWARDED, award_month="2023-05")))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.TEMPORAL_LIMIT))
        self.assertEqual(out.cited_clause_ids, ())
        kinds = dict(out.context_authority)
        self.assertEqual(kinds["UCF-DC-LAUNCH-FALL2025"], "PARTNER_TERM_STATEMENT")
        self.assertEqual(kinds["IRSC-DC-ALUMNI-HISTORICAL-AA"], "ISSUER_ANNOUNCEMENT")


class CredentialAndLimitedAccessTests(unittest.TestCase):
    def test_as_clause_supports_observation_date_negative_only(self):
        as_fact = irsc(question=tp.Question.CREDENTIAL_QUALIFIES, question_as_of=tp.AsOf.OBSERVATION_DATE,
                       term_kind=tp.TermKind.UNKNOWN, target_term=tp.Term(2027, "SPRING"),
                       award=tp.Award(tp.AwardKind.AS_OTHER, tp.AwardStatus.AWARDED, award_term=tp.Term(2027, "SPRING")))
        out = tp.evaluate(as_fact)
        self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.CREDENTIAL_OUTSIDE_ROUTE, ("IRSC-DC-LEGAL-AS-NONE-CURRENTLY",)))
        self.assertEqual(out.temporal_scope, "observation_date_only")
        self.assertIn("FUTURE_AWARD_CLAIM", out.qualifiers)
        future = tp.evaluate(dataclasses.replace(as_fact, question_as_of=tp.AsOf.TARGET_TERM, target_term=tp.Term(2028, "FALL"),
                                                 award=tp.Award(tp.AwardKind.AS_OTHER, tp.AwardStatus.PLANNED, award_term=tp.Term(2028, "FALL"))))
        self.assertEqual((future.status, future.reason, future.cited_clause_ids),
                         (tp.Status.ABSTAIN, tp.Reason.TEMPORAL_LIMIT, ()))

    def test_observation_date_must_match_the_observed_page(self):
        as_fact = irsc(question=tp.Question.CREDENTIAL_QUALIFIES, question_as_of=tp.AsOf.OBSERVATION_DATE,
                       term_kind=tp.TermKind.UNKNOWN,
                       award=tp.Award(tp.AwardKind.AS_OTHER, tp.AwardStatus.AWARDED, award_month="2026-05"),
                       evaluation_date=date(2027, 1, 15), observation_date=date(2027, 1, 15))
        self.assertEqual(tp.evaluate(as_fact).reason, tp.Reason.INSUFFICIENT_EVIDENCE)

    def test_aa_is_documented_as_of_observation_with_the_limit_as_a_qualifier(self):
        fact = irsc(question=tp.Question.CREDENTIAL_QUALIFIES, question_as_of=tp.AsOf.OBSERVATION_DATE,
                    term_kind=tp.TermKind.UNKNOWN,
                    award=tp.Award(tp.AwardKind.AA, tp.AwardStatus.AWARDED, award_month="2023-05"))
        out = tp.evaluate(fact)
        self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.ROUTE_DOCUMENTED, ("IRSC-DC-LEGAL-GUARANTEE-AND-PROGRAM-SCOPE",)))
        self.assertIn("LIMITED_ACCESS_BOUNDARY", out.qualifiers)
        self.assertIn("CONSISTENT_WITH_UNIVERSITY_POLICY", out.qualifiers)

    def test_planned_aa_is_not_a_present_qualification(self):
        fact = irsc(question=tp.Question.CREDENTIAL_QUALIFIES, question_as_of=tp.AsOf.OBSERVATION_DATE,
                    term_kind=tp.TermKind.UNKNOWN,
                    award=tp.Award(tp.AwardKind.AA, tp.AwardStatus.PLANNED, award_term=tp.Term(2027, "SPRING")))
        self.assertEqual(tp.evaluate(fact).reason, tp.Reason.TEMPORAL_LIMIT)

    def test_limited_access_boundary_never_collapses_into_an_affirmative(self):
        for question in (tp.Question.LIMITED_ACCESS_ADMISSION, tp.Question.CREDENTIAL_QUALIFIES):
            out = tp.evaluate(irsc(question=question, question_as_of=tp.AsOf.OBSERVATION_DATE,
                                   term_kind=tp.TermKind.UNKNOWN, program_access=tp.ProgramAccess.LIMITED_ACCESS,
                                   award=tp.Award(tp.AwardKind.AA, tp.AwardStatus.AWARDED, award_month="2023-05")))
            self.assertEqual(out.status, tp.Status.NOT_IN_SCOPE_OF_ROUTE)
            self.assertEqual(out.cited_clause_ids, ("IRSC-DC-LEGAL-GUARANTEE-AND-PROGRAM-SCOPE",))
            self.assertIn("PROGRAM_OUTCOME_UNKNOWN", out.qualifiers)
        unknown = tp.evaluate(irsc(question=tp.Question.LIMITED_ACCESS_ADMISSION, term_kind=tp.TermKind.UNKNOWN))
        self.assertEqual(unknown.reason, tp.Reason.INSUFFICIENT_EVIDENCE)

    def test_ftic_classification_is_unsupported(self):
        out = tp.evaluate(irsc(question=tp.Question.APPLICANT_CLASSIFICATION))
        self.assertEqual((out.reason, out.unsupported_fields), (tp.Reason.UNSUPPORTED_INPUT, ("question:APPLICANT_CLASSIFICATION",)))

    def test_statewide_scope_is_not_modeled(self):
        out = tp.evaluate(irsc(scope=tp.Scope.STATEWIDE_2PLUS2, subject="statewide"))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.OUT_OF_SCOPE))


class AsOfTests(unittest.TestCase):
    def limited(self, **changes):
        base = dict(question=tp.Question.LIMITED_ACCESS_ADMISSION, term_kind=tp.TermKind.UNKNOWN,
                    program_access=tp.ProgramAccess.LIMITED_ACCESS, target_term=tp.Term(2027, "SPRING"),
                    question_as_of=tp.AsOf.TARGET_TERM)
        base.update(changes)
        return irsc(**base)

    def test_target_term_question_from_a_present_tense_page_abstains_with_an_unscored_sensitivity(self):
        out = tp.evaluate(self.limited())
        self.assertEqual((out.status, out.reason, out.cited_clause_ids), (tp.Status.ABSTAIN, tp.Reason.TEMPORAL_LIMIT, ()))
        self.assertIn("OBSERVATION_DATE_SCOPE_ONLY", out.qualifiers)
        self.assertEqual(out.observation_sensitivity["status"], "NOT_IN_SCOPE_OF_ROUTE")
        self.assertEqual(out.observation_sensitivity["cited_clause_ids"], ["IRSC-DC-LEGAL-GUARANTEE-AND-PROGRAM-SCOPE"])
        self.assertFalse(out.observation_sensitivity["scored"])
        self.assertIsNone(tp.evaluate(self.limited(question_as_of=tp.AsOf.OBSERVATION_DATE)).observation_sensitivity)

    def test_credential_plus_limited_access_honors_the_target_term_too(self):
        out = tp.evaluate(self.limited(question=tp.Question.CREDENTIAL_QUALIFIES,
                                       award=tp.Award(tp.AwardKind.AA, tp.AwardStatus.AWARDED, award_month="2023-05")))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.TEMPORAL_LIMIT))

    def test_as_credential_asked_for_a_future_target_term_abstains_with_sensitivity(self):
        out = tp.evaluate(irsc(question=tp.Question.CREDENTIAL_QUALIFIES, question_as_of=tp.AsOf.TARGET_TERM, term_kind=tp.TermKind.UNKNOWN,
                               target_term=tp.Term(2027, "SPRING"),
                               award=tp.Award(tp.AwardKind.AS_OTHER, tp.AwardStatus.AWARDED, award_term=tp.Term(2027, "SPRING"))))
        self.assertEqual((out.status, out.reason, out.cited_clause_ids), (tp.Status.ABSTAIN, tp.Reason.TEMPORAL_LIMIT, ()))
        self.assertEqual(out.observation_sensitivity["status"], "CREDENTIAL_OUTSIDE_ROUTE")

    def test_target_term_not_clearly_after_observation_is_not_a_decision_either(self):
        out = tp.evaluate(self.limited(target_term=tp.Term(2026, "FALL")))
        self.assertEqual((out.status, out.reason), (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE))

    def test_expressly_onward_uf_rule_is_marked_and_a_non_onward_rule_is_not_extended(self):
        out = tp.evaluate(clas(target_term=tp.Term(2027, "FALL")))
        self.assertEqual(out.status, tp.Status.NOT_MET)
        self.assertIn("FUTURE_TERM_ONWARD_RULE_AS_OBSERVED", out.qualifiers)
        registry = tp.default_registry()
        rule = next(c for c in registry.clauses if c.role == "UF_PHY2_TERM_RULE")
        bounded = tp.Registry([dataclasses.replace(c, applies_onward=False) if c is rule else c for c in registry.clauses])
        later = tp.evaluate(clas(target_term=tp.Term(2027, "FALL")), bounded)
        self.assertEqual((later.status, later.reason), (tp.Status.ABSTAIN, tp.Reason.TEMPORAL_LIMIT))
        self.assertEqual(tp.evaluate(clas(), bounded).status, tp.Status.NOT_MET)


class TermAuthorityTests(unittest.TestCase):
    def test_expired_bounded_rule_cannot_answer_even_after_target_term(self):
        baseline = tp.default_registry()
        registry = tp.Registry(
            dataclasses.replace(clause, applies_onward=False) if clause.role == "UF_PHY2_TERM_RULE" else clause
            for clause in baseline.clauses
        )
        out = tp.evaluate(clas(target_term=tp.Term(2027, "FALL"), evaluation_date=date(2028, 1, 1),
                               observation_date=date(2028, 1, 1)), registry)
        self.assertEqual((out.status, out.reason, out.cited_clause_ids), (tp.Status.ABSTAIN, tp.Reason.TEMPORAL_LIMIT, ()))

    def test_entry_rule_is_never_authoritative_for_the_uf_application_check(self):
        baseline = tp.default_registry()
        registry = tp.Registry(
            dataclasses.replace(clause, term_kind=tp.TermKind.ENTRY) if clause.role == "UF_PHY2_TERM_RULE" else clause
            for clause in baseline.clauses
        )
        for lab in (tp.CourseStatus.COMPLETE, tp.CourseStatus.MISSING):
            with self.subTest(lab=lab):
                out = tp.evaluate(clas(question=tp.Question.SELECTED_PHYSICS_II_LAB,
                                       term_kind=tp.TermKind.ENTRY, physics_ii_lab=lab), registry)
                self.assertEqual((out.status, out.reason, out.cited_clause_ids),
                                 (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE, ()))

    def test_incomplete_or_mismatched_rule_metadata_does_not_control(self):
        baseline = tp.default_registry()
        for fact, role, changes in (
            (clas(), "UF_PHY2_TERM_RULE", {"from_term": None}),
            (clas(term_kind=tp.TermKind.UNKNOWN), "UF_PHY2_TERM_RULE", {"term_kind": tp.TermKind.UNKNOWN}),
            (irsc(), "PARTNER_TERM", {"from_term": None}),
            (irsc(), "PARTNER_TERM", {"term_kind": tp.TermKind.APPLICATION}),
        ):
            with self.subTest(role=role, changes=changes):
                registry = tp.Registry(dataclasses.replace(clause, **changes) if clause.role == role else clause
                                       for clause in baseline.clauses)
                out = tp.evaluate(fact, registry)
                self.assertEqual((out.status, out.reason, out.cited_clause_ids),
                                 (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE, ()))


class RegistryInputTests(unittest.TestCase):
    def rows(self):
        return json.loads((ROOT / "policy/florida-typed-clauses.json").read_text())["clauses"]

    def test_unrecognized_or_missing_keys_are_rejected(self):
        for mutate in (lambda r: r.update(effective_date="2025-10-20"), lambda r: r.update(publication_dat="2025-10-20"),
                       lambda r: r.pop("last_modified_date"), lambda r: r.pop("applies_onward")):
            row = dict(self.rows()[0])
            mutate(row)
            with self.assertRaises(ValueError):
                tp.Clause.from_json(row)

    def test_date_roles_are_declared_and_ordered(self):
        data = json.loads((ROOT / "policy/florida-typed-clauses.json").read_text())
        self.assertEqual(set(data["date_roles"]), {"publication_date", "last_modified_date", "source_observed_date", "pre_cutoff_artifact_sha256"})
        for row in data["clauses"]:
            if row["publication_date"] and row["last_modified_date"]:
                self.assertLessEqual(row["publication_date"], row["last_modified_date"])


class ContractTests(unittest.TestCase):
    def test_public_api_has_no_version_override_and_no_case_dispatch(self):
        self.assertEqual(list(inspect.signature(tp.evaluate).parameters), ["fact", "registry"])
        source = (ROOT / "typed_policy.py").read_text().lower()
        for forbidden in ("latest", "forced_version", "fl-blind", "ufcs", "irsc-0", "short_id"):
            self.assertNotIn(forbidden, source)

    def test_registry_file_has_no_invented_effective_date_field(self):
        rows = json.loads((ROOT / "policy/florida-typed-clauses.json").read_text())["clauses"]
        for row in rows:
            self.assertNotIn("effective_date", row)
            self.assertIn(row["event_kind"], {k.name for k in tp.EventKind})

    def test_fact_loader_is_strict(self):
        good = {"case_id": "x", "scope": "RESTRICTED_MAJOR", "subject": "uf-clas-cs", "modality": "RESIDENTIAL",
                "question": "MINIMUM_CRITERIA", "term_kind": "APPLICATION", "target_term": "Spring 2027",
                "question_as_of": "TARGET_TERM", "evaluation_date": "2026-12-06", "observation_date": "2026-12-06",
                "award": {"kind": "NONE", "status": "UNKNOWN", "award_month": None, "award_term": None},
                "physics_ii_lecture": "COMPLETE", "physics_ii_lab": "MISSING", "program_access": "UNKNOWN",
                "unmodeled_facts": {"overall_gpa": 3.7}, "source_snapshot_ids": []}
        self.assertEqual(tp.evaluate(tp.FactRecord.from_json(good)).status, tp.Status.NOT_MET)
        for bad in ({**good, "surprise": 1}, {**good, "scope": "RESTRICTED"}, {**good, "evaluation_date": "2026-12-6"},
                    {k: v for k, v in good.items() if k != "term_kind"}, {**good, "target_term": "2027"}):
            with self.assertRaises(ValueError):
                tp.FactRecord.from_json(bad)
        with self.assertRaises(ValueError):
            tp.load_facts('{"case_id": "a", "case_id": "b"}')

    def test_output_is_json_serializable_and_polarity_tagged(self):
        out = tp.evaluate(clas()).to_json()
        self.assertEqual(json.loads(json.dumps(out))["polarity"], "NEGATIVE")
        self.assertEqual(tp.evaluate(clas(modality=tp.Modality.ONLINE)).to_json()["polarity"], "ABSTAIN")


if __name__ == "__main__":
    unittest.main()
