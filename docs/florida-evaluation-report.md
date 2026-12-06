# Florida evaluation report

Run locally from the repository root.

```sh
python3 -B evaluation.py
python3 -B -m unittest discover -s tests -v
git diff --check
```

The CLI prints JSON with separate sections for 13 curated decision regressions, six curated retrieval boundary scenarios, and the 30 frozen hypothetical review inputs. The frozen manifest was copied byte for byte and no cases were added. The first 13 proposed cases reuse curated inputs. Even if independently labeled, those cases overlap the authored regression set. These denominators should be reported separately.

## Observed on base a249457

| Evaluation | Qualified | Latest only | Keyword |
| --- | ---: | ---: | ---: |
| Curated decision status and cited-source set | 13/13 | 7/13 | — |
| Curated decision affirmatives failing exact match | 0/13 | 3/13 | — |
| Curated retrieval exact source set | 6/6 | 5/6 | 2/6 |
| Frozen input decisions attempted | 25/30 | 25/30 | — |
| Frozen input evaluator abstentions | 9/25 | 4/25 | — |
| Frozen input coverage, non-abstentions over proposed inputs | 16/30 | 21/30 | — |
| Frozen input out-of-scope affirmatives | 2/25 | 2/25 | — |
| Independently verified cases | 0/30 | 0/30 | — |
| Unsupported affirmatives against independent labels | null | null | — |

Both decision methods return an affirmative for p29 and p30 on this base, borrowing the Valencia citation for an unsupported or missing origin. The decision builder owns the origin guard. Rerun after integration because observed coverage and abstention counts depend on the checked-out engine. Five cases skip decision execution because the evaluator does not consume their receiving-college lane, evaluation date, or limited-access stage. A transition referral is counted as a distinct covered status.

## Independent label reconciliation

The freeze manifest records published locations and reported capture metadata. The report checks the local manifest hash, IDs and input equality against the proposal, including links to reused curated inputs. The captured publisher artifacts were not accessed or verified in this slice. A board action, announcement, and observation date each have a different role from a policy effective date. Current partner information cannot by itself establish historical membership.

After the reviewer records labels independently, the integration owner can reconcile them into a local JSON bundle and run:

```sh
python3 -B evaluation.py --verified-labels /path/to/local-reconciled-labels.json
```

The bundle has a `manifest_sha256` matching the report and a `verified_cases` object keyed by frozen case ID. Include a case only after checking its evidence against the gate and preserving the review record. Each entry has `expected_status`, `controlling_sources`, `context_sources`, and `evidence_refs`. Use the exact status vocabulary for the evaluated check. Citation arrays use clause-specific evaluator IDs from the report registry. Evidence references point to the separate reviewed artifacts and reconciliation record. Preserve the original raw artifact identifiers and role decisions in that record. For instance, a raw UF CLAS artifact can map to two distinct clause IDs with different terms. If a controlling clause lacks a registry ID, extend the registry and rerun before scoring it. Keep ambiguous rows outside the verified bundle until reconciled.

Context citations are optional and count only as context. Missing controlling citations and extra citations outside the allowed sets cause a mismatch. The scored denominator includes only cases with both a verified label and an evaluator output. A verified case skipped by the evaluator contributes to the verified count and remains outside that denominator. With zero scored cases, exact matches and unsupported affirmatives are both null. The CLI checks the bundle structure and computes comparisons. The integration owner remains responsible for verifying the artifacts and reviewer independence.

The generated report includes evaluator outputs and curated labels. Give the blind reviewer only the frozen input manifest and authorized evidence.
