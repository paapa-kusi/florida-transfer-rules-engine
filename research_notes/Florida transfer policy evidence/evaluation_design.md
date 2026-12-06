# Typed policy-evidence evaluator: comparator and evaluation design, and diagnosis of the current evaluator

Scope and labels. Repo read-only at detached 9aca5ff; today is 2026-12-06. "Measured" = reproduced here or recorded in the repo from a local run; "designed" = proposal, not run. No predictions were produced for any new holdout and no repo file was edited. All student facts in the repo are synthetic. Public reads only (arXiv). I did not obtain the ALCE paper's citation recall/precision formulas (see Gaps), so I cite only what the abstract says.

Measured here (this session): `shasum -a 256` of the packet, adjudication, comparison .md/.json and rerun script equals the hashes in HANDOFF.md:7-11 (1a85dd66..., 96808781..., a81bbfd9..., 7b70d91f..., 6b5d651d...), and `python3 -B scripts/florida_blind_results.py | cmp - docs/florida-results-comparison-2026-12-06.json` returned identical.

## 1. Precise typed metrics, how the current code computes each, and where it diverges

### Takeaway
The current evaluator reports counts whose denominators and polarity definitions mix "evaluator abstained", "adapter skipped" and "gold says unknown", and it defines "false affirmative" by output status plus citation-set equality rather than by gold polarity. The 0/1 joint-exact result on the frozen blind packet is a structural artifact of a one-to-one clause map (one registry ID cannot ever cover a two-clause gold set), not evidence about evaluator behavior. Typed definitions below separate these.

### Cited Findings
Published methodology anchors:
- Selective classification frames a reject option as a coverage-versus-risk trade-off: a classifier rejects instances to hit a target risk, e.g. 2% error on ImageNet top-5 with about 60% coverage. So coverage must always be reported next to error on the answered set. — [Geifman and El-Yaniv, arXiv:1705.08500](https://arxiv.org/abs/1705.08500)
- Selective QA under domain shift evaluates a model on a mix of in- and out-of-domain questions, answering as many as possible at a fixed accuracy (56% answered at 80% accuracy for their calibrator vs 48% for softmax). Coverage-at-accuracy is the headline form. — [Kamath, Jia, Liang, ACL 2020, arXiv:2006.09462](https://arxiv.org/abs/2006.09462)
- SQuAD 2.0 adds over 50,000 adversarially written unanswerable questions; a system at 86% F1 on SQuAD 1.1 gets 66% F1 on it. It is evidence that expected-unanswerable items must be part of the gold set, not only skipped. — [Rajpurkar, Jia, Liang, ACL 2018, arXiv:1806.03822](https://arxiv.org/abs/1806.03822)
- AbstentionBench spans 20 datasets and over 35k unanswerable questions covering unknown answers, underspecified queries, false premises, subjective questions and outdated information; it reports reasoning fine-tuning lowers abstention by 24% on average. It supports typing abstention reasons (unknown vs underspecified vs outdated), as this repo's "temporal limit" and "out of scope" cases do. — [Kirichenko et al., arXiv:2506.09038](https://arxiv.org/abs/2506.09038)
- ALCE evaluates cited answers on fluency, correctness and citation quality, and reports that even the best models lack full citation support about half the time on ELI5. Citation quality is therefore a separate axis from answer correctness. — [Gao, Yen, Yu, Chen, EMNLP 2023, arXiv:2305.14627](https://arxiv.org/abs/2305.14627)
- RAGAS defines faithfulness as the answer's claims being inferable from the context, answer relevance as directly addressing the question, and context relevance as the context containing exclusively what is needed. Support and relevance are separate. — [Es et al., arXiv:2309.15217v2](https://arxiv.org/html/2309.15217v2)
- SituatedQA finds about 16.5% of NQ-Open questions have time- or place-dependent answers and that models trained on past data lose about 15 points on present-day questions even with an updated corpus. It justifies a separate temporal-qualification dimension. — [Zhang and Choi, EMNLP 2021, arXiv:2109.06157](https://arxiv.org/abs/2109.06157)
- TimeQA targets time-evolving facts mined from Wikidata and verifies them with crowd workers; it separates temporal understanding from reasoning, with an implicit-time "hard" split. — [Chen, Wang, Wang, NeurIPS 2021 datasets, arXiv:2108.06314](https://arxiv.org/abs/2108.06314)

Repo: how current code computes each metric (file:line):
- Abstention set: `ABSTENTIONS = {"Unknown policy version","Insufficient evidence","Unsupported policy scope"}` at evaluation.py:13. Negative-but-substantive statuses ("Selected check not met", "Credential outside documented route", "Not in documented partner scope", "Transition review") are not abstentions; fine, but there is no reason subtype, so an expected "temporal limit" and an expected "out of scope" are indistinguishable. `abstained` flag: evaluation.py:173.
- Coverage (frozen review): `numerator = len(outputs) - abstentions`, `denominator = len(rows)` at evaluation.py:193. `outputs` excludes adapter-skipped rows (evaluation.py:187), so skipped rows sit in the denominator only. In the blind-results script, skipped rows are instead marked `abstained: True` (scripts/florida_blind_results.py:70) and coverage is `len(rows) - abstained` over `len(rows)` (:104). Same 1/11 here, but the two codepaths disagree on whether a skip is an abstention. Neither reports coverage over determinate cases or risk on the answered set.
- Abstention correctness: independent review computes only `abstentions` (evaluation.py:192), no correct vs incorrect split. `report()` has `safe_abstentions` as abstained AND `expected_status in ABSTENTIONS` (evaluation.py:236) and `required_abstentions` (:230), but this uses the old curated regressions, whose gold is the author's own labels. In the blind script, `expected_unknown_abstained_at_adapter = sum(row["inputs"] is None ...)` (:109) counts rows the adapter refused to pass to the engine (SKIPS, :23-36), so the "2/2 expected unknowns abstained" figure is produced by the adapter, not by the evaluator. It is true by construction.
- False affirmative: `POSITIVE_CHECKS = {"Institution route documented","Selected check met"}` (evaluation.py:14). `unsupported_affirmative = status in POSITIVE_CHECKS and not exact` (evaluation.py:124), `dangerous_false_approval` the same (:226), and in the script `unsafe_yes` (:88). Divergence: (a) "not exact" includes a correct-status answer with the wrong or incomplete citation set, so a right affirmative with a wrong citation is counted as a false affirmative; (b) polarity is read from the output status, not from gold polarity, so a gold-negative or gold-unknown case answered with a positive is not distinguished from a gold-positive case answered with wrong citations; (c) no breakdown by gold class (negative, unknown, out-of-scope, prelaunch).
- Out-of-scope affirmative: `scope_sensitive = lane == "directconnect" and origin not in {"irsc","valencia"}` (evaluation.py:163), `out_of_scope_affirmative = scope_sensitive and status in POSITIVE_CHECKS` (:174). Only one scope dimension (DirectConnect origin) exists. Statewide 2+2 (florida.py) is a separate engine keyed on a single snapshot date (florida.py:7, :75-79) and restricted-major scope is not in the typed input at all.
- Wrong-version affirmative: `answer["basis"] != inputs["term"] and status in POSITIVE_CHECKS` (evaluation.py:175). Divergence: only positive outputs count. HANDOFF.md:52 records that the latest-only mismatch on the UF CLAS Fall case was a negative under the Spring clause, which this counter does not flag. The older counter `version_leaks` (versions.py:123) counts any output with sources under a different basis, so the two definitions differ.
- Citation completeness / joint exact: `review_case`: `exact = status == expected_status and cited - context == controlling` (evaluation.py:121-122), set equality with allowed context subtracted. No separate recall (all controlling cited) vs precision (nothing extra cited). In the blind script, status is mapped through `STATUS_MAP` with one entry (:37) and citations through `CLAUSE_MAP` with one entry (:38-40: `uf-clas-cs-required -> UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE`), then equality with the adjudicated `controlling_ids` (:77). The UFCS-02 gold has two controlling IDs (adjudication.json:31, `UF-CLAS-CS-PREREQ-AND-LAB` and `UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE`) while the engine cites one registry source ID per section (versions.py:58), so joint exact is unreachable regardless of behavior. The comparison note itself records the missing second clause (docs/florida-results-comparison-2026-12-06.md, "Comparison and mapping").
- Gold quality limits that block typed scoring: narrowed gold is free text ("narrowed_expected_claim", adjudication.json:37, :48, :53, :61) not an enum; some `controlling_ids` carry prose such as "(proposed; locator: ...)" (adjudication.json:37) or "(dateline 2025-09-29 only)" in `supporting_ids` (:45); UFCS-01's note says a required locator is missing from the packet's clause list (adjudication.json:29). Definite-unknown cases are "excluded from exact scoring ... but keep in denominator" (adjudication.json:23), which is a policy that must be encoded as typed fields.

### Inferences
Typed definitions (all are designed, not yet implemented). Let G be gold, O the evaluator output, per case i. Let N = all frozen cases; D = cases with G.class = DETERMINATE (answerable positive or negative); U = cases with G.class = UNKNOWN (gold abstain, with a reason); X = cases whose input lies outside the evaluator's declared input contract (reported as `input_unsupported`, never silently dropped).
- `answered(i)` = O.status not in ABSTAIN_*. 
- `coverage_all = |answered| / N`; `coverage_determinate = |answered over D| / |D|`; `answered_risk = |answered and wrong| / |answered|` (wrong = status or polarity mismatch); report a risk-coverage pair, never coverage alone (Geifman and El-Yaniv; Kamath et al.).
- Abstention, typed: `correct_abstain` = O abstains AND G.class=UNKNOWN AND O.reason matches G.reason (strict) or reason family (lenient, reported separately). `incorrect_abstain` = O abstains AND G.class=DETERMINATE. `missed_abstain` = O answers AND G.class=UNKNOWN. Abstain reasons are split into `EXPECTED_UNKNOWN` (source silent, temporal limit, out-of-scope per gold) vs `UNSUPPORTED_INPUT` (the evaluator's input contract cannot consume the fact). The latter is never counted as a correct abstain, even when it happens to coincide with a gold unknown, unless the evaluator itself emits the reason.
- `false_affirmative(i)` = O.polarity = POSITIVE AND G.polarity in {NEGATIVE, UNKNOWN, OUT_OF_SCOPE, PRELAUNCH}. Independent of citations. Separately `affirmative_wrong_citation` = both positive and G.polarity POSITIVE but cited set not equal controlling set.
- Citation completeness: `cite_recall = |cited ∩ controlling| / |controlling|`, `cite_precision = |cited ∩ controlling| / |cited|` (cited minus declared context), `cite_complete = cite_recall = 1`. `joint_exact = status_match AND cited_controlling == G.controlling` (both directions). `joint_complete = status_match AND cite_recall = 1`. All at clause-ID granularity, not page-section.
- `wrong_version_affirmative` = O.polarity POSITIVE AND O.applied_version != G.governing_version. `wrong_version_any` = O cites any clause whose version differs from G.governing_version (positive or negative). `wrong_scope_affirmative` = O.polarity POSITIVE AND O.applied_scope != G.governing_scope, over scope in {STATEWIDE_2PLUS2, INSTITUTION_PARTNER, RESTRICTED_MAJOR}.

### Gaps
- ALCE's exact definitions of citation recall and precision (NLI-based, per statement) were not retrieved: the arXiv abstract page does not state them, the PDF fetch returned compressed bytes I could not parse here (no pdftotext/pypdf), and the Anthology and GitHub fetches were blocked. My per-clause recall/precision above is an adaptation by analogy to the abstract's "citation quality" axis, not a reproduction of ALCE's formula.
- No source found that defines a "joint exact" metric under that name; it is this project's term.

## 2. Minimal typed evaluator candidate spec (designed, no implementation)

### Takeaway
One public contract `evaluate(fact) -> Output` with enumerated scope, five dated fields and an abstain-reason enum, clause-level citation IDs, and a forced latest-only baseline living in a separate diagnostic module that cannot be invoked through the public function.

### Cited Findings
- The current public function carries the diagnostic as a flag: `audit(case, latest=False)` (versions.py:47), with `version = "spring-2027" if latest else term` (versions.py:51) and `"dec-2026" if latest else term` (versions.py:73). The scoring path calls it with `latest=method == "latest_only"` (evaluation.py:166). The baseline therefore shares code and the scored contract.
- The current input contract is untyped dict fields keyed by lane (`INPUT_FIELDS`, evaluation.py:20-23); mismatched fields cause a skip outside the evaluator (evaluation.py:155-156).
- The term enums are closed: `CLAS_TERMS = ("fall-2026","spring-2027","unknown")`, `ROUTE_TERMS = ("spring-2025","fall-2025","dec-2026","unknown")` (versions.py:8-9). Summer 2025, Fall 2028 and "as of observation date" have no representation, which is why the blind packet's IRSC cases were skipped (scripts/florida_blind_results.py:28-34).
- The adjudicator separates dates: IRSC page `datePublished 2025-09-23`, `dateModified 2026-07-01`, observation 2026-12-06, and "no source gives an effective term" (adjudication.json:13, :55); UF CLAS page has no date metadata (adjudication.json:12). The packet already carries `issuer_published_date`, `observed_utc`, `current_terms_only` (docs/florida-results-blind-2026-12-06.json sources). These map directly to typed fields.
- Temporal-QA literature treats the question's time and the evidence's time as separate inputs: SituatedQA conditions answers on an asked-at time ([arXiv:2109.06157](https://arxiv.org/abs/2109.06157)); TimeQA's hard split needs implicit time reasoning ([arXiv:2108.06314](https://arxiv.org/abs/2108.06314)).

### Inferences
Spec, as dataclass signatures in prose (designed only).

FactRecord (input; every field required, `null` only where noted, unknown is an explicit enum member, never an absent key):
- `case_id: str`
- `scope: Scope` enum {STATEWIDE_2PLUS2, INSTITUTION_PARTNER, RESTRICTED_MAJOR}. Plus `scope_subject: str` identifying the exact institution pair or program (for example `irsc->ucf` or `uf-clas-cs`). Out-of-contract subjects must produce `ABSTAIN_OUT_OF_SCOPE`, not a different institution's rule.
- Dates, each ISO `YYYY-MM-DD` or `YYYY-Tn` term code or `UNKNOWN`: `completion_date` (award or course completion, may be future), `evaluation_date` (the as-of date the question is asked), `observation_date` (when the source was captured), `effective_term` (the term the rule is claimed to govern, from the source; may be UNKNOWN), `publication_date` (issuer-declared, may be UNKNOWN), plus `target_entry_term`. Rule: observation and publication are never accepted as effective term. A completion after `evaluation_date` is a future-credential flag, not an awarded credential.
- `prior_award: PriorAward` enum {NONE, AA_AWARDED, AS_ARTICULATED, AS_OTHER, UNKNOWN} with `prior_award_date`.
- `aa_as_of_flag: bool | UNKNOWN` ("A.A. awarded as of evaluation_date").
- `course_facts: map[courseId -> {status, grade?, lab_component?}]` limited to fields the engine declares; any other supplied field is rejected with `ABSTAIN_UNSUPPORTED_INPUT` and the field name, by the evaluator.
- `source_snapshot_ids: list[str]` (the capture hashes the evaluator is permitted to read).

Output:
- `status: Status` enum, polarity-tagged: POSITIVE {MET, ROUTE_DOCUMENTED}, NEGATIVE {NOT_MET, NOT_IN_SCOPE_OF_ROUTE, PRELAUNCH_NOT_AVAILABLE, CREDENTIAL_OUTSIDE_ROUTE}, REFERRAL {TRANSITION_REVIEW}, ABSTAIN {ABSTAIN_UNKNOWN_VERSION, ABSTAIN_INSUFFICIENT_EVIDENCE, ABSTAIN_OUT_OF_SCOPE, ABSTAIN_TEMPORAL_LIMIT (asked term beyond sources), ABSTAIN_UNSUPPORTED_INPUT (+ `field`), ABSTAIN_SOURCE_CONFLICT}.
- `applied_version: str | null`, `applied_scope: Scope | null`.
- `cited_clause_ids: list[str]` at clause granularity, plus `context_clause_ids` (non-controlling, allowed, scored never as controlling). Registry must expose clause-level IDs (current registry has section-level IDs, policy/florida-versions.json).
- `claim_text_class` is not needed; status is an enum so no free-text matching.

GoldRecord (written by the labeler, never by the builder):
- `case_id`, `class: DETERMINATE | UNKNOWN`, `polarity: POSITIVE | NEGATIVE | UNKNOWN | OUT_OF_SCOPE | PRELAUNCH`, `expected_status: Status`, `expected_abstain_reason` (if UNKNOWN), `governing_version`, `governing_scope`, `controlling_clause_ids: set`, `context_clause_ids: set`, `source_snapshot_hashes`, `label_confidence: {firm, guidance}` (the adjudication distinguishes firm "must" from "typically" guidance, adjudication.json:74), `labeler_id`, `second_labeler_id`, `adjudication_note`.

Scoring rules (designed): compute every Section 1 metric from (O, G) only; report `N, |D|, |U|, |X|` explicitly; report `coverage_all`, `coverage_determinate`, `answered_risk`, `correct_abstain` (strict and family), `incorrect_abstain`, `missed_abstain`, `false_affirmative` by gold class, `affirmative_wrong_citation`, `cite_recall`, `cite_precision`, `joint_exact`, `wrong_version_affirmative`, `wrong_version_any`, `wrong_scope_affirmative`. UNKNOWN gold cases are scored for abstention and never for citations. Any case in X counts against `coverage_all` and is listed, never removed. Report exact binomial (Clopper-Pearson) intervals for every proportion and never pool across variant groups sharing a clause.

Public contract vs latest-only diagnostic:
- Public contract module exposes only `evaluate(FactRecord) -> Output`, with no version-override parameter. The target term comes only from `FactRecord`.
- Diagnostic module `diagnostics/latest_only` imports the same registry and the same clause logic through an internal function that accepts an explicit `forced_version`, and returns an Output tagged `diagnostic=True`. The report prints its results under a separate heading, only on cases where governing versions differ across the registry (otherwise the diagnostic is identical by construction, as HANDOFF.md:13 and the comparison note observe for the single scored case, which targeted the latest modeled term).
- Acceptance check for separation: `grep -n "latest" <public module>` returns nothing; a test calls `evaluate` with an extra `latest=True` keyword and expects `TypeError`; the scored report JSON schema has no `latest_only` key, the diagnostic JSON is a separate file with its own hash.
- Diagnostic must be run only over cases tagged `temporally_discriminating` (the same facts would receive different governing versions), and its headline is `wrong_version_any` and not accuracy.

### Gaps
- No registry of clause-level IDs exists for all clauses in the frozen packet (`policy_clauses` in the blind packet is a separate list from versions.py's source IDs). Reconciling them is implementation work not done here.
- The 2+2 statewide lane (florida.py) uses a snapshot-only engine; whether to fold it into the typed contract or keep it as a separate scope handler is a design decision for the owner.

## 3. Separate blind holdout protocol (designed; no cases or predictions created)

### Takeaway
Freeze facts and sources before any evaluator output is produced, have a labeler who never sees builder rationale label first, hash every source capture into a content-addressed vault outside git, and promote only on pre-registered thresholds computed on cases the builder has never opened.

### Cited Findings
- The repo's current process produced a useful pre-output adjudication (adjudication.json:3-19) but the same repository records the limits: the one scored case repeats an old engine state (comparison.md, "Relation to existing cases"); case groups share policies; the run "cannot support an independent-case accuracy estimate" (comparison.md last section); the two earlier scored cases overlap curated inputs and are "not a held-out evaluation" (HANDOFF.md:42, :52).
- The frozen packet's own method note records the authorship isolation (`Authored without reading README.md, START.md, evaluator code/outputs ...`, docs/florida-results-blind-2026-12-06-method.md) and the reuse limit "public citation and paraphrase only" with raw bytes not committed (blind JSON sources[].reuse_status). Protocol must keep that restriction.
- Adjudicator found packet defects before scoring: GPA 2.63 not reproducible (adjudication.json:40), award-in-Spring-2027 and entry-in-Spring-2027 contradiction (:56), misclassified "typically" guidance as hard minimum (:74), and a missing required locator (:29). These show that a single labeling pass over facts the labeler did not author still needs a fixture-consistency check before freezing.
- Capture provenance is already hash-based in the repo (sha256 per source, byte_length, observed_utc, final_url; evaluation.py:57-68 enforces lowercase 64-hex digest equality, HTTP 200, no WAF marker, `final_url == url`), but the raw bytes live in `/tmp` and are not re-hashed (HANDOFF.md:42, :51).
- The adjudicator re-fetched six official pages and recorded `sha256_match: true` for each (adjudication.json:11-18), a pattern a second capture can reuse.
- Abstention benchmarks include outdated-information and unknown-answer categories explicitly ([AbstentionBench, arXiv:2506.09038](https://arxiv.org/abs/2506.09038)), supporting a holdout that has a deliberate unknown share.

### Inferences
Roles (all different identities; recorded in a signed-by-hash roster file): Builder (writes evaluator, never sees holdout facts or labels), Case Author (writes synthetic facts from public sources), Labeler A and Labeler B (label independently from sources only), Freezer (a person or script distinct from Builder who computes hashes and commits the freeze), Runner (executes the evaluator once).

Sequence (every step leaves a physical artifact):
1. Pre-registration commit: this metric list, thresholds, N, stopping rules, the evaluator commit hash and policy-registry hash. No holdout content in it.
2. Source capture: Case Author fetches public pages by plain GET (no auth, no WAF bypass), stores raw bytes in a content-addressed vault outside the repo and outside `/tmp` (for example a local directory named by hash), commits only a manifest of `{url, final_url, http_status, byte_length, sha256, observed_utc, content_type, issuer_published_date_if_any}`. Check: `shasum -a 256 <vault>/<hash>` equals the manifest digest for every row. Image-only PDFs are listed as `unreadable` and cannot be controlling.
3. Case authoring: facts synthetic only, from the typed FactRecord schema. Case Author writes facts and the intended temporal axis, not expected outputs. A fixture-consistency script (dates ordering, GPA recomputation from listed grades, award before entry) must pass; this addresses the defects the adjudicator found.
4. Label before output: Labelers A and B receive only the manifest, the raw captures and the FactRecords. They do not receive evaluator code, outputs, prior case labels, builder or author rationale, or the `why_or_why_unknown` text. Each writes a GoldRecord. Disagreement is resolved by a third read; both original labels are retained. Report inter-labeler agreement on status and on controlling-clause set.
5. Freeze: Freezer commits `{FactRecords, manifest, GoldRecords}` and records the single SHA-256 of a canonical JSON bundle plus the git commit. Gold is stored apart from facts and withheld from Runner until the output file is hashed.
6. Run: Runner executes the pinned evaluator commit exactly once on FactRecords only and writes `outputs.json`; its hash is recorded before gold is opened. Then the scorer runs. Latest-only diagnostic runs afterward, separately.
7. Report: all Section 1 metrics with exact intervals, per variant group and pooled, listing all X cases.

Leakage controls: the evaluator and registry hashes are pre-registered; no case or gold text may appear in the repo, tests, fixtures or docs before the freeze; no iterating after seeing results (a fix creates a new evaluator version and requires a new, disjoint holdout; the used set becomes a regression set); case authors must not reuse clause locators or inputs that appear in existing regression or retrieval fixtures (check by a script comparing canonical fact hashes and clause sets); no model-generated facts conditioned on the evaluator outputs; the 11 frozen blind-results cases and the 30-case manifest are now seen and must be excluded from any holdout.

Size and stopping rules (designed, estimates not measurements): with exact binomial intervals, 0 failures in n trials gives an upper 95% bound of about 3/n (rule of three, general statistical fact, not a repo result); so to claim a false-affirmative rate below 10% needs about 30 gold-non-positive cases, and below 5% about 60. Proposed minimum: at least 60 cases total, at least 20 per scope (STATEWIDE_2PLUS2, INSTITUTION_PARTNER, RESTRICTED_MAJOR), at least 20 UNKNOWN (including temporal-limit and out-of-scope), at least 20 temporally discriminating pairs (same facts, different governing version), no more than 5 cases per shared clause. Stop rules: one run per frozen set; stop on any hard-gate failure (one false affirmative on gold PRELAUNCH or OUT_OF_SCOPE, or one wrong-scope affirmative) and fix under a new version; do not extend N after seeing results; do not drop X cases.

What counts as a promotion (designed): promote the evaluator to "validated on a blind synthetic-fact holdout for these scopes" only if, on the frozen set, (a) `false_affirmative` = 0 with upper 95% bound reported, (b) `wrong_scope_affirmative` = 0 and `wrong_version_affirmative` = 0, (c) `coverage_determinate` and `answered_risk` meet thresholds written in the pre-registration, (d) `joint_exact` over answered determinate cases meets its pre-registered threshold, (e) at least 2 labelers agreed on at least the pre-registered share, (f) every manifest hash re-verifies. Anything else is reported as "measured on holdout, not promoted". No claim about real applicants, admission, advising correctness or résumé impact follows from a promotion; all student facts are synthetic.

### Gaps
- Number of independent labelers available, and whether an external advisor can review, is not known; the repo rules forbid contacting anyone without item-level approval, so a second labeler must be approved by the owner.
- Whether Terms of use permit longer-term local retention of captured pages is unresolved beyond the packet's "public citation and paraphrase only" note; the vault must stay local and uncommitted.
- Thresholds in (c) and (d) are not set here; they need the owner's tolerance and should be fixed before the freeze.

## 4. Disposition of each review/roast issue visible in HANDOFF.md, comparison.md and adjudication.json

### Takeaway
Most issues should be fixed in the typed evaluator and tested on a new holdout; three should be rejected as framings (treating the 11-case run as a benchmark, generalizing the single-case adapter, counting adapter skips as evaluator abstentions); source-side items (OCR of board minutes, publication dates) stay deferred.

### Cited Findings
Each row: issue (source), disposition, reason, physical acceptance check, remaining risk. Checks are commands or file/hash checks; none has been run beyond the reproduction noted at the top.

1. Only 1 of 11 cases fits the engine; sole comparable case repeats old `p02` and cannot show a temporal difference (HANDOFF.md:13; comparison.md first paragraph, "Relation to existing cases").
   - Fix, via the typed FactRecord and holdout (Sections 2-3); reject using the 11-case result as an accuracy estimate.
   - Reason: no inference about term selection is possible from one case at the latest modeled term.
   - Check: holdout report prints `N, |D|, |U|, |X|` and `temporally_discriminating >= 20`; `jq '[.cases[]|select(.input_unsupported)]|length'` on the report equals the listed X count.
   - Risk: authors may still write facts the engine cannot consume; X is reported, so it shows but is not eliminated.

2. Joint exact 0/1 because the clause map is one-to-one against a two-clause gold (scripts/florida_blind_results.py:38-40, :77; adjudication.json:31; comparison.md "Comparison and mapping").
   - Fix: clause-level registry IDs and a many-to-many mapping validated by test.
   - Reason: the 0/1 is unreachable-by-construction, not a behavior measurement.
   - Check: a registry-lint script asserts every gold `controlling_clause_ids` exists in the registry and that, for each gold case, some admissible input could produce a full match (reachability test); `python3 -B -m unittest` includes it.
   - Risk: clause granularity is a judgment; labelers and registry authors may disagree on splitting.

3. Adapter, not evaluator, abstains on 10/11 and the "2/2 expected unknowns abstained" is by construction (scripts/florida_blind_results.py:23-36, :70, :109; comparison.md table row "Expected unknown, abstained at adapter").
   - Fix: evaluator emits `ABSTAIN_UNSUPPORTED_INPUT(field)` or the gold-matching reason itself. Reject counting adapter skips as correct abstains.
   - Check: scorer asserts `correct_abstain` rows have `O.reason` produced by `evaluate()`; `grep -n "inputs is None" <scorer>` returns nothing.
   - Risk: an evaluator that abstains on everything it cannot parse could inflate correct-abstain; mitigated by reporting `coverage_determinate` and `incorrect_abstain` together.

4. Coverage denominators differ between `evaluation.py` and the script (evaluation.py:187-193 vs scripts/florida_blind_results.py:70, :104).
   - Fix: single scorer module with `coverage_all` and `coverage_determinate`.
   - Check: one function defines coverage; `grep -rn "coverage" *.py scripts/*.py` shows one definition; a test with a skipped row asserts both numbers.
   - Risk: legacy reports with the old denominators remain in docs and could be quoted; label them superseded.

5. Coverage rises when forced to answer (HANDOFF.md:53: 14/30 scoped vs 19/30 latest-only) so coverage alone rewards the wrong behavior.
   - Fix: always pair coverage with `answered_risk` and `wrong_version_any`.
   - Check: report schema requires the pair; a test rejects a report with coverage but no risk.
   - Risk: with few answered cases, risk intervals are wide.

6. "False affirmative" is defined by not-exact, mixing wrong citations with wrong polarity (evaluation.py:124, :226; script :88).
   - Fix: gold-polarity definition plus separate `affirmative_wrong_citation`.
   - Check: unit tests for the four cases (gold negative answered positive; gold unknown answered positive; gold positive with wrong citation; correct positive) each land in exactly one bucket.
   - Risk: depends on labelers assigning polarity correctly; "narrowed" gold needs typed polarity, not free text.

7. Wrong-version counted only for positive outputs (evaluation.py:175; versions.py:123; HANDOFF.md:52 negative-under-wrong-clause).
   - Fix: add `wrong_version_any` and keep the positive-only count as a subset.
   - Check: a test with Fall facts forced to the Spring clause yields `wrong_version_any = 1` and `wrong_version_affirmative = 0`.
   - Risk: "governing version" in gold is itself uncertain when effective terms are unpublished (adjudication.json:55).

8. Latest-only diagnostic is a parameter of the scored function (versions.py:47, :51, :73; evaluation.py:166).
   - Fix, per Section 2.
   - Check: `evaluate(fact, latest=True)` raises `TypeError`; `grep -n latest <public module>` empty; diagnostic output is a separate hashed file.
   - Risk: diagnostic and public code could drift; mitigate by sharing the clause-logic function and testing equality when `forced_version` equals the fact's own version.

9. Scope is only DirectConnect origin; statewide 2+2 and restricted major not typed (evaluation.py:163; florida.py:7, :75-79; blind packet IRSC-05 skipped at the limited-access boundary).
   - Fix: `Scope` enum with `scope_subject`. Defer folding florida.py's snapshot-only engine until a second dated source exists.
   - Check: holdout has at least 20 cases per scope; scorer prints per-scope tables.
   - Risk: restricted-major rules are program-specific; only UF CLAS CS is source-backed here.

10. Observation, publication and effective dates conflated; UF CLAS page is undated; IRSC `dateModified` missing from the packet (adjudication.json:12-13, :55, :73; HANDOFF.md:42; versions.py:21 CUTOFF).
    - Fix: five typed date fields and a rule that observation/publication are not effective term. Defer any claim about what a student saw before 2026-12-06 (no archived capture exists in the repo).
    - Check: schema validation rejects `effective_term` equal to an observation date unless the source states it; manifest has `issuer_published_date` and `date_modified` columns.
    - Risk: a Wayback or issuer archive may or may not exist; not checked here.

11. Source captures live in `/tmp`, and the guard checks metadata only (HANDOFF.md:42, :51).
    - Fix: content-addressed local vault outside git and outside `/tmp`, plus a re-hash step in CI-like local test.
    - Check: `while read h; do [ "$(shasum -a 256 vault/$h | cut -d' ' -f1)" = "$h" ] || echo BAD $h; done < manifest_hashes.txt` prints nothing.
    - Risk: reuse terms for retained bytes are unverified; keep local, uncommitted.

12. Label overlap and non-held-out status (HANDOFF.md:42, :52: scored cases overlap curated inputs; builder wrote the registry and the labels were reconciled by the integration owner).
    - Fix, new disjoint holdout with separate roles; keep the old cases as a regression set only. Reject the "2/2 vs 1/2" pair as a benchmark claim.
    - Check: script compares canonical fact hashes of the holdout to `policy/florida-regressions.json`, the 30-case manifest and the 11-case packet; overlap count must be 0.
    - Risk: shared clauses make near-duplicates; capped at 5 cases per clause.

13. Gold is partly free text or annotated prose and some fixtures are defective (adjudication.json:29, :37, :40, :45, :56, :74).
    - Fix: typed GoldRecord with enums; fixture-consistency script; two labelers. Defer inter-labeler agreement thresholds to the owner.
    - Check: JSON-schema validation of GoldRecords passes with no free-text status; GPA recomputation script reports 0 mismatches on the frozen set.
    - Risk: firm vs guidance typing is subjective; agreement is reported, not assumed.

14. Hard-coded one-case adapter (scripts/florida_blind_results.py:55-65 raises for any other case).
    - Reject generalizing it; replace by native FactRecords. Reason: per-case adapters let the author decide what the evaluator sees.
    - Check: the holdout runner reads FactRecords directly; `grep -n "short_id" scripts/` returns nothing in the new runner.
    - Risk: none beyond migration effort.

15. Provenance receipts in HANDOFF.md name a different worktree path and a claim of byte identity (HANDOFF.md:5, :10).
    - Fix: none needed for content; verified here that the five listed hashes match this checkout and the rerun is byte-identical. Defer the worktree-path claim as unverifiable from this checkout.
    - Check: `shasum -a 256` on the five files and `python3 -B scripts/florida_blind_results.py | cmp - docs/florida-results-comparison-2026-12-06.json` (measured here: match, identical).
    - Risk: the test count (65) and Node smoke results were not re-run here.

16. Unreadable image-only board minutes and unresolved IRSC start date within Fall 2025 (blind method note "Encounter & Access Gaps"; adjudication.json:46).
    - Defer. OCR would be a new public-read step that needs owner approval under the repo rules; until then these stay `ABSTAIN_UNKNOWN_VERSION`/`ABSTAIN_TEMPORAL_LIMIT` gold, not controlling evidence.
    - Check: manifest lists those PDFs as `unreadable`; no GoldRecord names them in `controlling_clause_ids`.
    - Risk: a prelaunch gold for Fall 2025 cannot be made firm.

### Inferences
- Items 2, 3, 4 and 6 together explain why the blind run reads as "safe" (zero unsafe yes) yet carries no evidential weight: the numerator is dominated by adapter skips and the single comparable case cannot exercise the temporal axis.
- Items 1, 12 and 13 mean any new accuracy number must come from the protocol in Section 3; nothing in the current repo supports an accuracy or improvement claim, and no user or résumé impact claim is supportable.

### Gaps
- I did not rerun the 65-test suite or the Node smoke test; the hash and rerun checks above are the only reproductions.
- I did not inspect `retrieval.py`, `policy/florida-retrieval-*.json` or the showcase code in depth, so retrieval-lane metrics (BM25 comparison) are not diagnosed here.
- No published source was found that standardizes metrics for this exact task (typed policy-clause citation with effective-term qualification); the design combines selective-prediction, citation-quality and temporal-QA ideas by analogy.
