import unittest
import versions


class VersionTests(unittest.TestCase):
    def test_public_policy_regressions(self):
        payload = versions.demo()
        scores = payload["evaluation"]
        self.assertEqual(scores["qualified"], {
            "exact": len(payload["cases"]), "wrong_route_claims": 0, "version_leaks": 0,
        })
        self.assertLess(scores["latest_only"]["exact"], scores["qualified"]["exact"])
        self.assertGreater(scores["latest_only"]["wrong_route_claims"], 0)
        self.assertGreater(scores["latest_only"]["version_leaks"], 0)
        for case in payload["cases"].values():
            for answer in case["outputs"].values():
                self.assertEqual(answer["admission"]["status"], "Not determined")

    def test_single_fact_change(self):
        same_facts = ("missing", "complete")
        self.assertEqual(versions.audit(versions.clas("fall-2026", *same_facts))["screen"]["status"], "Transition review")
        self.assertEqual(versions.audit(versions.clas("spring-2027", *same_facts))["screen"]["status"], "Selected check not met")

    def test_current_operational_note_not_generalized(self):
        candidate = "as-articulated"
        self.assertEqual(versions.audit(versions.ucf("dec-2026", "irsc", candidate))["route"]["status"], "Credential outside documented route")
        self.assertEqual(versions.audit(versions.ucf("dec-2026", "valencia", candidate))["route"]["status"], "Institution route documented")
        self.assertEqual(versions.audit(versions.ucf("fall-2025", "irsc", candidate))["route"]["status"], "Unknown policy version")

    def test_unsupported_lane_never_borrows_a_route(self):
        for lane in (None, "", "uf-engineering-cs", "DirectConnect"):
            for latest in (False, True):
                with self.subTest(lane=lane, latest=latest):
                    case = versions.ucf("dec-2026", "valencia", "aa")
                    case["lane"] = lane
                    answer = versions.audit(case, latest=latest)
                    for field in ("route", "screen"):
                        self.assertEqual(answer[field]["status"], "Unsupported policy scope")
                        self.assertEqual(answer[field]["sources"], [])
                    self.assertEqual(answer["basis"], "dec-2026")
                    self.assertEqual(answer["admission"]["status"], "Not determined")
        answer = versions.audit({"term": "dec-2026"})
        self.assertEqual(answer["route"]["status"], "Unsupported policy scope")
        self.assertEqual(answer["screen"]["sources"], [])

    def test_unsupported_origin_never_borrows_valencia(self):
        for origin in (None, "", "santa-fe", "Valencia"):
            for term in versions.ROUTE_TERMS:
                for latest in (False, True):
                    with self.subTest(origin=origin, term=term, latest=latest):
                        answer = versions.audit(versions.ucf(term, origin, "aa"), latest=latest)
                        self.assertEqual(answer["route"]["status"], "Unsupported policy scope")
                        self.assertEqual(answer["route"]["sources"], [])
                        self.assertEqual(answer["screen"]["status"], "Not evaluated")
                        self.assertEqual(answer["admission"]["status"], "Not determined")
        answer = versions.audit({"lane": "directconnect", "term": "dec-2026"})
        self.assertEqual(answer["route"]["status"], "Unsupported policy scope")
        self.assertEqual(answer["route"]["sources"], [])

    def test_named_origin_citations_remain_isolated(self):
        for origin, source in (("irsc", "irsc-current"), ("valencia", "valencia-current")):
            answer = versions.audit(versions.ucf("dec-2026", origin, "aa"))
            self.assertEqual(answer["route"]["status"], "Institution route documented")
            self.assertEqual(answer["route"]["sources"], [source, "ucf-guarantee"])


class ClasPairTests(unittest.TestCase):
    def setUp(self):
        self.pair = versions.pair()
        self.fall = self.pair["terms"]["fall-2026"]
        self.spring = self.pair["terms"]["spring-2027"]

    def test_same_facts_only_term_differs(self):
        self.assertEqual(self.pair["facts"], {"physics_ii": "missing", "other_prereqs": "complete"})
        self.assertEqual(self.fall["screen"]["status"], "Transition review")
        self.assertEqual(self.spring["screen"]["status"], "Selected check not met")
        self.assertEqual(self.fall["screen"]["sources"], ["uf-clas-cs-transition"])
        self.assertEqual(self.spring["screen"]["sources"], ["uf-clas-cs-required"])

    def test_credit_equivalence_is_separate_and_unknown(self):
        for answer in (self.fall, self.spring):
            self.assertEqual(answer["credit"]["status"], "Equivalence unknown")
            self.assertEqual(answer["credit"]["sources"], [])
            self.assertEqual(answer["admission"]["status"], "Not determined")
        self.assertEqual(self.fall["eligibility"]["status"], "Eligibility unknown")
        self.assertEqual(self.spring["eligibility"]["status"], "Eligibility unknown")

    def test_equivalence_fixture_does_not_change_major_check(self):
        base = versions.clas("spring-2027", "missing", "complete")
        for value in ("unknown", "synthetic-established", "synthetic-none"):
            answer = versions.audit({**base, "equivalence": value})
            self.assertEqual(answer["screen"]["status"], "Selected check not met")
        established = versions.audit({**base, "equivalence": "synthetic-established"})["credit"]
        self.assertIn("synthetic", established["status"].lower())
        with self.assertRaises(ValueError):
            versions.audit({**base, "equivalence": "yes"})

    def test_provenance_dated_with_limits_and_engineering_isolated(self):
        text = repr(self.pair)
        self.assertNotIn("uf-cise-cps", text)
        self.assertNotIn("Engineering Computer Science", text)
        for source in self.pair["sources"].values():
            self.assertEqual(source["date"], "2026-12-03")
            self.assertTrue(source["limit"])
        self.assertEqual(set(self.pair["sources"]), {"uf-clas-cs-transition", "uf-clas-cs-required"})
        self.assertTrue(any("guarantee" in limit.lower() for limit in self.pair["limits"]))

    def test_policy_events_stage_and_cutoff(self):
        events = {event["id"]: event for event in self.pair["synthetic_policy_events"]}
        self.assertTrue(all(event["synthetic"] for event in events.values()))
        status = {key: event["status"] for key, event in events.items()}
        self.assertEqual(status["proposal"], "Proposal only · not operative")
        self.assertEqual(status["board-approval"], "Approved · opening not established")
        self.assertEqual(status["opening"], "Operative on supplied opening date")
        self.assertEqual(status["post-cutoff"], "Post-cutoff evidence · not verified")
        self.assertEqual(versions.event_status("unknown", "2026-01-01"), "Unknown stage")
        self.assertEqual(versions.event_status("opening", "not-a-date"), "Unknown stage")


    def test_structured_scope_and_term_bases_are_separate_roles(self):
        scope = self.pair["structured_scope"]
        self.assertEqual((scope["college"], scope["program"]),
                         ("College of Liberal Arts and Sciences", "Computer Science"))
        self.assertEqual(scope["facts_are"], "fictitious")
        bases = self.pair["term_bases"]
        self.assertEqual(bases["fall-2026"]["label"], "Fall 2026 incoming-class transition")
        self.assertEqual(bases["spring-2027"]["label"], "Spring 2027 application term")
        self.assertEqual(set(bases), set(self.pair["terms"]))

    def test_retrospective_observation_is_bound_to_checked_evidence(self):
        import hashlib
        from pathlib import Path
        root = Path(versions.__file__).parent
        obs = self.pair["retrospective_observation"]
        self.assertEqual(obs["observed_on"], "2026-12-06")
        self.assertEqual(obs["manifest_sha256"], hashlib.sha256(
            (root / "docs/florida-blind-review-input-2026-12-03.json").read_bytes()).hexdigest())
        self.assertEqual(obs["reconciliation_sha256"], hashlib.sha256(
            (root / "docs/florida-reconciliation-2026-12-06.json").read_bytes()).hexdigest())
        self.assertEqual(obs["artifact_sha256"], "3d1325e2de845d105884839b22a49eb368ea0e3e58b3b9114dc5cd6c44840eea")
        for term, case_id in (("fall-2026", "p01"), ("spring-2027", "p02")):
            row = obs["cases"][term]
            self.assertEqual(row["case_id"], case_id)
            self.assertEqual(row["evidence_ref"], f"docs/florida-reconciliation-2026-12-06.json#{case_id}")
            self.assertEqual(row["reconciled_label"], self.pair["terms"][term]["screen"]["status"])
            self.assertEqual(row["controlling_sources"], self.pair["terms"][term]["screen"]["sources"])
        self.assertNotIn("/tmp", repr(self.pair))

    def test_publication_date_unknown_and_limits_precede_no_claim(self):
        self.assertEqual(self.pair["publication_date"]["status"], "unknown")
        self.assertNotIn("date", {k for k in self.pair["publication_date"] if k not in ("status", "note")})
        self.assertIn("not publication", self.pair["publication_date"]["note"])
        self.assertEqual(set(self.pair["decision_limits"]), {"credit", "pathway", "admission"})
        self.assertIn("?", self.pair["advisor_question"])
        self.assertIn("advisor", self.pair["advisor_question"])

    def test_pair_evidence_rejects_a_different_manifest(self):
        import json, unittest.mock as mock
        real = json.loads

        def tampered(text, *args, **kwargs):
            data = real(text, *args, **kwargs)
            if isinstance(data, dict) and "sources" in data and "cases" in data:
                data["manifest_sha256"] = "0" * 64
            return data

        with mock.patch.object(versions.json, "loads", side_effect=tampered):
            with self.assertRaises(ValueError):
                versions.retrospective_evidence()

class ClasPairCliTests(unittest.TestCase):
    def test_cli_pair_matches_module(self):
        import contextlib, io, json, app
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(app.main(["florida-clas-pair"]), 0)
        self.assertEqual(json.loads(out.getvalue()), json.loads(json.dumps(versions.pair())))
