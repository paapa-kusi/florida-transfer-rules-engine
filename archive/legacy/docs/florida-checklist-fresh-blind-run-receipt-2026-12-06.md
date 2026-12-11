# Fresh Florida checklist blind-run receipt

The run used seven synthetic applicant records in their original order, FC-20261206-01 through FC-20261206-07. The packet creation timestamp is 2026-12-06T08:03:00Z. The adapter was written and its input mapping checked before the first native prediction. Correctness scoring is pending with the separate scorer.

## Version and file pins

Candidate checkout HEAD before reading project files or editing was `8cda7b8828daf7e600d5c3ab89e305b9c1facc18` after a local detached switch in the isolated runner worktree. The comparator was `36b0e93e78d33787f131158659f68b8f29bb7cbf`. A local `git diff --exit-code` confirmed the old evaluator and registry were byte-identical at scoring base `8541833e844d6ad90eefd229f9d1097b1f1a680d`. Both runs imported the evaluator and registry extracted with `git archive` at their respective pins. The adapter checks both file digests before import.

| File | SHA-256 |
| --- | --- |
| [Fact packet](florida-checklist-fresh-facts-2026-12-06.json), copied byte for byte from `10c55645471b228cb30c266e7a3439be499adea3` | `be7bf47696048fb6b33e2b07d9b9dcc4119504e5c585d1fde3aa8a9091b8ee12` |
| [Adapter](../scripts/run_fresh_checklist_facts.py) | `afe832f8d8f3b7ac677c31343d1e082287d27ba02faa154678fdb22395acd7db` |
| Old `typed_policy.py` | `5dead19589f5fc47cbf35c558c27bf4ad78b9574556908dc0334bda7c986ef0a` |
| Old `policy/florida-typed-clauses.json` | `da5d896f001a7715b1138b0d086db3883b917a415bf207cd27c8912624e1b421` |
| Candidate `typed_policy.py` | `d02e5b6e98a04a5220847b6c78d6aa1f528eff0ad3b9911e84c83836ca6f63bf` |
| Candidate `policy/florida-typed-clauses.json` | `a1c6ba81d1cf1a1b765f85b8701388ba1f55cd1b06cc30c31698f612f76ccd93` |
| [Old prediction record](florida-checklist-fresh-predictions-old-2026-12-06.json) | `9f8a590a066af118bf50a9485a4c5c996081d03b33707037741333d5278a39a3` |
| [Candidate prediction record](florida-checklist-fresh-predictions-new-2026-12-06.json) | `f91a6492172b0951c8e49e77fb142e822775f723e6620e716fbfa68439e2b9b2` |

## Workflow checks

- [Independent review](../.omp/skills/independent-review/SKILL.md). Accepted for raw-output freeze after checking the clean starting checkout, the evaluator paths, the input mapping, and byte reproducibility. The saved outputs carry the same mapped input, source binding, case IDs, order, question scope and exact times across both versions. Label artifacts and adjudication were outside this run.
- [Source evidence gate](../.omp/skills/source-evidence-gate/SKILL.md). Accepted as a synthetic evaluation fixture with public citations. Checked the pinned fact bytes and the two publishers' URLs, section locators, authority descriptions, publication and observation fields, and citation-only reuse status as recorded in the packet. The original HTML bytes were outside this run. The adapter binds packet sources to existing registry clauses by publisher URL and checks date agreement while retaining both capture hashes. The pinned registry represents a different capture of each URL. No byte-exact claim about HTML or independent source validation follows from this run.
- [Plan, test, build](../.omp/skills/plan-test-build/SKILL.md). Ran 36 targeted development tests covering cutoff fields, source visibility, observation-date questions, cutoff bypasses, and checklist alternatives. All passed on Python 3.13.5. Checked the mapped cases before prediction, ran each evaluator twice, and verified byte equality with `cmp`.

## Native contract and time handling

The adapter keeps the full residential selected pre-transfer checklist and both lecture/lab alternatives for each physics level. Omitted course codes and explicitly unrecorded components map to unknown. The supplied track name leaves the other track's courses unknown. The IRSC question maps to `PARTNER_ROUTE` for the Spring 2026 target entry term. The A.A. is represented as a completed award, with month and term unknown, so the record supplies no award date at the historical cutoff. The limited-access claim is outside this question and program access is unknown.

The native schemas accept calendar dates. The adapter retains the exact UTC instants in each prediction record and projects to dates only at the native interface. In the April UF case, the undated December HTML is a later observation. In the IRSC case, the UCF article's published and modified instants precede the October cutoff, and its capture was observed over a year later. Each subject's scoped registry contains only clauses for the packet URL, including the later observation where present, so the native code applies its own cutoff and retains exact native reasons and qualifiers. The adapter leaves the unscored observation-sensitivity field as returned by the evaluator.

The old checklist question is absent from the native `Question` enum. The six entries are adapter-level unsupported inputs, with no substituted Physics II question. The old IRSC constructor receives the same date as `evaluation_date`, since it has no independent evidence cutoff and both dates coincide. The old schema also lacks the empty, inapplicable checklist field for that case. Its constructor rejects the truthful later observation date with `ValueError: observation_date cannot follow evaluation_date`. That is a constructor result before evaluation, distinct from an evaluator abstention.

## Measured execution counts

| Pinned evaluator | Case records | Native outputs | Unsupported question | Native constructor rejection |
| --- | ---: | ---: | ---: | ---: |
| Old | 7 | 0 | 6 | 1 |
| Candidate | 7 | 7 | 0 | 0 |

Candidate raw statuses were one `MET`, one `NOT_MET`, and five `ABSTAIN`. The abstention reasons were four `INSUFFICIENT_EVIDENCE` and one `TEMPORAL_LIMIT`. Two native outputs carried controlling clauses and one carried a context clause. All seven observation-sensitivity fields were null. The prediction files retain every raw field. The old API returned zero statuses, so its input limitations provide no paired correctness comparison.

## Reproduction

From the run checkout, set `old_rev` and `new_rev` to the full hashes above. Extract only the two files per revision to separate local temporary directories, then run the same adapter twice per revision.

```sh
run_tmp=$(mktemp -d)
mkdir "$run_tmp/old" "$run_tmp/new"
git archive "$old_rev" typed_policy.py policy/florida-typed-clauses.json | tar -xf - -C "$run_tmp/old"
git archive "$new_rev" typed_policy.py policy/florida-typed-clauses.json | tar -xf - -C "$run_tmp/new"
for kind in old new; do
    if [ "$kind" = old ]; then rev="$old_rev"; else rev="$new_rev"; fi
    python3 -B scripts/run_fresh_checklist_facts.py --engine-root "$run_tmp/$kind" --revision "$rev" > "$run_tmp/$kind.first.json"
    python3 -B scripts/run_fresh_checklist_facts.py --engine-root "$run_tmp/$kind" --revision "$rev" > "$run_tmp/$kind.repeat.json"
    cmp "$run_tmp/$kind.first.json" "$run_tmp/$kind.repeat.json"
    cmp "$run_tmp/$kind.first.json" "docs/florida-checklist-fresh-predictions-$kind-2026-12-06.json"
done
```

The separate scorer can now use the frozen predictions and their hashes.
