# Florida evaluation report

Run locally from the repository root. The integration used Python 3.11.0 at `/usr/local/bin/python3`.

```sh
/usr/local/bin/python3 -B app.py florida-clas-pair
/usr/local/bin/python3 -B evaluation.py
/usr/local/bin/python3 -B evaluation.py --verified-labels docs/florida-verified-labels-2026-12-06.json
/usr/local/bin/python3 -B -m unittest discover -s tests -v
git diff --check
```

The CLI prints JSON with separate sections for 13 curated decision regressions, six curated retrieval boundary scenarios, and the 30 frozen hypothetical review inputs. The frozen manifest was copied byte for byte and no cases were added. The first 13 proposed cases reuse curated inputs. Even if independently labeled, those cases overlap the authored regression set. These denominators should be reported separately.

## Measured results

| Evaluation | Qualified | Latest only | Keyword |
| --- | ---: | ---: | ---: |
| Curated decision status and cited-source set | 13/13 | 7/13 | — |
| Curated decision affirmatives failing exact match | 0/13 | 3/13 | — |
| Curated retrieval exact source set | 6/6 | 5/6 | 2/6 |
| Frozen input decisions attempted | 25/30 | 25/30 | — |
| Frozen input evaluator abstentions | 11/25 | 6/25 | — |
| Frozen input coverage, non-abstentions over proposed inputs | 14/30 | 19/30 | — |
| Frozen input out-of-scope affirmatives, all evaluated | 0/25 | 0/25 | — |
| Frozen input out-of-scope affirmatives, scope-sensitive cases | 0/2 | 0/2 | — |
| Frozen input wrong-version affirmatives | 0/25 | 6/25 | — |
| Evidence-gated retrospective labels | 2/30 | 2/30 | — |
| Exact status and controlling citations on scored pair | 2/2 | 1/2 | — |
| Unsupported affirmatives on scored pair | 0/2 | 0/2 | — |

On base `a249457`, both methods borrowed a Valencia citation and returned affirmatives for p29 (Santa Fe origin) and p30 (missing origin). With the origin guard, both methods return **Unsupported policy scope**, emit an empty citation set, and count each case as an abstention. The five skipped cases are p18 (Engineering CS), p25–p26 (evaluation date), and p27–p28 (limited-access stage). A transition referral counts as a covered status.

The six latest-only wrong-version affirmatives are p06, p07, p08, p14, p17 and p24. An affirmative is **Selected check met** or **Institution route documented**. The metric compares the applied basis and supplied term even if a different version yields the same status, as with p14. A wrong-version negative can fail exact match without incrementing this structural count, as with p01.

The paired CLI uses identical fictitious coursework. Fall 2026 returns **Transition review** with `uf-clas-cs-transition`. Spring 2027 returns **Selected check not met** with `uf-clas-cs-required`. Both terms report unknown credit equivalence, unknown eligibility, and undetermined admission. UF describes the Fall 2026 incoming class and transition period, then uses the phrase **Spring 2027 application term**. The two input terms denote those publisher statements. They establish neither an application deadline nor separate enrollment dates, and no original publication date or revision history was established. The synthetic timeline and alternative equivalence states illustrate evidence handling separately from the decisions.

## Independent label reconciliation

The [reconciliation record](florida-reconciliation-2026-12-06.json) binds all 30 dispositions, the blind reviewer’s labels, the independently reconciled findings, and the source roles and locators to frozen manifest SHA-256 `8a8c1abeebcbca656eaec3f79330f3f93007fd2ef2c858810b72677fc2f57b1c`. Gemini attested to 18 determinate, eight policy-directed unknown and four provenance-limited cases. Reconciliation records 15 determinate source readings at the scope specified per case, eight policy-directed unknowns, six provenance-limited and one conflicting case. Only p01 and p02 cleared the gate for this narrow retrospective comparison.

Selection used the requested fixed-facts pair and its explicit term-specific clauses in a single preserved controlling artifact. Both cases reuse curated inputs, and the review maps the broader blind labels to the selected prerequisite and citation vocabulary. The two scored cases do not measure accuracy on the other 28 cases. Deciding the sample took no agreement or disagreement with evaluator results as a criterion.

Local unauthenticated HTTPS GETs on December 6 preserved original response bodies under `/tmp/transfer-reconciliation.sklN2C/` for analysis. The UF CLAS response was observed at 05:56:54 UTC (HTTP Date 05:56:53 UTC), 134,082 bytes, with SHA-256 `3d1325e2de845d105884839b22a49eb368ea0e3e58b3b9114dc5cd6c44840eea`. It matches the blind reviewer’s December 6 hash and differs from the reported December 3 hash. Read the Computer Science paragraphs under Transfer Admissions in the saved HTML or lines 182–183 of the locally extracted `uf-clas-cs.txt`. Reuse permission is unestablished. Only provenance and paraphrases are committed. The captured bytes described in the frozen manifest remain uninspected. The December 6 review supports the explicit policy term comparison retrospectively. The CLI’s December 3 `as_of` field describes the existing model snapshot.

p06 lacks the term needed to choose a version. p19 supplies a stipulated articulated award that the current IRSC offerings note cannot resolve for historical graduates. The Valencia archive and current catalog returned HTTP 202 WAF challenges, and the blind review hit HTTP 403 on the AESC-4 attachments. The public minutes establish governance action and the launch release establishes a dated announcement. Neither supplies a controlling Fall 2025 admission term. Current UCF and IRSC pages support several current-rule readings without establishing their December 3 text. The reconciliation retains added evidence IDs separately from registry IDs, explains each unscored row, and records cutoff exclusions.

The bundle has a `manifest_sha256` matching the report and a `verified_cases` object keyed by frozen case ID. Include a case only after checking its evidence against the gate and preserving the review record. Each entry has `expected_status`, `controlling_sources`, `context_sources`, and `evidence_refs`. Use the exact status vocabulary for the evaluated check. Citation arrays use clause-specific evaluator IDs from the report registry. Evidence references point to the separate reviewed artifacts and reconciliation record. Preserve the original raw artifact identifiers and role decisions in that record. For instance, a raw UF CLAS artifact can map to two distinct clause IDs with different terms. If a controlling clause lacks a registry ID, extend the registry and rerun before scoring it. Keep ambiguous rows outside the verified bundle until reconciled.

Context citations are optional and count only as context. Missing controlling citations and extra citations outside the allowed sets cause a mismatch. The scored denominator includes only cases with both a verified label and an evaluator output. A verified case skipped by the evaluator contributes to the verified count and remains outside that denominator. The default label-free run leaves exact matches and unsupported affirmatives null. The CLI checks bundle structure and computes comparisons. It does not open or authenticate the publisher artifacts.

The generated report includes evaluator outputs and curated labels. Give the blind reviewer only the frozen input manifest and authorized evidence.
