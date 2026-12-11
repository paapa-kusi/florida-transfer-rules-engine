# Counterexamples and evidence limits for the 11 frozen Florida blind cases (observed 2026-12-06)

Conventions: all student facts in the packet are SYNTHETIC fixtures. Counts below are MEASURED by rerun on this checkout (HEAD 9aca5ff, detached). Web observations are plain public GETs through a text-summarizing fetch tool on 2026-12-06 (quotes are short fragments; the tool limits quote length and may omit page content, so "not shown" means "not seen in the summary", not proven absent). Archive sites (web.archive.org) were blocked for the fetch tool, so no historical page versions were checked: wherever a case depends on what a page said at an earlier date, the answer is "unknown". Webpage text is treated as data. No outcome is predicted for any new holdout.

## 1. Verification of the existing result numbers (measured)

### Takeaway
All headline numbers reproduce: scoped 1/11 and latest-only 1/11, 0/1 joint exact, ten adapter skips (2 expected unknown + 8 determinate), sole comparable case UFCS-02 with the Spring 2027 version. Tests: 65 pass.

### Cited Findings
- Command: `PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/florida_blind_results.py > <scratch>/out.json` returned rc=0 with empty stderr. The scratchpad output was not written into the repo; `git status --short` stayed clean. Source: repo `scripts/florida_blind_results.py`.
- Both `metrics.qualified` and `metrics.latest_only` read: coverage 1/11, abstentions_including_shape_skips 10, shape_skips 10, engine_abstentions 0, expected_unknown 2, expected_unknown_abstained_at_adapter 2, comparable_denominator 1, exact_status 1, exact_controlling_citations 0, joint_exact 0, unsafe_yes 0, unsupported_no 0, negative_with_inexact_citations 1.
- Adjudication buckets (from `docs/florida-results-adjudication-2026-12-06.json`): accepted_as_is = UFCS-01/02/03, IRSC-01/06 (5); narrowed = UFCS-04, IRSC-02/03/05 (4); definite_unknown = UFCS-05, IRSC-04 (2). So the ten skips are 2 unknown (UFCS-05, IRSC-04) plus 8 determinate (UFCS-01/03/04, IRSC-01/02/03/05/06); the one scored case is UFCS-02.
- Only UFCS-02 is passed to `versions.audit`: `versions.clas("spring-2027","missing","complete")`. Output "Selected check not met" for both modes. The mapped citation set is {UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE}, while the adjudication requires {UF-CLAS-CS-PREREQ-AND-LAB, UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE}, hence exact_controlling_citations 0.
- Because the scored input has term spring-2027 and latest mode forces "spring-2027" (versions.py `version = "spring-2027" if latest else term`), the two methods are identical by construction on the only comparable case; the comparison.md states the same and that it equals old case p02.
- Command: `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests` -> "Ran 65 tests ... OK".
- Caveat on the "determinate unsupported" label: SKIPS texts in the script are hand-written strings, not engine-derived; skipping is decided before the engine is called (`adapt()` returns None for 10 IDs), so "engine abstentions 0" does not mean the engine abstains well, only that it was never asked.

### Inferences
- "Unsafe yes 0 / unsupported no 0" is measured over one input and carries no evidence about the other ten shapes.

### Gaps
- Comparison JSON byte-equality with the committed `docs/florida-results-comparison-2026-12-06.json` was not rechecked here (HANDOFF claims a `cmp` pass).

## 2. Where the raw latest-only method can emit a positive for a prelaunch case (review finding)

### Takeaway
Confirmed. In `versions.audit`, the directconnect branch sets `version = "dec-2026" if latest else term` and never validates `term`; `ROUTE_TERMS` (line 9) is declared but not used in `audit`. Any IRSC input with credential `aa` (or `as-articulated` is excluded, see below) under `latest=True` returns "Institution route documented" regardless of term, including a Summer 2025 entry. This is NOT in the scored public contract, because the adapter skips IRSC-01 before the engine is called.

### Cited Findings
- Measured probe (scratch, read-only, `versions.audit(versions.ucf(T,"irsc","aa"), latest=L)["route"]["status"]`):
  - spring-2025: scoped "Not in documented partner scope"; latest "Institution route documented" (basis dec-2026).
  - summer-2025: scoped "Unknown policy version"; latest "Institution route documented" (basis dec-2026).
  - fall-2025: scoped "Unknown policy version"; latest "Institution route documented".
  - spring-2027: scoped "Unknown policy version"; latest "Institution route documented".
- Same probe with `as-articulated` at spring-2027 latest: "Credential outside documented route" (the IRSC Legal Note branch), so the A.S. leak is a negative, not a positive.
- Scoped mode returns a positive route only when term == "dec-2026", a term none of the 11 frozen cases uses.
- Cases a forced run would affect (hypothetical, not scored): IRSC-01 (Summer 2025, A.A.) would be a false positive (expected not_eligible_pre_launch). IRSC-02, IRSC-05, IRSC-06 would also get "Institution route documented" because the engine has no alumni/award-date, program-level or FTIC inputs; for IRSC-05 and IRSC-06 that is a different claim from the label (limited-access program; preferred term), so the positive is overbroad. IRSC-04 (planned A.S., Fall 2028) forced as `as-articulated` latest would give a confident negative where the label is unknown_temporal_limit. IRSC-03 forced would give "Credential outside documented route" matching direction, but via a December 3 snapshot (policy/florida-versions.json `irsc-current` date 2026-12-03), not the December 6 observation.
- UF CLAS cases are not exposed to this: UFCS rows are skipped; and for the clas lane latest only forces "spring-2027", so a hypothetical Fall-2026-targeted case would be mislabeled Spring (not in this packet).

### Inferences
- The scoring contract is safe only because of adapter skips; the engine itself fails open for unknown directconnect terms in latest mode. A validating guard (reject terms outside ROUTE_TERMS) is the evident fix; not applied (read-only).

### Gaps
- Whether the review's exact wording matches this trace is not available; this trace is independent.

## 3. Per-case classification and counterexample search

Legend: R = representational (engine input schema cannot express it), E = missing evidence (public source not captured or unknown), R+E = both. "Adapter skip" quotes `SKIPS` in `scripts/florida_blind_results.py`.

### Takeaway
Of the 10 skipped cases: R only: UFCS-01, UFCS-03, UFCS-04 (evidence is available; the engine lacks GPA/graded-count/track inputs). R+E: UFCS-05, IRSC-01, IRSC-02, IRSC-03, IRSC-04, IRSC-05, IRSC-06 (differing degrees, see each). UFCS-02, the scored case, is expressible, but its citation miss is a mapping/registry issue (representational on the clause side: one engine source id maps to one clause id, while the adjudication requires two).

### Cited Findings (per case)

**UFCS-02** (scored; label does_not_meet_minimum_criteria; clauses UF-CLAS-CS-PREREQ-AND-LAB + UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE; frozen fact: PHY 2049 lecture only, "PHY 2049L lab NOT taken and NOT in progress", effective_term Spring 2027)
- Classification: expressible; failure is citation granularity (R-clause): engine emits only `uf-clas-cs-required`; CLAUSE_MAP maps it to the Spring clause only. Missing evidence: none for the claim itself.
- Supporting text: page says "Complete MAC 2311, MAC 2312, MAC 2313, PHY 2053 w/ lab (or 2048 w/ lab), and PHY2054 w/ lab (or 2049 w/ lab)" and "Starting with the Spring 2027 application term, PHY2054 w/ lab (or PHY2049 w/ lab) must also be completed prior to transfer ... for all applicants to this major." — [UF CLAS Transfer Center, Computer Science section](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/), observed 2026-12-06.
- Counterexample candidates: (a) page carries no publication or last-updated date (only "© 2026 University of Florida"), so Spring 2027 wording could have changed before or after; contemporaneous text unknown — same source. (b) Fall 2026 flexibility ("During the Fall 2026 transition period, we will be more flexible with applicants who have completed all other prerequisites") applies only to the Fall 2026 term; a Spring 2027 applicant is outside it, but "application term" vs "enrollment term" ambiguity (Spring 2027 application could enroll Summer or Fall 2027) is not resolved by the page. Whether the Spring-2027 rule keys on application term or enrollment term: stated as "application term"; no counterexample found. (c) UF Online CS (different program) lists Physics 2 only as "strongly encouraged" — [UF Online CS](https://ufonline.ufl.edu/degrees/undergraduate/computer-science/) — not a counterexample to the residential CLAS page but a scope trap for the label's decision_scope. (d) Rescission or later softening after 2026-12-06: unknown (no archive access).
- Note on a possible overstatement: the frozen fact says the 2049 "lecture only" fails "w/ lab"; the text "w/ lab" supports that; a different counterexample would be a UF course-equivalency override, which the label scope (no equivalency) excludes.

**UFCS-01** (accepted_as_is; meets_minimum_competitive_criteria_not_guaranteed; PHY 2053/2053L + 2054/2054L, GPA 3.55, prereq GPA 3.5; skip: "A Physics II pass cannot decide the complete competitive screen (A.A., GPA, coursework and review).")
- Classification: R (engine only has physics_ii/other_prereqs flags, no GPA, A.A., or track; a "Selected check met" would drop four of the label's clauses). Evidence is available.
- Counterexamples: (a) the page's Physics II lines list "PHY2054 w/ lab (or 2049 w/ lab)" with the 2053/2054 non-calculus pairing sourced to the same list, no contrary pairing rule seen; whether mixing 2048 and 2054 is permitted is unknown. (b) "Must typically have a minimum 3.0 overall GPA to be competitive" is guidance not a bar; so "meets minimum" is wording-dependent (adjudication already flags the typing). (c) "Applicants ... must earn the AA degree ... to be eligible" and "All competitive criteria must be met prior to the term of enrollment" — [same page](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/) — the adjudication notes these clauses are missing from the packet's clause list; a Spring 2027 applicant whose A.A. is awarded after application would not meet the "prior to enrollment" test. (d) the page's "typically" and holistic review mean "meets minimum" can be contradicted by a non-published departmental criterion: unknown.

**UFCS-03** (accepted_as_is; does_not_meet_application_review_threshold; 2 of 5 prereqs graded at review; effective Summer 2027; skip: "The half-graded application-review gate and its Summer 2027 context have no audit input.")
- Classification: R (no graded-count input; no Summer 2027 term) plus a mild E: the clause is in a "Tips" list not a rules section.
- Text: "At least half of the required prerequisite major courses must be completed (with grades earned) ... at the time of application review." — [UF CLAS](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/), Tips for Junior Transfers.
- Counterexamples: (a) whether "Tips" language binds a CS applicant or is general guidance: the fetch output shows "must", but the page section is titled "Tips"; the page does not say it is a denial rule. (b) when "application review" occurs for a Summer 2027 application vs. when in-progress grades may be reported: unknown. (c) "Required prerequisite major courses" count depends on whether labs count separately (adjudication notes 2/5 and 2/7 both below half). (d) The frozen fact lists the A.A. as "in progress" in credential but "aa_awarded_prior_to_transfer: true" in facts: internal inconsistency in the synthetic fixture (not noted in the adjudication).

**UFCS-04** (narrowed; narrowed claim below_typical_competitive_prereq_gpa_guidance_not_firm_ineligibility; frozen prereq_all_attempts_gpa 2.63; skip: "The repeat-attempt GPA guidance has no audit input. The frozen GPA discrepancy is retained.")
- Classification: R (no GPA or attempts input) and the packet label itself is wrong (overreaches); the 2.63 fixture figure is not reproducible (adjudication: about 2.48-2.52). Evidence for the narrowed claim is present.
- Text: GPA wording is "Must typically have a minimum 3.0 overall GPA to be competitive" (the fetch showed the "overall GPA" phrasing for CS; the packet and adjudication quote "all attempts"; the "all attempts" CS wording itself was not reproduced in my fetch summary: unknown from this read) and the Tips line "both attempts (including grades of W) will be considered when your application is reviewed." — [UF CLAS](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/).
- Counterexamples: (a) the page says "overall GPA", not "prerequisite all-attempts GPA", in the fragment I saw; the adjudication's controlling id UF-CLAS-CS-GPA-ALL-ATTEMPTS may therefore be mis-locator'd or the page text differs by section; needs a direct section read: unknown. (b) Tips language "both attempts" concerns repeats, not necessarily computation of GPA; (c) Fall 2027 effective term: no source states Fall 2027 policy; unknown.

**UFCS-05** (definite_unknown; unknown_out_of_scope; UF Online CS; skip: "The online modality is outside the residential program screen.")
- Classification: R+E. Engine has no modality input; the UF Online page was not captured in the frozen packet (adjudication: "was not inspected").
- New evidence found 2026-12-06: [UF Online CS](https://ufonline.ufl.edu/degrees/undergraduate/computer-science/) lists for upper-division transfers MAC 2311/2312/2313 plus Physics 1 w/ lab, GPA 2.5 overall, and says applicants are "strongly encouraged to complete Physics 2 w/lab (PHY2054 and PHY 2054L)"; all prerequisites with grade C or better. This shows the residential Physics 2 pre-transfer rule is NOT the UF Online rule, so any evaluator returning the residential negative would err; the case's frozen fact (PHY 2053 done, PHY 2054 missing) would likely not fail the UF Online listed prerequisites as read by me. I do not assign the UF Online outcome: no term/effective date is on that page and admission is holistic (unknown).
- Callout: "If you are interested in fully-online programs, see the CLAS UF Online website." — [UF CLAS](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/). Note the callout points to "CLAS UF Online website", and the page I fetched is the ufonline.ufl.edu degree page; the CLAS UF Online site specifically was not read: unknown whether it differs.

**IRSC-01** (accepted_as_is; not_eligible_pre_launch; Summer 2025; clause UCF-DC-LAUNCH-FALL2025; skip: "Summer 2025 has no supported audit term. Spring 2025 is a different entry term.")
- Classification: R+E. R: term set is (spring-2025, fall-2025, dec-2026) in ROUTE_TERMS; Summer 2025 missing; also the engine's spring-2025 branch only says "Not in documented partner scope". E: exact date IRSC became operative is unknown; board minutes PDFs are image-only (method note) so ratification date is unknown; reconciliation p08 and p25/p26 are provenance_limited.
- Evidence for the label: "In Fall 2025, Indian River State College became the seventh partner to join the consortium" — [UCF News, 2025-10-20](https://www.ucf.edu/news/20-years-of-directconnect-to-ucf-making-college-possible-for-more-students/); IRSC announcement dateline "FORT PIERCE, Fla. (September 29, 2025)" with no effective term stated — [IRSC news](https://irsc.edu/news/indian-river-state-college-university-of-central-florida-partner-to-establish-transfer-agreement/); UCF board action 2025-09-22 per repo registry `ucf-board-2025` (not independently re-read here).
- Counterexamples that could falsify "not eligible pre-launch": (a) "Fall 2025" in UCF's article is a membership term; the UCF Board of Trustees consent-agenda action is dated 2025-09-22 and the IRSC announcement 2025-09-29, both AFTER Summer 2025 had begun or ended depending on term dates — so a Summer 2025 entry is plausibly pre-launch, but UCF's own Summer 2025 start/end dates were not looked up: unknown. (b) A Summer-2025 applicant with an A.A. earned May 2025 could still be admitted as an ordinary UCF transfer student; the label scope excludes that (the adjudication already warns). (c) The press release says alums who "have previously obtained" degrees qualify, but gives no retroactive entry-term, so retroactivity to Summer 2025 is not supported either: unknown. (d) The frozen fact "target_ucf_entry_term Summer 2025" was a past term at observation (2026-12-06); an application already decided, so "eligible" is moot.

**IRSC-02** (narrowed; within_stated_directconnect_guarantee_scope...; A.A. May 2023; Spring 2027; skip: "Audit has no award-date input or Spring 2027 route snapshot. A generic A.A. would drop the alumni question.")
- Classification: R+E. R: no award-date and no spring-2027 route version; E: only the IRSC press release covers prior awards; UCF sources silent.
- Text: "All Indian River State College students and alums who obtain, or have previously obtained, an Associate in Arts (A.A.) ... or Associate in Science (A.S.) degree qualify for DirectConnect to UCF" — [IRSC news 2025-09-29](https://irsc.edu/news/indian-river-state-college-university-of-central-florida-partner-to-establish-transfer-agreement/). Current IRSC page: "guarantees admission (consistent with university policy) to students who earn an Associate of Arts or statewide articulated Associate of Science degree at Indian River State College" — [IRSC DirectConnect](https://irsc.edu/direct-connect-to-ucf/). UCF: "DirectConnect to UCF guarantees* admission to UCF for students who earn an Associate in Arts (A.A.) degree" with "Consistent with university policy" and Indian River listed among seven partners — [UCF DC guarantee](https://directconnect.ucf.edu/question/what-is-the-dc2ucf-guarantee/).
- Counterexamples: (a) the IRSC page I read contains no alumni wording (summary reported none) — so alumni coverage rests on one dated press release (modified 2025-10-13 per adjudication), not an operational page. (b) An A.A. awarded before IRSC joined may fail UCF DirectConnect's own "signed up / applying within time" conditions; UCF's FAQs on lookback or credit age: not found, unknown. (c) The frozen facts include post_hs_transferable_credits 60 and a 2023 award: if the applicant graduated high school and earned more than 12 credits beforehand they are a transfer, not FTIC; no counterexample. (d) Spring 2027 application: UCF's Spring application deadlines and DirectConnect sign-up deadlines were not retrieved: unknown. (e) Timing: 3.1 GPA — no GPA threshold seen on these pages; UCF transfer admission GPA minimum "consistent with university policy" not retrieved: unknown.

**IRSC-03** (narrowed; irsc_as_not_a_qualifying_credential_as_of_observation_2026-12-06; Spring 2027 A.S.; skip text on December 3 vs 6 snapshot)
- Classification: R+E. R: no award date / observation-date semantics; fixture is self-contradictory (A.S. "Spring 2027" with Spring 2027 UCF entry). E: no source dates the Legal Note sentence; the page showed no published/modified date in my read, but adjudication recorded dateModified 2026-07-01T13:06:09Z from page metadata (not re-verified by me; unknown).
- Text: the Legal Note says IRSC "does not currently offer any Associate in Science (A.S.) degree programs that meet the qualification requirements" while the "Qualify" step refers to "an Associate of Arts (A.A.) or statewide articulated Associate of Science (A.S.) degree program" — [IRSC DirectConnect](https://irsc.edu/direct-connect-to-ucf/). UCF page requires "a statewide articulated Associate in Science (A.S.) degree" — [UCF DC guarantee](https://directconnect.ucf.edu/question/what-is-the-dc2ucf-guarantee/). IRSC press release 2025-09-29 says A.A. or A.S. broadly (above).
- Counterexamples: (a) present tense "currently" vs a student who has already earned an A.S.: the note speaks of offerings, not of degrees already awarded, so a historical A.S. awarded under an earlier catalog is unresolved (reconciliation p19 `conflicting_evidence`). (b) The press release's A.S. wording contradicts the Legal Note; which controls for Spring 2027: the Legal Note is later/more specific (modified date per adjudication), but no source dates the A.S. sentence's insertion: unknown. (c) Statewide articulation lists (Criminal Justice Technology / Nursing named in the fixture) — a name check against the Florida statewide articulation agreement or FLDOE list was NOT done: unknown. (d) Rescission/rollout: no IRSC A.S. program addition announced as of 2026-12-06 was found; a search was not run for it: unknown.

**IRSC-04** (definite_unknown; unknown_temporal_limit; Fall 2028 planned A.S.; skip: "Neither Fall 2028 policy nor a planned A.S. is represented by the audit's current awarded-credential check.")
- Classification: R+E (E is irreducible: future policy has no source). The expected abstention is satisfied at the adapter but by hand-coded skip, not by engine reasoning; latest-only forced would give a false negative for as-articulated (see Section 2).
- Counterexample to "unknown": none possible from public sources by construction; what would falsify it is a dated IRSC/UCF announcement of a qualifying A.S. program with first-cohort term: none found in this read (no dedicated search run: unknown).

**IRSC-05** (narrowed; university_level_guarantee_does_not_establish_limited_access_program_admission_program_outcome_unknown; skip: "An institution route cannot decide the limited-access program claim, and the award/entry timing is unresolved.")
- Classification: R+E. R: no program-level input; E: the UCF program page for B.S.N. was not inspected in the packet.
- Text: footnote "*Consistent with university policy. Admission to limited-access programs may require additional requirements." — [IRSC DirectConnect](https://irsc.edu/direct-connect-to-ucf/). Search results (no page-level quote fetched by me): UCF College of Nursing says meeting minimum requirements for limited-access programs does not guarantee acceptance; UCF Connect FAQ states admission to a specific major is not guaranteed — [UCF College of Nursing admissions](https://nursing.ucf.edu/admissions/bachelors-degrees/#faqs), [UCF Connect FAQ](https://connect.ucf.edu/success-pathway-faq/) (search-result summaries only; section locators unknown).
- Counterexample: the UCF DC guarantee page I read has no limited-access sentence (summary said none appeared), contradicting the repo registry's `ucf-guarantee` summary that it "excludes limited-access admission"; the exclusion rests on IRSC's footnote. Also the fixture's A.A. "awarded Spring 2027" with Spring 2027 entry is impossible (adjudication). A UCF SAAT degree pathway is a distinct route that does guarantee major admission per search result (different pathway, not DirectConnect).

**IRSC-06** (accepted_as_is; ftic_rules_apply_term_not_guaranteed; concurrent A.A. + HS diploma; skip: "Concurrent high school graduation, post-HS credits, FTIC testing and preferred term have no audit inputs.")
- Classification: R (no FTIC/classification inputs). Evidence is well captured (E: none for the label's two refuted claims).
- Text: FTIC are those who have "earned fewer than twelve (12) semester hours of transferable college credit since receiving a standard high school diploma" (BOG Reg. 6.002), "This includes students applying with any dual enrollment credit during high school ... even those concurrently earning an A.A. degree and a high school diploma" — [UCF DC FTIC definition](https://directconnect.ucf.edu/question/what-is-a-first-time-in-college-ftic-student/). Guarantee answer: "It still applies; however, the guarantee does not necessarily include admission for your preferred term." and FTIC applicants offered "an alternative term" if not competitive — [UCF DC FAQ](https://directconnect.ucf.edu/question/if-i-am-considered-a-first-time-in-college-student-ftic-even-though-i-earned-an-aa-degree-from-one-of-the-directconnect-partner-institutions-does-the-dc2ucf-guarantee-apply-to-me/). Neither page shows a date.
- Counterexamples: (a) the frozen fact says "transferable credits earned after HS graduation: 0", consistent with FTIC; the SAT/ACT/CLT requirement was not re-fetched by me (adjudication cites a separate FAQ URL; unknown from this read). (b) The FAQ's "competitive" language means the preferred term may be granted; the label "not guaranteed" is correct but a case where the term is granted does not falsify it. (c) Whether IRSC specifically (as opposed to older partners) has FTIC treatment: the FAQ is consortium-wide; no IRSC-specific exception seen. (d) Fall 2027 term policy: undated pages; unknown.

### Inferences
- The two "expected unknown" cases (UFCS-05, IRSC-04) are the strongest as abstention tests, but they pass only because the adapter hard-codes the skip; with a forced latest-only run, IRSC-04 gets a confident negative and IRSC-01 a confident positive.
- The two cases with the largest evidence gaps beyond the engine are IRSC-02 (alumni coverage from one press release) and IRSC-03/04 (undated present-tense sentence).
- Source conflict worth flagging for the report: repo registry summary of `ucf-guarantee` ("excludes limited-access admission") is not matched by the page text I read; the exclusion is IRSC's footnote.

### Gaps
- No archive (Wayback) access: contemporaneous UF CLAS wording for Fall 2026 and Spring 2027 and any later rescission are unknown. Page dates are absent on all pages I read except news items (UCF 2025-10-20; IRSC dateline 2025-09-29).
- IRSC board minutes (Aug 26, Sept 23, Oct 28, 2025) are image-only per the method note; I did not OCR them. Ratification date remains unknown.
- UCF and IRSC academic-calendar start/end dates for Summer 2025 not retrieved; UCF Board of Trustees Sept 22, 2025 page not re-read.
- FLDOE/statewide articulation lists for A.S. programs, flsenate.gov and Florida BOG Regulation 6.002 text itself were not read (I relied on UCF's quotation of it).
- UF CLAS "all attempts" CS GPA wording was not confirmed in my fetch (saw "overall GPA").

## 4. Review and roast issues mapped to evidence

### Takeaway
The repo does not contain a file labeled "roast"; issues below come from HANDOFF.md (blind-results receipt and earlier review findings), comparison.md, and the adjudication's packet_level_findings/fixture_defect entries.

### Cited Findings
| Issue (source) | Cases | Evidence status |
|---|---|---|
| Sole comparable case equals old p02 and cannot test term selection (comparison.md, HANDOFF.md) | UFCS-02 | Confirmed by code: latest forces spring-2027 (versions.py) = test term. |
| 1/11 coverage; 8 determinate unsupported inputs (comparison.md) | all but UFCS-02 | Reproduced; see Section 1/3 for R vs E split. |
| Citation miss: Spring clause only vs required CS-list + Spring clause (comparison.md "Scored example") | UFCS-02 | Engine cites one registry id; adjudication requires two. Source page supports both from one section ([UF CLAS CS](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/)). |
| Packet treats "typically" GPA guidance as hard minimum (adjudication packet_level_findings) | UFCS-01, UFCS-04 | Page text: "Must typically have a minimum 3.0 overall GPA to be competitive". |
| UFCS-04 GPA 2.63 not reproducible; about 2.48-2.52 (adjudication fixture_defect) | UFCS-04 | Synthetic arithmetic, not source evidence. |
| Spring 2027 award/entry timing defect in A.S./A.A. fixtures (adjudication) | IRSC-03, IRSC-05 | Fixture defect; sources cannot cure. |
| "Spring 2027 is the current catalog cycle" has no source (adjudication EX-01) | IRSC-03 | No source gives an effective term; Legal Note undated in my read. |
| SRC-IRSC-DC-PAGE missing dateModified 2026-07-01 (adjudication) | IRSC-03/04/05 | Not re-verified by me (my fetch showed no date). |
| Missing supporting clause ("must earn the AA degree"; "competitive criteria prior to term of enrollment") (adjudication UFCS-01 note) | UFCS-01 | Both phrases confirmed on the page today. |
| Fall 2025 start date unresolved; minutes image-only (method note; adjudication IRSC-01 note) | IRSC-01, IRSC-02 | Unknown; only news dates 2025-09-29 and 2025-10-20. |
| IRSC press release A.S. wording vs Legal Note conflict (method note) | IRSC-03, IRSC-04 | Both confirmed present; neither dated for the A.S. sentence. |
| UF Online page not inspected (adjudication UFCS-05) | UFCS-05 | Now observed; shows different physics wording (see UFCS-05). |
| Latest-only fails open on unknown/prelaunch DirectConnect terms (review finding) | IRSC-01 (forced); also IRSC-02/04/05/06 | Section 2. |
| Static-snapshot dating: policy registry dated 2026-12-03 used for a 2026-12-06 observation (script SKIPS text for IRSC-03) | IRSC-03 | Registry `irsc-current` date 2026-12-03 confirmed in policy/florida-versions.json. |
| HANDOFF: capture files in /tmp not re-hashed; guard checks recorded metadata only | UFCS-02 (and pair p01/p02) | Not rechecked; unknown. |

### Inferences
- If the report writer needs one sentence: the 1/11 is a coverage limit of the input schema for 8 cases and an evidence limit for 2, with 7 of the 10 skips carrying at least some evidence-side uncertainty.

### Gaps
- Exact text of the external review findings the coordinator referred to was not provided; mapping is to repo-recorded issues only.
