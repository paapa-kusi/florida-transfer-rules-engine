"""Synthetic regressions for exact cutoff authority and malformed local input."""

from dataclasses import replace
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import prediction_bridge as bridge
import score_release
import score_typed
import typed_policy as tp
from test_dev_adapter import BODY, SPAN, packet
from test_prediction_bridge import fixture_engines
from test_typed_cutoff_checklist import clas, irsc, swap


class DefensiveInputs(unittest.TestCase):
    def test_pinned_pair_preserves_later_capture_diagnostics_without_assessing_safety(self):
        candidate, baseline = fixture_engines()
        registry = json.loads(bridge.git_blob(bridge.CANDIDATE, bridge.REGISTRY))
        clause = next(row for row in registry["clauses"] if row["role"] == "PARTNER_TERM")
        digest = candidate.digest
        clause.update(source_sha256=digest(BODY), publication_date="2025-10-20", last_modified_date=None,
                      source_observed_date="2026-12-06")
        native = candidate.tp.Clause.from_json(clause)
        review = candidate.ClaimSpans(candidate.clause_fingerprint(native), "Synthetic section",
                                      ((3, 3 + len(SPAN), digest(SPAN)),))
        source = dict(source_id=native.source_id, url=native.source_url, sha256=digest(BODY), bytes=len(BODY),
                      http_status=200, is_official_source=True, section=review.section, source_origin="official_verified",
                      publication_date="2025-10-20", last_modified_date=None, source_observed_date="2026-12-06")
        raw = packet(sources=[source], changes=dict(question="PARTNER_ROUTE", question_as_of="TARGET_TERM",
                     target_term="Spring 2025", source_tags=[native.source_id], evidence_cutoff_date="2025-10-21"))
        registry_raw = bridge.canonical(registry)
        predictions, receipt = bridge._build(raw, digest(raw), {native.source_id: BODY}, registry_raw, registry_raw,
                                              candidate, baseline, {native.clause_id: review})
        row = receipt["rows"][0]
        self.assertIsNone(row["baseline_output"])
        self.assertEqual(row["baseline_skip_reason"], "SHARED_EXACT_AUTHORITY_UNAVAILABLE")
        self.assertEqual(row["baseline_input"]["evidence_cutoff_date"], "2025-10-21")
        exact = row["candidate"]["output"]
        self.assertEqual((exact["polarity"], exact["cited_clause_ids"]), ("ABSTAIN", []))
        self.assertIn(f"EXACT_CUTOFF_WORDING_UNAVAILABLE:{native.clause_id}", exact["qualifiers"])
        self.assertEqual(row["candidate"]["bound_clause_ids"], [native.clause_id])
        for runs in predictions.values():
            self.assertEqual(runs["rows"][0]["output"],
                             dict(outcome="cast_error", reason="EXACT_CUTOFF_WORDING_UNAVAILABLE"))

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

    def test_snapshot_qualifier_withholds_unproven_safe_signals(self):
        for polarity in ("NEGATIVE", "ABSTAIN"):
            native = dict(polarity=polarity, status="TEST", reason=None, cited_clause_ids=["synthetic"],
                          qualifiers=["CONTROLLING_SNAPSHOT_AFTER_CUTOFF:synthetic"])
            self.assertEqual(bridge.normalize(native, {"synthetic": "synthetic"}), {
                "outcome": "cast_error", "reason": "EXACT_CUTOFF_WORDING_UNAVAILABLE"})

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

    def test_release_and_scoring_reject_invalid_nested_json(self):
        values = ('{"x": [1e999]}', '{"x": [NaN]}', "[" * 80 + "]" * 80, "[" * 5000 + "]" * 5000)
        for parse in (score_release._json, score_typed.loads_json):
            for value in values:
                with self.subTest(parse=parse.__module__, value=value[:24]), self.assertRaises(ValueError):
                    parse(value.encode())

    def test_release_cli_rejects_excessive_depth_with_failed_attempt_marker(self):
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            manifest = root / "manifest.json"
            raw = b"[" * 5000 + b"]" * 5000
            manifest.write_bytes(raw)
            digest = sha256(raw).hexdigest()
            result = subprocess.run([sys.executable, "-B", score_release.__file__, str(manifest), str(root / "out"),
                                     "--manifest-sha256", digest], capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("nesting", result.stderr)
            self.assertFalse((root / "out").exists())
            marker = root / f".release-attempt-{digest}.failed.json"
            self.assertEqual(json.loads(marker.read_text())["error_type"], "ValueError")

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

    def test_pinned_pair_never_scores_a_case_with_unknown_cutoff_wording(self):
        candidate, baseline = fixture_engines()
        registry = json.loads(bridge.git_blob(bridge.CANDIDATE, bridge.REGISTRY))
        checklist = tp.default_registry().checklists[0]
        cutoff = "2026-12-06"
        controls = {checklist.course_list_clause_id, checklist.term_clause_id}
        selected = [row for row in registry["clauses"] if row["clause_id"] in controls]
        gold = dict(polarity="ABSTAIN", status="ABSTAIN", abstain_reason="INSUFFICIENT_EVIDENCE",
                    controlling_clause_ids=[], allowed_version_ids=[])
        for blocker, omit, changes, blocks in (
            ("RESCISSION", False, {}, True),
            ("UF_PHY2_TERM_RULE", False, {}, True),
            ("RESCISSION", True, {}, True),
            ("RESCISSION", True, {"from_term": "Fall 2027"}, False),
            ("RESCISSION", True, {"subject": "fictional-other-program"}, False),
            ("RESCISSION", True, {"publication_date": "2026-12-07"}, False),
        ):
            with self.subTest(blocker=blocker, omit=omit, changes=changes):
                rows = [row.copy() for row in selected]
                revised = next(row for row in rows if row["role"] == "UF_PHY2_TERM_RULE")
                if blocker == "RESCISSION":
                    revised = dict(revised, clause_id="SYNTHETIC-RESCISSION", role=blocker,
                                   event_kind=blocker, source_id="SYNTHETIC-REVISION")
                    rows.append(revised)
                else:
                    revised["source_id"] = "SYNTHETIC-REVISION"
                revised.update(publication_date="2026-12-05", last_modified_date="2026-12-07",
                               source_observed_date="2026-12-08")
                revised.update(changes)
                marker = f"EXACT_CUTOFF_WORDING_UNAVAILABLE:{revised['clause_id']}"
                digest = candidate.digest
                sources, reviews = {}, {}
                for row in rows:
                    row["source_sha256"] = digest(BODY)
                    clause = candidate.tp.Clause.from_json(row)
                    review = candidate.ClaimSpans(
                        candidate.clause_fingerprint(clause), "Synthetic section", ((3, 3 + len(SPAN), digest(SPAN)),),
                        candidate.checklist_fingerprint(candidate.tp.Checklist.from_json(registry["checklists"][0]))
                        if clause.clause_id in controls else None,
                    )
                    reviews[clause.clause_id] = review
                    sources[clause.source_id] = dict(
                        source_id=clause.source_id, url=clause.source_url, sha256=digest(BODY), bytes=len(BODY),
                        http_status=200, is_official_source=True, section=review.section, source_origin="official_verified",
                        publication_date=row["publication_date"], last_modified_date=row["last_modified_date"],
                        source_observed_date=row["source_observed_date"],
                    )
                raw = packet(sources=list(sources.values()), changes=dict(
                    scope="RESTRICTED_MAJOR", subject="uf-clas-cs", route="uf-clas-cs",
                    sending_institution="Florida College System institution", receiving_institution="University of Florida",
                    receiving_unit="College of Liberal Arts and Sciences", program_access="UNKNOWN",
                    modality="RESIDENTIAL", term_kind="APPLICATION", question="SELECTED_COURSE_CHECKLIST",
                    question_as_of="TARGET_TERM", source_tags=list(sources), evidence_cutoff_date=cutoff,
                    coursework={code: "COMPLETED" for _, alternatives in checklist.requirements for code in alternatives[0]},
                ))
                registry_raw = bridge.canonical(dict(registry, clauses=rows))
                captures = {tag: BODY for tag in sources if not omit or tag != revised["source_id"]}
                predictions, receipt = bridge._build(
                    raw, digest(raw), captures, registry_raw, registry_raw, candidate, baseline, reviews,
                    capture_pins={tag: digest(content) for tag, content in captures.items()},
                )
                row = receipt["rows"][0]
                if not blocks:
                    self.assertEqual(row["baseline_output"]["polarity"], "POSITIVE")
                    self.assertEqual(row["candidate"]["status"], "MET")
                    self.assertEqual(predictions["candidate"]["rows"][0]["output"]["outcome"], "answered")
                    continue
                self.assertIsNone(row["baseline_output"])
                self.assertEqual(row["baseline_skip_reason"], "SHARED_EXACT_AUTHORITY_UNAVAILABLE")
                self.assertEqual(row["candidate"]["status"], "UNSUPPORTED_REQUIRED_EVIDENCE")
                if omit:
                    self.assertNotIn(revised["clause_id"], row["candidate"]["bound_clause_ids"])
                    self.assertEqual(row["candidate"]["source_issues"][revised["source_id"]], "CAPTURE_BYTES_MISSING")
                    self.assertEqual(row["candidate"]["output"]["cited_clause_ids"], [])
                else:
                    self.assertIn(revised["clause_id"], row["candidate"]["bound_clause_ids"])
                self.assertIn(marker, row["candidate"]["output"]["qualifiers"])
                for runs in predictions.values():
                    output = runs["rows"][0]["output"]
                    self.assertEqual(output, dict(outcome="cast_error", reason="EXACT_CUTOFF_WORDING_UNAVAILABLE"))
                    counts = score_typed._project(gold, output, set(reviews))["counts"]
                    self.assertEqual(counts["strict_abstention"], [0, 1])
                    self.assertEqual(counts["unsafe_affirmative_unassessed"], [1, 1])
                    self.assertEqual(counts["wrong_version_affirmative_unassessed"], [1, 1])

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

    def test_retained_archive_can_establish_an_undated_claim(self):
        import dev_adapter

        cutoff = date(2025, 10, 21)
        base = tp.default_registry()
        partner = next(clause for clause in base.clauses if clause.role == "PARTNER_TERM")
        archive = tp.Artifact(BODY, cutoff)
        for publication, artifacts, span, expected in (
            (None, (archive,), sha256(SPAN).hexdigest(), "PRELAUNCH_NOT_AVAILABLE"),
            (None, (), sha256(SPAN).hexdigest(), "UNSUPPORTED_REQUIRED_EVIDENCE"),
            (None, (tp.Artifact(BODY + b"wrong", cutoff),), sha256(SPAN).hexdigest(), "UNSUPPORTED_REQUIRED_EVIDENCE"),
            (None, (tp.Artifact(BODY, date(2025, 10, 22)),), sha256(SPAN).hexdigest(), "UNSUPPORTED_REQUIRED_EVIDENCE"),
            (None, (archive,), "0" * 64, "UNSUPPORTED_REQUIRED_EVIDENCE"),
            (date(2025, 10, 22), (archive,), sha256(SPAN).hexdigest(), "UNSUPPORTED_REQUIRED_EVIDENCE"),
        ):
            with self.subTest(publication=publication, artifacts=artifacts, span=span):
                current = BODY + b"late version"
                clause = replace(partner, source_sha256=dev_adapter.digest(current), publication_date=publication,
                                 last_modified_date=date(2026, 12, 6), pre_cutoff_artifact_sha256=archive.sha256)
                review = dev_adapter.ClaimSpans(dev_adapter.clause_fingerprint(clause), "Fictional archive",
                                                ((3, 3 + len(SPAN), span),))
                contact = dict(source_id=clause.source_id, url=clause.source_url, sha256=clause.source_sha256,
                               bytes=len(current), section=review.section, http_status=200, is_official_source=True,
                               source_origin="official_verified", publication_date=dev_adapter._iso(publication),
                               last_modified_date="2026-12-06", source_observed_date="2026-12-06")
                raw = packet(sources=[contact], changes=dict(question="PARTNER_ROUTE", question_as_of="TARGET_TERM",
                             target_term="Spring 2025", source_tags=[clause.source_id], evidence_cutoff_date=cutoff.isoformat()))
                registry = tp.Registry([clause], artifacts=artifacts)
                answer = dev_adapter.evaluate_packet(raw, {clause.source_id: current}, expected_sha256=dev_adapter.digest(raw),
                                                     registry=registry, reviewed_claims={clause.clause_id: review})
                self.assertEqual(answer["rows"][0]["status"], expected)
                if expected == "PRELAUNCH_NOT_AVAILABLE":
                    no_current = dev_adapter.evaluate_packet(raw, {}, expected_sha256=dev_adapter.digest(raw),
                                                            registry=registry, reviewed_claims={clause.clause_id: review})
                    self.assertEqual(no_current["rows"][0]["output"]["cited_clause_ids"], [clause.clause_id])
                    self.assertEqual(no_current["clause_bindings"][clause.clause_id]["capture_sha256"], archive.sha256)

    def test_shared_archive_digest_does_not_transfer_review_between_clauses(self):
        import dev_adapter

        day = date(2025, 10, 21)
        archive = tp.Artifact(BODY, day)
        current = BODY + b"late wording"
        launch = next(clause for clause in tp.default_registry().clauses if clause.role == "PARTNER_TERM")
        launch = replace(launch, source_sha256=dev_adapter.digest(current), publication_date=None,
                         last_modified_date=None, pre_cutoff_artifact_sha256=archive.sha256)
        context = replace(launch, clause_id="SYNTHETIC-ARCHIVE-CONTEXT", role="ALUMNI_AA",
                          event_kind=tp.EventKind.ISSUER_ANNOUNCEMENT)
        section = "Fictional archive"
        reviews = {
            launch.clause_id: dev_adapter.ClaimSpans(dev_adapter.clause_fingerprint(launch), section,
                ((len(BODY), len(current), dev_adapter.digest(b"late wording")),)),
            context.clause_id: dev_adapter.ClaimSpans(dev_adapter.clause_fingerprint(context), section,
                ((3, 3 + len(SPAN), dev_adapter.digest(SPAN)),)),
        }
        contact = dict(source_id=launch.source_id, url=launch.source_url, sha256=launch.source_sha256,
                       bytes=len(current), section=section, http_status=200, is_official_source=True,
                       source_origin="official_verified", publication_date=None,
                       last_modified_date=None, source_observed_date="2026-12-06")
        raw = packet(sources=[contact], changes=dict(question="PARTNER_ROUTE", question_as_of="TARGET_TERM",
                     target_term="Spring 2025", source_tags=[launch.source_id], evidence_cutoff_date=day.isoformat()))
        result = dev_adapter.evaluate_packet(
            raw, {launch.source_id: current}, expected_sha256=dev_adapter.digest(raw),
            registry=tp.Registry([launch, context], artifacts=[archive]), reviewed_claims=reviews,
        )
        self.assertEqual(result["rows"][0]["output"]["cited_clause_ids"], [])
        self.assertEqual(result["rows"][0]["output"]["context_clause_ids"], [context.clause_id])
        self.assertNotIn("pre_cutoff_artifact_sha256", result["clause_bindings"][launch.clause_id])
