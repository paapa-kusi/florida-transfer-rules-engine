import unittest
from datetime import date

from copilot.verification import verify_policy
from typed_policy import AsOf, FactRecord, Modality, Question, Registry, Scope, TermKind, parse_term


class VerificationTests(unittest.TestCase):
    def test_unmodeled_program_abstains_without_citations(self):
        fact = FactRecord(
            case_id="unmodeled",
            scope=Scope.RESTRICTED_MAJOR,
            subject="unmodeled program",
            modality=Modality.RESIDENTIAL,
            question=Question.REQUIRED_COURSE_CHECKLIST,
            term_kind=TermKind.APPLICATION,
            target_term=parse_term("Spring 2027"),
            question_as_of=AsOf.TARGET_TERM,
            evaluation_date=date(2026, 12, 6),
            observation_date=date(2026, 12, 6),
        )
        answer = verify_policy(fact, Registry(()))
        self.assertEqual(answer["status"], "abstain")
        self.assertEqual(answer["citations"], [])
        self.assertEqual(answer["reason"], "OUT_OF_SCOPE")

    def test_citations_bind_capture_used_by_cutoff_gate(self):
        from dataclasses import replace

        from test_typed_policy import clas
        from typed_policy import Artifact, default_registry

        base = default_registry()
        day = date(2026, 12, 5)
        archive = Artifact(b"Fictional cutoff capture", day)
        controls = [
            replace(
                clause, publication_date=day, last_modified_date=date(2026, 12, 6),
                pre_cutoff_artifact_sha256=archive.sha256,
            )
            for clause in base.clauses if clause.subject == "uf-clas-cs"
        ]
        registry = Registry(controls, checklists=base.checklists, artifacts=[archive])
        answer = verify_policy(clas(evaluation_date=day), registry)
        self.assertEqual(answer["status"], "verified")
        self.assertEqual({row["source_sha256"] for row in answer["citations"]}, {archive.sha256})
