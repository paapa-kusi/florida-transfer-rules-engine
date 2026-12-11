"""Unit tests for the version-staleness audit, parser, retriever, and deterministic verifier."""

from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_experiment as exp


class TestVersionStalenessHarness(unittest.TestCase):
    def test_parse_clause_version_open_and_closed(self):
        c_closed = {
            "id": "uf-clas:cs-fall-transition",
            "institution": "UF",
            "source_id": "uf-clas",
            "target_term": "fall-2026",
            "text": "During Fall 2026, CLAS Computer Science gives some flexibility...",
        }
        c_open = {
            "id": "uf-clas:cs-spring-requirement",
            "institution": "UF",
            "source_id": "uf-clas",
            "target_term": "spring-2027",
            "text": "Beginning Spring 2027, CLAS Computer Science requires PHY 2054 or PHY 2049.",
        }
        c_ed = {
            "id": "fsu-guide-2024:spring-deadline",
            "institution": "FSU",
            "source_id": "fsu-guide-2024",
            "target_term": None,
            "text": "The general spring transfer application deadline listed in FSU’s 2024–25 guide is October 1.",
        }
        c_undated = {
            "id": "uf-faq:quarter-hours",
            "institution": "UF",
            "source_id": "uf-faq",
            "target_term": None,
            "text": "UF equates 90 quarter hours with 60 semester hours.",
        }

        self.assertEqual(exp.parse_clause_version(c_closed).kind, "term_closed")
        self.assertEqual(exp.parse_clause_version(c_open).kind, "term_open_forward")
        self.assertEqual(exp.parse_clause_version(c_ed).edition, "2024-2025")
        self.assertEqual(exp.parse_clause_version(c_undated).kind, "undated")

    def test_parse_query_scope_and_relative_rejection(self):
        self.assertEqual(
            exp.parse_query_scope("For Spring 2027 UF CLAS Computer Science transfers, can Physics II wait?"),
            exp.QueryScope("UF", "term", "spring-2027"),
        )
        self.assertEqual(
            exp.parse_query_scope("Which spring transfer application deadline appeared in FSU’s 2024–25 guide?"),
            exp.QueryScope("FSU", "edition", "2024-2025"),
        )
        rel = exp.parse_query_scope("For next spring UF CLAS Computer Science transfers, can Physics II wait?")
        self.assertEqual(rel.kind, "relative_unresolved")
        self.assertEqual(rel.institution, "UF")

    def test_forward_interval_vs_exact_string(self):
        cv = exp.ClauseVersion("uf-clas:cs-spring-requirement", "UF", "uf-clas", "term_open_forward", "spring-2027", None)
        qs_summer = exp.QueryScope("UF", "term", "summer-2027")
        qs_pre = exp.QueryScope("UF", "term", "spring-2026")
        self.assertTrue(exp.clause_covers_query(cv, qs_summer, allow_forward_interval=True))
        self.assertFalse(exp.clause_covers_query(cv, qs_summer, allow_forward_interval=False))
        self.assertFalse(exp.clause_covers_query(cv, qs_pre, allow_forward_interval=True))

    def test_verifier_gates_wrong_version_and_relative_terms(self):
        cvs = {
            "uf-clas:cs-fall-transition": exp.ClauseVersion("uf-clas:cs-fall-transition", "UF", "uf-clas", "term_closed", "fall-2026", "fall-2026"),
            "uf-clas:cs-spring-requirement": exp.ClauseVersion("uf-clas:cs-spring-requirement", "UF", "uf-clas", "term_open_forward", "spring-2027", None),
        }
        # Wrong version cited for Spring 2027
        gated = exp.apply_version_verifier(
            "For Spring 2027 UF CLAS Computer Science transfers, can Physics II wait?",
            {"disposition": "answer", "answer": "Yes, flexibility applies.", "citations": ["uf-clas:cs-fall-transition"]},
            ["uf-clas:cs-fall-transition", "uf-clas:cs-spring-requirement"],
            cvs,
            allow_forward_interval=True,
        )
        self.assertEqual(gated["disposition"], "abstain")
        self.assertEqual(gated["gate_action"], "gated_wrong_version_citation")

        # Relative term rejected even with Spring 2027 citation
        gated_rel = exp.apply_version_verifier(
            "For next spring UF CLAS Computer Science transfers, can Physics II wait?",
            {"disposition": "answer", "answer": "No.", "citations": ["uf-clas:cs-spring-requirement"]},
            ["uf-clas:cs-spring-requirement"],
            cvs,
            allow_forward_interval=True,
        )
        self.assertEqual(gated_rel["disposition"], "abstain")
        self.assertEqual(gated_rel["gate_action"], "gated_relative_term")

        # Forward interval approved under interval verifier, rejected under exact verifier
        q_sum = "For Summer 2027 UF CLAS Computer Science transfers, can Physics II wait?"
        raw = {"disposition": "answer", "answer": "No, required before transfer.", "citations": ["uf-clas:cs-spring-requirement"]}
        ok = exp.apply_version_verifier(q_sum, raw, ["uf-clas:cs-spring-requirement"], cvs, allow_forward_interval=True)
        ex = exp.apply_version_verifier(q_sum, raw, ["uf-clas:cs-spring-requirement"], cvs, allow_forward_interval=False)
        self.assertEqual(ok["disposition"], "answer")
        self.assertEqual(ok["gate_action"], "approved")
        self.assertEqual(ex["disposition"], "abstain")
        self.assertEqual(ex["gate_action"], "gated_wrong_version_citation")

    def test_saved_artifacts_consistent(self):
        import json
        audit = json.loads((HERE / "audit_0_25.json").read_text())
        self.assertEqual(audit["evaluated_count"], 25)
        self.assertEqual(audit["qualified_metrics"]["wrong_version_affirmatives"], 0)
        self.assertEqual(audit["latest_only_metrics"]["wrong_version_affirmatives"], 6)
        self.assertEqual(audit["in_sample_regression_overlap"], 13)
        self.assertEqual(audit["skipped_ids"], ["p18", "p25", "p26", "p27", "p28"])

        results = json.loads((HERE / "results.json").read_text())
        grades = json.loads((HERE / "grades.json").read_text())
        self.assertEqual(len(results["retrieval"]["cases"]), 26)
        for model in ("qwen2.5:7b", "llama3.1:8b"):
            self.assertEqual(len(results["models"][model]["records"]), 26)
            s_all = grades["models"][model]["summary"]["ALL_26"]
            self.assertEqual(s_all["version_interval_hybrid_plus_verifier_interval"]["substantive_wva"], 0)
        self.assertEqual(
            grades["models"]["llama3.1:8b"]["summary"]["ALL_26"]["unscoped_hybrid"]["substantive_wva"], 8
        )
        self.assertEqual(
            grades["models"]["llama3.1:8b"]["summary"]["ALL_26"]["version_interval_hybrid"]["substantive_wva"], 2
        )


if __name__ == "__main__":
    unittest.main()
