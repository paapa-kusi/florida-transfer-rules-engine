import hashlib
import unittest
from dataclasses import replace

from copilot.course_eval import (
    Artifact, Benchmark, Course, CourseQuery, Method, Ranking, Scope,
    bm25, evaluate, make_retriever, preflight, rerank,
)


def fixture():
    artifacts = (Artifact("catalog", "https://example.invalid/catalog", "v1", "a" * 64,
                          "2025-12-01", "allowed", "https://example.invalid/rights"),)
    courses, queries = [], []
    for name, year, subject, split in (
        ("dev", "2023", "Mosaic clay", "dev"),
        ("hold-one", "2024", "Astral sextant", "holdout"),
        ("hold-two", "2024", "Copper foil", "holdout"),
        ("hold-none", "2024", "Bead weaving", "holdout"),
    ):
        source = "Fictional source " + split
        target = "Fictional target " + split
        sender = Course(name, "CAT2000", source, year, name, subject,
                        "Observe " + subject, None, "catalog")
        pool = tuple(Course(f"{name}-{i}", "LAB1001", target, year, f"{name}-{i}",
                            subject if i == 0 else f"Art sample {name} {i}",
                            f"Practice fictional method {name} {i}", "3", "catalog")
                     for i in range(6))
        courses.extend((sender, *pool))
        none = name == "hold-none"
        queries.append(CourseQuery(name, split, name, Scope(target, year, "Imaginary program"),
                                   tuple(row.course_id for row in pool),
                                   () if none else (pool[0].course_id,),
                                   "explicit-no-equivalent" if none else "reviewed-positive",
                                   "catalog", f"review {name}", "2025-12-06"))
    return Benchmark(artifacts, tuple(courses), tuple(queries), "fictional-test-only")


class CoursePreflightTests(unittest.TestCase):
    def test_freeze_and_source_gate(self):
        data = fixture()
        audit = preflight(data)
        self.assertEqual(len(audit.digest), hashlib.sha256().digest_size * 2)
        self.assertEqual(audit.digest, preflight(replace(data, courses=data.courses[::-1])).digest)
        self.assertEqual(audit.no_equivalent_count, 1)
        missing_description = replace(data.courses[0], description=" ")
        with self.assertRaisesRegex(ValueError, "incomplete course metadata"):
            preflight(replace(data, courses=(missing_description, *data.courses[1:])))
        with self.assertRaisesRegex(ValueError, "processing rights"):
            preflight(replace(data, artifacts=(replace(data.artifacts[0], processing_right="unknown"),)))
        with self.assertRaisesRegex(ValueError, "cutoff"):
            preflight(replace(data, artifacts=(replace(data.artifacts[0], available_on="2026-01-01"),)))

    def test_open_set_is_explicit_and_optional(self):
        data = fixture()
        with self.assertRaisesRegex(ValueError, "reviewed-positive"):
            preflight(replace(data, queries=(*data.queries[:-1], replace(data.queries[-1], label_kind="reviewed-positive"))))
        with self.assertRaisesRegex(ValueError, "positive holdout families"):
            preflight(replace(data, queries=(data.queries[0], data.queries[1], data.queries[-1])))
        audit = preflight(replace(data, queries=data.queries[:-1]))
        self.assertEqual(audit.no_equivalent_count, 0)

    def test_overlap_is_a_hard_failure(self):
        data = fixture()
        for field in ("institution", "catalog_year", "family"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                changed = replace(data.courses[7], **{field: getattr(data.courses[0], field)})
                preflight(replace(data, courses=(*data.courses[:7], changed, *data.courses[8:])))
        changed = replace(data.courses[7], title=data.courses[0].title, description=data.courses[0].description)
        with self.assertRaisesRegex(ValueError, "model text"):
            preflight(replace(data, courses=(*data.courses[:7], changed, *data.courses[8:])))


class CourseScoringTests(unittest.TestCase):
    def test_blind_rankings_and_open_set_metrics(self):
        def blind(query, candidates):
            self.assertNotRegex(query + " ".join(candidates), "CAT2000|LAB1001|Fictional target|review")
            lexical = bm25(query, candidates)
            if "Bead weaving" in query:
                return Ranking((), no_equivalent=True, no_equivalent_probability=.9)
            return Ranking(lexical.indices, no_equivalent=False, no_equivalent_probability=.1)

        data = fixture()
        q = replace(data.courses[7], description="CAT 2000 see LAB-1001. Observe Astral sextant")
        data = replace(data, courses=(*data.courses[:7], q, *data.courses[8:]))
        result = evaluate(data, (Method("bm25", bm25, "test"), Method("zero-shot", blind, "test")), draws=32, precision_target=.2)
        self.assertEqual(result["holdout_queries"], 3)
        self.assertEqual(result["methods"]["bm25"]["ranking"]["mrr"]["value"], 1)
        self.assertEqual(result["methods"]["bm25"]["open_set"]["status"], "missing_decisions")
        self.assertEqual(result["methods"]["zero-shot"]["open_set"]["no_equivalent_recall"], 1)
        calibration = result["methods"]["zero-shot"]["open_set"]["calibration"]
        self.assertEqual((calibration["auroc"], calibration["average_precision"]), (1, 1))
        self.assertAlmostEqual(calibration["ece_10"], .1)
        abstention = result["methods"]["zero-shot"]["abstention"]
        self.assertEqual(abstention["holdout"]["accepted"], 2)
        self.assertIsNone(result["methods"]["bm25"]["abstention"]["threshold"])
        self.assertEqual(result["methods"]["zero-shot"]["ranking"]["p_at_1"]["interval_95"], (1, 1))
        self.assertEqual(result["methods"]["zero-shot"]["delta_vs_bm25"]["r_at_5"]["value"], 0)
        latency = result["methods"]["zero-shot"]["latency_ms"]
        self.assertGreaterEqual(latency["p95"], latency["p50"])

    def test_pluggable_rankers_and_output_validation(self):
        class Encoder:
            def encode(self, texts):
                return ((1, 0) if "match" in text else (0, 1) for text in texts)

        for kind in ("embedding", "hybrid"):
            self.assertEqual(make_retriever(kind, Encoder())("match", ("other", "match")).indices, (1,))
        self.assertEqual(rerank(lambda q, c: Ranking((0, 1, 2)), lambda q, c: (0.2, 0.7), depth=2)
                         ("q", ("a", "b", "c")).indices, (1, 0, 2))
        with self.assertRaisesRegex(ValueError, "candidate indices"):
            evaluate(fixture(), (Method("invalid", lambda q, c: Ranking((0, 0)), "test"),), draws=2)
        with self.assertRaisesRegex(ValueError, "frozen digest"):
            evaluate(fixture(), (Method("bm25", bm25, "test"),), expected_digest="wrong", draws=2)


if __name__ == "__main__":
    unittest.main()
