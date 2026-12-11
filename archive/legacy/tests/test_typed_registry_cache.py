"""Registry reuse, historical-artifact authentication and checklist citation quality for the typed evaluator.

Every fact and registry here is a synthetic DEVELOPMENT fixture. Nothing reads a frozen packet, prediction or label,
and nothing here is a fresh measurement.
"""
import dataclasses
import importlib.util
import itertools
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import typed_policy as tp

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "923dbf9d6e7f7806417b879b05b7a2f72a4f0977"
EVAL = date(2026, 12, 6)
LIST_ONLY, TERM_RULE = "UF-CLAS-CS-PREREQ-AND-LAB", "UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE"
TRACK_A = ("MAC2311", "MAC2312", "MAC2313", "PHY2053", "PHY2053L", "PHY2054", "PHY2054L")
C = tp.CourseStatus


def clas(done=TRACK_A, **statuses):
    changes = statuses.pop("changes", {})
    course_statuses = {code: C.COMPLETE for code in done}
    course_statuses.update({code: C[name] for code, name in statuses.items()})
    base = dict(
        case_id="synthetic-clas", scope=tp.Scope.RESTRICTED_MAJOR, subject="uf-clas-cs",
        modality=tp.Modality.RESIDENTIAL, question=tp.Question.REQUIRED_COURSE_CHECKLIST,
        term_kind=tp.TermKind.APPLICATION, target_term=tp.Term(2027, "SPRING"),
        question_as_of=tp.AsOf.TARGET_TERM, evaluation_date=EVAL, observation_date=EVAL, course_statuses=course_statuses)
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


def registry_text():
    return (ROOT / "policy/florida-typed-clauses.json").read_text()


class RegistryFileFixture(unittest.TestCase):
    """Points REGISTRY_PATH at a private copy and clears the shared cache around each test."""
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "registry.json"
        self.path.write_text(registry_text())
        patcher = mock.patch.object(tp, "REGISTRY_PATH", self.path)
        patcher.start()
        self.addCleanup(patcher.stop)
        with tp._cache_lock:
            tp._cache.clear()
        self.addCleanup(tp._cache.clear)


class RegistryReuseTests(RegistryFileFixture):
    def counted(self):
        calls = []
        real = tp._parse_registry
        patcher = mock.patch.object(tp, "_parse_registry", side_effect=lambda raw: calls.append(1) or real(raw))
        patcher.start()
        self.addCleanup(patcher.stop)
        return calls

    def test_repeated_default_loads_parse_once(self):
        calls = self.counted()
        for _ in range(50):
            tp.evaluate(irsc())
        self.assertEqual(len(calls), 1)

    def test_content_change_with_same_size_and_time_is_never_stale(self):
        first = tp.default_registry()
        stat = self.path.stat()
        text = registry_text()
        self.assertIn("irsc->ucf", text)
        changed = text.replace("irsc->ucf", "irsd->ucf")  # same byte count
        self.assertEqual(len(changed.encode()), len(text.encode()))
        self.path.write_text(changed)
        os.utime(self.path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        after = self.path.stat()
        self.assertEqual((after.st_size, after.st_mtime_ns), (stat.st_size, stat.st_mtime_ns))
        second = tp.default_registry()
        self.assertTrue(first.knows(tp.Scope.INSTITUTION_PARTNER, "irsc->ucf"))
        self.assertFalse(second.knows(tp.Scope.INSTITUTION_PARTNER, "irsc->ucf"))
        self.assertTrue(second.knows(tp.Scope.INSTITUTION_PARTNER, "irsd->ucf"))
        self.assertEqual(tp.evaluate(irsc()).reason, tp.Reason.OUT_OF_SCOPE)

    def test_malformed_after_valid_raises_and_never_serves_the_old_registry(self):
        tp.default_registry()
        stat = self.path.stat()
        for broken in (b"{", registry_text().replace('"clauses"', '"clauses"', 1).encode()[:-5], b"\xff\xfe\x00"):
            self.path.write_bytes(broken)
            os.utime(self.path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
            with self.assertRaises(ValueError):
                tp.default_registry()
            with self.assertRaises(ValueError):
                tp.evaluate(irsc())
        self.path.write_text(registry_text())
        self.assertEqual(tp.evaluate(irsc()).status, tp.Status.PRELAUNCH_NOT_AVAILABLE)

    def test_duplicate_keys_and_invalid_clauses_are_rejected_after_a_valid_load(self):
        tp.default_registry()
        self.path.write_text(registry_text().replace('"registry_id"', '"registry_id": "x", "registry_id"', 1))
        with self.assertRaises(ValueError):
            tp.default_registry()
        data = json.loads(registry_text())
        data["clauses"][0]["role"] = "PROPOSAL"  # authority does not match the role
        self.path.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            tp.default_registry()

    def test_files_larger_than_one_read_chunk_and_empty_files_are_handled(self):
        self.path.write_text(registry_text() + " " * (3 << 16))  # trailing JSON whitespace spans several 64 KiB reads
        self.assertEqual(len(tp.default_registry().clauses), 9)
        self.assertEqual(len(tp._read_bytes(self.path)), len(registry_text().encode()) + (3 << 16))
        self.path.write_bytes(b"")
        with self.assertRaises(ValueError):
            tp.default_registry()
        self.path.unlink()
        with self.assertRaises(FileNotFoundError):
            tp.default_registry()

    def test_a_concurrent_miss_for_the_same_bytes_refreshes_that_entry_as_most_recent(self):
        raw = tp._read_bytes(self.path)
        real = tp._parse_registry

        def racing(data):
            parsed = real(data)
            with tp._cache_lock:  # another thread stores the same bytes first, then eight other registries follow
                tp._cache[data] = parsed
                for index in range(tp._CACHE_SIZE - 1):
                    tp._cache[b"other-%d" % index] = parsed
            return parsed

        with mock.patch.object(tp, "_parse_registry", side_effect=racing):
            first = tp.default_registry()
        self.assertEqual(list(tp._cache)[-1], raw)
        self.assertEqual(len(tp._cache), tp._CACHE_SIZE)
        self.assertEqual(first.clauses, tp.default_registry().clauses)

    def test_a_failed_load_stores_nothing(self):
        self.path.write_text("{")
        for _ in range(3):
            with self.assertRaises(ValueError):
                tp.default_registry()
        self.assertEqual(len(tp._cache), 0)

    def test_caller_cannot_poison_the_cache(self):
        victim = tp.default_registry()
        victim.clauses = ()
        victim.checklists = ()
        victim._artifacts = {}
        with self.assertRaises(dataclasses.FrozenInstanceError):
            victim_clause = tp.default_registry().clauses[0]
            victim_clause.summary = "poison"
        self.assertEqual(tp.evaluate(irsc()).status, tp.Status.PRELAUNCH_NOT_AVAILABLE)
        fresh = tp.default_registry()
        self.assertEqual(len(fresh.clauses), 9)
        self.assertIsInstance(fresh.clauses, tuple)
        self.assertIsNot(fresh, tp.default_registry())
        with self.assertRaises(TypeError):
            fresh._artifacts["x"] = None

    def test_explicit_registry_is_isolated_from_the_default_cache(self):
        tp.default_registry()
        base = tp.default_registry()
        explicit = tp.Registry([c for c in base.clauses if c.role != "PARTNER_TERM"], checklists=base.checklists)
        self.assertEqual(tp.evaluate(irsc(), explicit).reason, tp.Reason.INSUFFICIENT_EVIDENCE)
        self.assertEqual(tp.evaluate(irsc()).status, tp.Status.PRELAUNCH_NOT_AVAILABLE)
        self.assertEqual(tp.evaluate(irsc(), tp.Registry([])).reason, tp.Reason.OUT_OF_SCOPE)
        self.assertEqual(tp.evaluate(irsc()).status, tp.Status.PRELAUNCH_NOT_AVAILABLE)
        self.assertEqual(len(tp._cache), 1)

    def test_the_cache_is_bounded_and_keeps_the_latest_content(self):
        base = json.loads(registry_text())
        for index in range(tp._CACHE_SIZE * 3):
            base["label"] = f"variant {index}"
            self.path.write_text(json.dumps(base))
            tp.default_registry()
        self.assertEqual(len(tp._cache), tp._CACHE_SIZE)
        calls = self.counted()
        tp.default_registry()
        self.assertEqual(calls, [])

    def test_threads_never_see_a_mix_of_two_registries(self):
        original = registry_text()
        variant = original.replace("irsc->ucf", "irsd->ucf")
        other = Path(self.directory.name) / "other.json"
        failures, stop = [], threading.Event()

        def writer():
            for index in itertools.count():
                other.write_text(variant if index % 2 else original)
                os.replace(other, self.path)  # atomic: readers see one whole file
                if stop.is_set():
                    return

        def reader():
            try:
                for _ in range(300):
                    registry = tp.default_registry()
                    known = (registry.knows(tp.Scope.INSTITUTION_PARTNER, "irsc->ucf"),
                             registry.knows(tp.Scope.INSTITUTION_PARTNER, "irsd->ucf"))
                    if known not in ((True, False), (False, True)):
                        failures.append(known)
            except Exception as error:  # noqa: BLE001 - any error is a failure here
                failures.append(repr(error))

        threads = [threading.Thread(target=reader) for _ in range(6)]
        write = threading.Thread(target=writer)
        write.start()
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        stop.set()
        write.join()
        self.assertEqual(failures, [])
        self.assertLessEqual(len(tp._cache), tp._CACHE_SIZE)


class HistoricalArtifactTests(unittest.TestCase):
    """A digest written on a clause is a claim, not authority. Only held bytes with a capture date can be."""
    def setUp(self):
        self.base = tp.default_registry()
        self.partner = next(c for c in self.base.clauses if c.role == "PARTNER_TERM")  # published 10-20, modified 10-21
        self.capture = tp.Artifact(b"SYNTHETIC capture bytes", date(2025, 10, 20))

    def evaluate(self, digest, artifacts=(), evaluation=date(2025, 10, 20)):
        clause = dataclasses.replace(self.partner, pre_cutoff_artifact_sha256=digest)
        registry = tp.Registry([clause if c is self.partner else c for c in self.base.clauses], artifacts=artifacts)
        return tp.evaluate(irsc(evaluation_date=evaluation, observation_date=evaluation), registry)

    def assert_blocked(self, out):
        self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.ABSTAIN, ()))
        self.assertIn("SOURCE_MODIFIED_AFTER_CUTOFF", out.qualifiers)

    def test_no_production_row_has_a_digest_and_none_has_bytes(self):
        self.assertTrue(all(c.pre_cutoff_artifact_sha256 is None for c in self.base.clauses))
        self.assertEqual(dict(self.base._artifacts), {})

    def test_a_supplied_digest_without_bytes_is_not_authority(self):
        for digest in (self.capture.sha256, "a" * 64, "abc", "A" * 64, "g" * 64, "", 7, b"x" * 64):
            self.assert_blocked(self.evaluate(digest))

    def test_verified_bytes_override(self):
        out = self.evaluate(self.capture.sha256, [self.capture])
        self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.PRELAUNCH_NOT_AVAILABLE, ("UCF-DC-LAUNCH-FALL2025",)))

    def test_bytes_that_do_not_hash_to_the_digest_do_not_count(self):
        forged = tp.Artifact(b"different bytes", date(2025, 10, 20))
        self.assert_blocked(self.evaluate(self.capture.sha256, [forged]))

    def test_capture_must_not_follow_the_cutoff_and_must_not_precede_publication(self):
        self.assertEqual(self.partner.publication_date, date(2025, 10, 20))
        late = tp.Artifact(b"SYNTHETIC capture bytes", date(2025, 10, 21))
        self.assert_blocked(self.evaluate(late.sha256, [late]))
        early = tp.Artifact(b"SYNTHETIC capture bytes", date(2025, 10, 19))
        self.assert_blocked(self.evaluate(early.sha256, [early]))
        exact = self.evaluate(self.capture.sha256, [self.capture], evaluation=date(2025, 10, 20))
        self.assertEqual(exact.status, tp.Status.PRELAUNCH_NOT_AVAILABLE)

    def test_an_artifact_is_not_global_and_conflicting_dates_are_rejected(self):
        other = dataclasses.replace(self.partner, clause_id="SYNTHETIC-OTHER", pre_cutoff_artifact_sha256=None)
        registry = tp.Registry([other], artifacts=[self.capture])
        self.assertIsNone(registry.verified_artifact(other, date(2026, 1, 1)))
        with self.assertRaises(ValueError):
            tp.Registry([], artifacts=[self.capture, tp.Artifact(self.capture.content, date(2025, 10, 19))])
        with self.assertRaises(ValueError):
            tp.Registry([], artifacts=["not an artifact"])
        for bad in ((b"", date(2025, 1, 1)), ("text", date(2025, 1, 1)), (b"x", "2025-01-01")):
            with self.assertRaises(ValueError):
                tp.Artifact(*bad)

    def test_the_default_registry_never_inherits_an_injected_artifact(self):
        self.evaluate(self.capture.sha256, [self.capture])
        self.assertEqual(dict(tp.default_registry()._artifacts), {})


class ChecklistCitationTests(unittest.TestCase):
    def test_a_course_list_shortfall_cites_only_the_course_list(self):
        for statuses in ({"MAC2311": "MISSING"}, {"MAC2313": "MISSING"}, {"PHY2053": "MISSING", "PHY2048L": "MISSING"}):
            out = tp.evaluate(clas(TRACK_A[:0] + tuple(c for c in TRACK_A if c not in statuses), **statuses))
            self.assertEqual((out.status, out.cited_clause_ids, out.context_clause_ids), (tp.Status.NOT_MET, (LIST_ONLY,), (TERM_RULE,)), statuses)
            self.assertIn(("UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE", "STANDING_PAGE"), out.context_authority)

    def test_physics_ii_negative_and_every_positive_still_cite_both(self):
        out = tp.evaluate(clas(TRACK_A[:5], PHY2054L="MISSING", PHY2049="MISSING", PHY2049L="MISSING"))
        self.assertEqual((out.status, out.cited_clause_ids, out.context_clause_ids), (tp.Status.NOT_MET, (TERM_RULE, LIST_ONLY), ()))
        self.assertIn("UNMET:PHYSICS_II", out.qualifiers)
        met = tp.evaluate(clas())
        self.assertEqual((met.status, met.cited_clause_ids, met.context_clause_ids), (tp.Status.MET, (TERM_RULE, LIST_ONLY), ()))

    def test_when_both_are_independently_missing_the_course_list_alone_is_sufficient(self):
        done = TRACK_A[:2] + TRACK_A[3:5]
        out = tp.evaluate(clas(done, MAC2313="MISSING", PHY2054L="MISSING", PHY2049="MISSING", PHY2049L="MISSING"))
        self.assertEqual((out.status, out.cited_clause_ids, out.context_clause_ids), (tp.Status.NOT_MET, (LIST_ONLY,), (TERM_RULE,)))
        self.assertIn("UNMET:MAC2313", out.qualifiers)
        self.assertIn("UNMET:PHYSICS_II", out.qualifiers)  # the second shortfall is still reported, not dropped
        self.assertIn("course list alone", out.explanation)
        # Sufficiency is demonstrable: the same record without the Physics II shortfall is the same negative.
        alone = tp.evaluate(clas(done + ("PHY2054", "PHY2054L"), MAC2313="MISSING"))
        self.assertEqual((alone.status, alone.cited_clause_ids), (out.status, out.cited_clause_ids))

    def test_unregistered_list_only_metadata_fails_closed_to_both_clauses(self):
        base = tp.default_registry()
        bare = tp.Registry(base.clauses, checklists=[dataclasses.replace(c, list_only_requirements=()) for c in base.checklists])
        out = tp.evaluate(clas(TRACK_A[:2] + TRACK_A[3:], MAC2313="MISSING"), bare)
        self.assertEqual((out.status, out.cited_clause_ids, out.context_clause_ids), (tp.Status.NOT_MET, (TERM_RULE, LIST_ONLY), ()))

    def test_alternatives_not_known_complete_never_produce_a_negative(self):
        base = tp.default_registry()
        partial = tp.Registry(base.clauses, checklists=[
            dataclasses.replace(c, incomplete_alternatives=("PHYSICS_II",)) for c in base.checklists])
        ruled = clas(TRACK_A[:5], PHY2054L="MISSING", PHY2049="MISSING")
        out = tp.evaluate(ruled, partial)
        self.assertEqual((out.status, out.reason, out.cited_clause_ids), (tp.Status.ABSTAIN, tp.Reason.INSUFFICIENT_EVIDENCE, ()))
        self.assertIn("ALTERNATIVES_NOT_KNOWN_COMPLETE", out.qualifiers)
        self.assertEqual(tp.evaluate(ruled).status, tp.Status.NOT_MET)
        self.assertEqual(tp.evaluate(clas(), partial).status, tp.Status.MET)  # a wholly complete listed alternative still satisfies
        other = tp.evaluate(clas(TRACK_A[:2] + TRACK_A[3:], MAC2313="MISSING"), partial)
        self.assertEqual((other.status, other.cited_clause_ids), (tp.Status.NOT_MET, (LIST_ONLY,)))

    def test_directly_built_checklists_cannot_read_as_vacuously_decided(self):
        row = tp.default_registry().checklists[0]
        for bad in ({"requirements": ()}, {"requirements": (("A", ()),)}, {"requirements": (("A", ((),)),)},
                    {"requirements": (("A", (("MAC2311",),)), ("A", (("MAC2312",),)))},
                    {"requirements": (("A", (("MAC2311", "MAC2311"),)),)}, {"requirements": (("A", (("mac2311",),)),)},
                    {"requirements": (("A", [("MAC2311",)]),)}, {"list_only_requirements": ("NOPE",)},
                    {"incomplete_alternatives": ("PHYSICS_I", "PHYSICS_I")}, {"list_only_requirements": ["PHYSICS_I"]}):
            with self.assertRaises(ValueError, msg=bad):
                dataclasses.replace(row, **bad)

    def test_direct_construction_enforces_types_and_immutability(self):
        row = tp.default_registry().checklists[0]
        for bad in ({"list_complete": "yes"}, {"list_complete": 1}, {"list_complete": None}, {"requirements": list(row.requirements)},
                    {"requirements": ["MAC2311"]}, {"requirements": (("A", (["MAC2311"],)),)}, {"requirements": (["A", (("MAC2311",),)],)},
                    {"requirements": (("A", (("MAC2311",),)), "B")}, {"scope": "RESTRICTED_MAJOR"}, {"subject": ""}, {"checklist_id": None},
                    {"course_list_clause_id": 3}, {"source_span": None}, {"list_only_requirements": ["PHYSICS_I"]}):
            with self.assertRaises(ValueError, msg=bad):
                dataclasses.replace(row, **bad)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            row.list_complete = False

    def test_json_metadata_is_validated(self):
        row = json.loads(registry_text())["checklists"][0]
        self.assertEqual(tp.Checklist.from_json(row).list_only_requirements, ("MAC2311", "MAC2312", "MAC2313", "PHYSICS_I"))
        for key, value in (("list_only_requirements", "MAC2311"), ("list_only_requirements", ["NOPE"]), ("incomplete_alternatives", [3])):
            with self.assertRaises(ValueError):
                tp.Checklist.from_json({**row, key: value})
        bad = json.loads(json.dumps(row))
        bad["requirements"][3]["alternatives"] = "PHY2053"
        with self.assertRaises(ValueError):
            tp.Checklist.from_json(bad)


class ListOnlyContextQualifierTests(unittest.TestCase):
    """On a list-only NOT_MET the term clause is context. Its notes must not read as the controlling clause's."""
    def undated(self, **changes):
        base = tp.default_registry()
        rule = next(c for c in base.clauses if c.clause_id == TERM_RULE)
        flagged = dataclasses.replace(rule, tense=tp.Tense.PRESENT_TENSE, publication_date=None)
        course = next(c for c in base.clauses if c.clause_id == LIST_ONLY)
        return tp.Registry([flagged if c is rule else dataclasses.replace(course, publication_date=date(2026, 12, 1)) if c is course else c
                            for c in base.clauses], checklists=base.checklists)

    def test_term_clause_notes_are_prefixed_as_context_and_never_unprefixed(self):
        registry = self.undated()
        out = tp.evaluate(clas(TRACK_A[:2] + TRACK_A[3:], MAC2313="MISSING"), registry)
        self.assertEqual((out.status, out.cited_clause_ids, out.context_clause_ids), (tp.Status.NOT_MET, (LIST_ONLY,), (TERM_RULE,)))
        for note in ("PUBLICATION_DATE_UNKNOWN", "PRESENT_TENSE_SOURCE", "APPLICATION_TERM_RULE"):
            self.assertNotIn(note, out.qualifiers)
            self.assertIn(f"CONTEXT:{TERM_RULE}:{note}", out.qualifiers)
        # The same notes on the course list itself remain controlling and unprefixed.
        base = tp.default_registry()
        course = next(c for c in base.clauses if c.clause_id == LIST_ONLY)
        flagged = dataclasses.replace(course, tense=tp.Tense.PRESENT_TENSE)
        controlling = tp.evaluate(clas(TRACK_A[:2] + TRACK_A[3:], MAC2313="MISSING"), tp.Registry(
            [flagged if c is course else c for c in base.clauses], checklists=base.checklists))
        self.assertIn("PRESENT_TENSE_SOURCE", controlling.qualifiers)
        self.assertNotIn(f"CONTEXT:{LIST_ONLY}:PRESENT_TENSE_SOURCE", controlling.qualifiers)

    def test_future_term_note_belongs_to_the_term_clause_and_both_clause_outputs_are_unchanged(self):
        out = tp.evaluate(clas(TRACK_A[:2] + TRACK_A[3:], MAC2313="MISSING", changes={"target_term": tp.Term(2028, "FALL")}))
        self.assertNotIn("FUTURE_TERM_ONWARD_RULE_AS_OBSERVED", out.qualifiers)
        self.assertIn(f"CONTEXT:{TERM_RULE}:FUTURE_TERM_ONWARD_RULE_AS_OBSERVED", out.qualifiers)
        both = tp.evaluate(clas(TRACK_A[:5], PHY2054L="MISSING", PHY2049="MISSING", changes={"target_term": tp.Term(2028, "FALL")}))
        self.assertEqual(both.cited_clause_ids, (TERM_RULE, LIST_ONLY))
        self.assertIn("APPLICATION_TERM_RULE", both.qualifiers)
        self.assertIn("FUTURE_TERM_ONWARD_RULE_AS_OBSERVED", both.qualifiers)
        self.assertFalse([q for q in both.qualifiers if q.startswith("CONTEXT:")])


class DuplicateContextTests(unittest.TestCase):
    def test_activation_date_unknown_lists_the_partner_clause_once(self):
        out = tp.evaluate(irsc(target_term=tp.Term(2025, "FALL")))
        self.assertEqual(out.reason, tp.Reason.INSUFFICIENT_EVIDENCE)
        self.assertIn("ACTIVATION_DATE_UNKNOWN", out.qualifiers)
        self.assertEqual(out.context_clause_ids.count("UCF-DC-LAUNCH-FALL2025"), 1)
        self.assertEqual(len(out.context_clause_ids), len(set(out.context_clause_ids)))
        self.assertEqual(len(out.context_authority), len(set(i for i, _ in out.context_authority)))

    def test_no_output_repeats_a_context_clause_or_a_qualifier(self):
        for fact in (irsc(target_term=tp.Term(2025, "FALL"), evaluation_date=date(2025, 10, 21), observation_date=EVAL),
                     irsc(target_term=tp.Term(2025, "FALL")), irsc(), clas(), clas(MAC2313="MISSING")):
            out = tp.evaluate(fact)
            self.assertEqual(len(out.context_clause_ids), len(set(out.context_clause_ids)))
            self.assertEqual(len(out.qualifiers), len(set(out.qualifiers)))
            self.assertFalse(set(out.context_clause_ids) & set(out.cited_clause_ids))

    def test_a_clause_handed_to_out_as_both_cited_and_context_stays_cited_only(self):
        registry = tp.default_registry()
        run = tp._Run(clas(), registry)
        rule = registry.find(tp.Scope.RESTRICTED_MAJOR, "uf-clas-cs", "UF_PHY2_TERM_RULE")[0]
        out = run.out(tp.Status.NOT_MET, cited=(rule.clause_id,), context=[rule, rule])
        self.assertEqual((out.cited_clause_ids, out.context_clause_ids), ((rule.clause_id,), ()))


def load_baseline():
    directory = Path(tempfile.mkdtemp(prefix="typed-baseline-"))
    (directory / "policy").mkdir()
    for name in ("typed_policy.py", "policy/florida-typed-clauses.json"):
        blob = subprocess.run(["git", "show", f"{BASELINE}:{name}"], capture_output=True, check=True, cwd=ROOT).stdout
        (directory / name).write_bytes(blob)
    spec = importlib.util.spec_from_file_location("typed_policy_baseline", directory / "typed_policy.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def synthetic_rows():
    """A deterministic grid of synthetic fact rows. Written for this test; not a frozen or held-out set."""
    awards = [{"kind": "NONE", "status": "UNKNOWN", "award_month": None, "award_term": None},
              {"kind": "AA", "status": "AWARDED", "award_month": "2025-05", "award_term": None},
              {"kind": "AS_ARTICULATED", "status": "PLANNED", "award_month": None, "award_term": "Fall 2028"}]
    rows = []
    for term, evaluation, cutoff, kind, modality in itertools.product(
            ("Fall 2025", "Spring 2027"), ("2025-10-19", "2025-10-21", "2026-12-06"),
            (None, "2025-10-20"), ("APPLICATION", "ENTRY"), ("RESIDENTIAL",)):
        common = {"target_term": term, "term_kind": kind, "evaluation_date": evaluation, "observation_date": "2026-12-06",
                  "question_as_of": "TARGET_TERM", "unmodeled_facts": {}, "source_snapshot_ids": [],
                  "physics_ii_lecture": "COMPLETE", "physics_ii_lab": "MISSING", "program_access": "UNKNOWN"}
        if cutoff:
            common["evidence_cutoff_date"] = cutoff
        for question in ("MINIMUM_CRITERIA", "SELECTED_PHYSICS_II_LAB"):
            rows.append({**common, "case_id": f"g{len(rows)}", "scope": "RESTRICTED_MAJOR", "subject": "uf-clas-cs",
                         "modality": modality, "question": question, "award": awards[0]})
        for question, award, access, as_of in itertools.product(
                ("PARTNER_ROUTE", "CREDENTIAL_QUALIFIES", "LIMITED_ACCESS_ADMISSION"), awards[:2], ("LIMITED_ACCESS", "UNKNOWN"),
                ("TARGET_TERM", "OBSERVATION_DATE")):
            rows.append({**common, "case_id": f"g{len(rows)}", "scope": "INSTITUTION_PARTNER", "subject": "irsc->ucf",
                         "modality": "NOT_APPLICABLE", "question": question, "award": award, "program_access": access,
                         "question_as_of": as_of})
    return rows


class DifferentialAgainstBaselineTests(unittest.TestCase):
    """Every row that does not use the checklist must be byte-identical to the pinned baseline evaluator except for
    the one intended context dedupe. Both are run on the same synthetic grid and the dev facts."""
    @classmethod
    def setUpClass(cls):
        try:
            cls.old = load_baseline()
        except subprocess.CalledProcessError:
            raise unittest.SkipTest("baseline commit is not available in this checkout")

    def rows(self):
        dev = json.loads((ROOT / "docs/typed-fact-records-dev-2026-12-06.json").read_text())["facts"]
        return dev + synthetic_rows()

    def test_decisions_and_citations_are_unchanged_and_json_differs_only_by_deduplication(self):
        differing = []
        rows = self.rows()
        self.assertGreater(len(rows), 500)
        for row in rows:
            old = self.old.evaluate(self.old.FactRecord.from_json(row)).to_json()
            new = tp.evaluate(tp.FactRecord.from_json(row)).to_json()
            if old == new:
                continue
            differing.append(row["case_id"])
            self.assertEqual({k for k in old if old[k] != new[k]} - {"qualifiers", "context_clause_ids", "context_authority"}, set(), row["case_id"])
            self.assertEqual(list(dict.fromkeys(old["qualifiers"])), new["qualifiers"], row["case_id"])
            self.assertEqual(sorted(set(old["context_clause_ids"])), new["context_clause_ids"], row["case_id"])
            self.assertEqual(sorted(set(old["context_authority"].items())), sorted(new["context_authority"].items()), row["case_id"])
        self.assertTrue(differing, "the grid must exercise the duplicated-qualifier path")

    def test_checklist_citations_follow_an_independent_oracle_on_every_status_combination(self):
        """The baseline cites both clauses on every checklist NOT_MET by design, so the oracle for the new rule is written out here: a
        requirement is ruled out when every alternative has a MISSING course, and the course list alone controls
        whenever a ruled-out requirement is not Physics II."""
        statuses = ("COMPLETE", "MISSING", "UNKNOWN")
        requirements = {"MAC2311": [("MAC2311",)], "PHYSICS_I": [("PHY2053", "PHY2053L"), ("PHY2048", "PHY2048L")],
                        "PHYSICS_II": [("PHY2054", "PHY2054L"), ("PHY2049", "PHY2049L")]}
        codes = sorted({c for alts in requirements.values() for alt in alts for c in alt})
        seen = set()
        for combo in itertools.product(statuses, repeat=len(codes)):
            have = dict(zip(codes, combo))
            ruled = {n for n, alts in requirements.items() if all(any(have[c] == "MISSING" for c in alt) for alt in alts)}
            row = {"case_id": "c", "scope": "RESTRICTED_MAJOR", "subject": "uf-clas-cs", "modality": "RESIDENTIAL",
                   "question": "REQUIRED_COURSE_CHECKLIST", "term_kind": "APPLICATION", "target_term": "Spring 2027",
                   "question_as_of": "TARGET_TERM", "evaluation_date": "2026-12-06", "observation_date": "2026-12-06",
                   "award": {"kind": "NONE", "status": "UNKNOWN", "award_month": None, "award_term": None},
                   "physics_ii_lecture": "UNKNOWN", "physics_ii_lab": "UNKNOWN", "program_access": "UNKNOWN",
                   "unmodeled_facts": {}, "source_snapshot_ids": [], "course_statuses": {
                       **{c: s for c, s in have.items()}, "MAC2312": "COMPLETE", "MAC2313": "COMPLETE"}}
            out = tp.evaluate(tp.FactRecord.from_json(row))
            if ruled:
                want = (LIST_ONLY,) if ruled - {"PHYSICS_II"} else (TERM_RULE, LIST_ONLY)
                self.assertEqual((out.status, out.cited_clause_ids), (tp.Status.NOT_MET, want), combo)
                self.assertEqual(out.context_clause_ids, (TERM_RULE,) if want == (LIST_ONLY,) else ())
                seen.add(want)
            else:
                self.assertNotEqual(out.status, tp.Status.NOT_MET, combo)
        self.assertEqual(seen, {(LIST_ONLY,), (TERM_RULE, LIST_ONLY)})


if __name__ == "__main__":
    unittest.main()
