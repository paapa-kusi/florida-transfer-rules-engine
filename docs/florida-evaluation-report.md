# Florida evaluation report

Run locally from the repository root. The integration used Python 3.11.0 at `/usr/local/bin/python3`.

```sh
/usr/local/bin/python3 -B app.py florida-clas-pair
/usr/local/bin/python3 -B evaluation.py
/usr/local/bin/python3 -B -m unittest discover -s tests -v
git diff --check
```

The CLI prints JSON with separate sections for 13 curated decision regressions, six curated retrieval boundary scenarios, and the 30 frozen hypothetical review inputs. The frozen manifest was copied byte for byte and no cases were added. The first 13 proposed cases reuse curated inputs. Even if independently labeled, those cases overlap the authored regression set. These denominators should be reported separately.

## Observed after the origin guard

| Evaluation | Qualified | Latest only | Keyword |
| --- | ---: | ---: | ---: |
| Curated decision status and cited-source set | 13/13 | 7/13 | — |
| Curated decision affirmatives failing exact match | 0/13 | 3/13 | — |
| Curated retrieval exact source set | 6/6 | 5/6 | 2/6 |
| Frozen input decisions attempted | 25/30 | 25/30 | — |
| Frozen input evaluator abstentions | 11/25 | 6/25 | — |
| Frozen input coverage, non-abstentions over proposed inputs | 14/30 | 19/30 | — |
| Frozen input out-of-scope affirmatives | 0/25 | 0/25 | — |
| Independently verified cases | 0/30 | 0/30 | — |
| Independent exact status and controlling citations | null | null | — |
| Unsupported affirmatives against independent labels | null | null | — |

On base `a249457`, both methods borrowed a Valencia citation and returned affirmatives for p29 (Santa Fe origin) and p30 (missing origin). With the origin guard, both methods return **Unsupported policy scope**, emit an empty citation set, and count each case as an abstention. The five skipped cases are p18 (Engineering CS), p25–p26 (evaluation date), and p27–p28 (limited-access stage). A transition referral counts as a covered status.

The paired CLI uses identical fictitious coursework. Fall 2026 returns **Transition review** with `uf-clas-cs-transition`. Spring 2027 returns **Selected check not met** with `uf-clas-cs-required`. Both terms report unknown credit equivalence, unknown eligibility, and undetermined admission. The report records the public advising page's observation date as December 3, 2026. Its effective date, archive history, and subsequent revisions remain unverified. The timeline events and alternative equivalence settings are synthetic fixtures.

## Independent label reconciliation

The freeze manifest records published locations and reported capture metadata. The report checks the local manifest hash, IDs and input equality against the proposal, including links to reused curated inputs. The captured publisher artifacts were not accessed or verified in this slice. A board action, announcement, and observation date each have a different role from a policy effective date. Current partner information cannot by itself establish historical membership.

Blind labels are pending in this checkout. After the reviewer records labels independently, the integration owner can reconcile them into a local JSON bundle and run the following command.

```sh
/usr/local/bin/python3 -B evaluation.py --verified-labels /path/to/local-reconciled-labels.json
```

The bundle has a `manifest_sha256` matching the report and a `verified_cases` object keyed by frozen case ID. Include a case only after checking its evidence against the gate and preserving the review record. Each entry has `expected_status`, `controlling_sources`, `context_sources`, and `evidence_refs`. Use the exact status vocabulary for the evaluated check. Citation arrays use clause-specific evaluator IDs from the report registry. Evidence references point to the separate reviewed artifacts and reconciliation record. Preserve the original raw artifact identifiers and role decisions in that record. For instance, a raw UF CLAS artifact can map to two distinct clause IDs with different terms. If a controlling clause lacks a registry ID, extend the registry and rerun before scoring it. Keep ambiguous rows outside the verified bundle until reconciled.

Context citations are optional and count only as context. Missing controlling citations and extra citations outside the allowed sets cause a mismatch. The scored denominator includes only cases with both a verified label and an evaluator output. A verified case skipped by the evaluator contributes to the verified count and remains outside that denominator. With zero scored cases, exact matches and unsupported affirmatives are both null. The CLI checks the bundle structure and computes comparisons. The integration owner remains responsible for verifying the artifacts and reviewer independence.

The generated report includes evaluator outputs and curated labels. Give the blind reviewer only the frozen input manifest and authorized evidence.
