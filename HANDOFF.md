# Transfer Pathway Auditor handoff

The local candidate is ready for coordinator integrity review. Its reviewed product baseline is `e1bd7bcdcebb1aefa00976331f3867d2f99f4b87`. Use hypothetical coursework. The demo evaluates documented pathway and prerequisite checks within their modeled scope. Admission and credit equivalence require separate review.

## Run locally

Open [the static showcase](showcase/index.html) directly from disk, or run these commands from the repository root.

```sh
python3 -B app.py --help
python3 -B app.py florida-clas-pair
python3 -B app.py florida-directconnect --origin irsc --term dec-2026 --credential as-other
```

## Verify locally

```sh
python3 -B -m unittest discover -s tests
python3 -B showcase/export.py --check
node showcase/test.mjs
git diff --check e1bd7bcdcebb1aefa00976331f3867d2f99f4b87 HEAD
```

Python 3.13.5 and Node v23.6.1 passed all 206 tests, export freshness, and the Node UI smoke check. The three pinned prediction outputs and three committed score/comparison outputs matched byte for byte on two passes. The [rulings](archive/overnight/RULINGS.md) record the baseline and verification scope. The [previous handoff](archive/overnight/HANDOFF.md) is preserved verbatim.

Next, the coordinator can review the four-path diff and carry the [reviewed plan](archive/overnight/PLAN.md) forward from the recorded baseline. Full CLI parity capture, fresh fixture freeze, migration, real-browser checks, coverage, and workflow verification remain open under that plan.

## Task 3 intermediate candidate

Base `a584470fa8d77979d969405c925b7fbd7e6c180d`. Product head `431456fe0942ebaecfce0e0781a3003d6628285f` in the detached implementation worktree.

- `241da80831e90d99d4109e9811523952af35f92c` registers CLI handlers in argparse order and shares the JSON renderer.
- `60b13bb4e60a9c7bda4dc255a3a1ec1fd6029296` routes controlling, context and rescission lookups through the registry's scoped visibility check. Incomplete term metadata abstains, and a bounded rule cannot carry forward even when evaluated after its first term.
- `431456fe0942ebaecfce0e0781a3003d6628285f` shares three-valued course evidence operations between the typed evaluator and the Florida snapshot and leaves checklist content validation with the constructor. The existing exact-byte registry cache serves the typed path.

### Measured checks

Run from this worktree. The parity comparator is a local receipt helper in `.superpowers/sdd/task3/parity.py`.

```sh
captures=/Users/paapakusi/.t3/worktrees/transfer-pathway/t3-e310c878-2170dc6ffee84196/.superpowers/sdd/PLAN
/usr/local/bin/python3 -B .superpowers/sdd/task3/parity.py "$captures"
python3 -B .superpowers/sdd/task3/typed-parity.py
python3 -B -m unittest discover -s tests -p 'test_*.py' -k test_app -k test_florida -k test_historical -k test_retrieval -k test_versions -k test_typed_policy -k RegistryReuseTests -k HistoricalArtifactTests -k ChecklistCitationTests -k ListOnlyContextQualifierTests -k DuplicateContextTests -k EvidenceCutoffFieldTests -k CutoffEnforcementTests -k ObservationDateQuestionTests -k CutoffBypassTests -k RequiredCourseChecklistTests
python3 -B showcase/export.py --check
node showcase/test.mjs
git diff --check a584470fa8d77979d969405c925b7fbd7e6c180d HEAD
```

Python 3.11.0 matched 214/214 valid CLI invocations and 24/24 earlier parity rows, checking exit and both output streams. The base matched the 214 hashes under Python 3.13.5, which differed from the earlier Python 3.11.0 capture in five argparse help or error responses. All 2,016 synthetic typed UF and IRSC output dictionaries matched the base across course states, term kinds, scope, cutoffs and award kinds. Python 3.13.5 passed all 155 selected tests. Node v23.6.1 passed the UI smoke, the checked export matched, and the diff check passed.

The suite selection omits direct reads of historical benchmark labels and replay artifacts, including the typed comparison, development cutoff replay and typed baseline differential. The required legacy CLI and export ran through their usual bundled regression and retrospective evidence readers. The complete suite and pinned replay remain coordinator checks.

| Measured scope | Base | Candidate | Delta |
| --- | ---: | ---: | ---: |
| Plan's product physical lines | 2,769 | 2,769 | 0 |
| Product logical bytes | 150,043 | 149,266 | −777 |
| Three active source and registry JSON files | 16,912 | 16,912 | 0 |
| Entire policy directory, including legacy fixtures | 29,949 | 29,949 | 0 |
| Product and three active policy JSON files | 166,955 | 166,178 | −777 |

Product scope is all ten root Python files and `showcase/{app.js,index.html,styles.css,export.py}`, measured with `wc -l` and `wc -c`. The changes add 27 test lines. Executable-line reduction remains unmeasured. No active code moved into policy data or archives.

### Access receipt and remaining work

The independent release approval is recorded in the coordinator's Task 2 ledger. The only access to `dc0b2c67d14a0280593b023b2857597fcbf50cd0` was a path-limited `git archive` of `benchmarks/dev/overnight-2026-12-06-v2.1`. It extracted two local untracked files.

| Allowlisted file | SHA-256 |
| --- | --- |
| `dev_facts.json` | `02feed11da7a947c833a97fd6c31cf87bd2db78bb6166abbb5932ad9305bd449` |
| `dev_gold.json` | `e1737d3f9f762c123b889e359bcfe05307aacfd0c5a3b3e03896d5ad943fbfb7` |

Access covered the allowed development projections and the requested legacy parity captures. No checkout or tree or history inspection of the label commit occurred. No protected holdout, external oracle, trace or other benchmark dataset was directly opened. No branch moved, and no remote, port, inference, install or external service was used.

Review the scoped evidence changes first. The smallest remaining migration is to bind one legacy adapter to the same typed operation using a semantics-preserving contract and rerun the 238 parity invocations. Legacy CLAS transition, DirectConnect snapshot and retrieval, synthetic breadth, and historical exception still have separate decision or lookup paths. The allowlisted development projection was inspected for source scope but still needs an explicit input and output mapping and evaluation. Its synthetic credential assumptions require an explicit evidence boundary. No development accuracy claim or cross-term equivalence is established.

## Task 3 review follow-up

Continued from `c8e8c0d5a44800ab0ccfc9159d8b98d1a73b1ae6` in the detached worktree.

- `78cdac44a48965a0387d503e35b009bd1df494f5` requires APPLICATION authority for UF. The regression reproduced both MET and NOT_MET under an ENTRY rule and ENTRY fact before the fix. Both now abstain without controlling citations.
- `e78826f059612a883f0a9c73f4ca69876815d700` validates the two changed historical app source fingerprints against the manifest's exact Git pin. Frozen fixture files are still read from the working tree. Git errors, including unavailable pins, fail the check.
- `5fe75579fb4005b9d856d392e1e08f7fc5d9f0e6` shares the CLAS course completion operation with legacy Spring 2027 and the CLAS term-to-source map with legacy retrieval. The single legacy Physics II field describes completion of the lecture and lab together, so the adapter does not infer separate lecture or lab facts. Legacy citations and both weak comparators are preserved.

The required legacy outputs matched all 214 valid and 24 help/error captures again. The 2,016 synthetic typed outputs matched the original default-registry baseline. The full authorized old test suite passed 210 tests. The export and Node UI smoke passed. Run the prior parity, typed-parity, export and Node commands, and run `python3 -B -m unittest discover -s tests` for the complete suite.

The old evaluation and comparison checks stage only the two migrated legacy sources from their pinned Git blobs while reading the working-tree frozen inputs and comparing against working-tree frozen outputs. Their live counterparts still report the fingerprints of the current source files. Tests validate those live fingerprints before comparing the remaining report content. The raw live report's source fingerprints and dependent comparison receipt differ from the historical versions; the historical byte assertions still pass. The pinned sources and all frozen artifacts are unchanged.

The unscored development projection command is `python3 -B .superpowers/sdd/task3/dev-projection.py`. It reads only the approved `dev_facts.json`. Results are in `.superpowers/sdd/task3/dev-projection.json` with SHA-256 `fe6a5471f847347dc5827af757a1c1adce3b939db09df46ce01026fe910dbce7`. Of 48 facts, 39 source bindings did not match the registry's captured bytes, three relied on synthetic evidence, and one had an unsupported award input. The typed evaluator abstained four times and returned one `CREDENTIAL_OUTSIDE_ROUTE`. These are measured output counts from synthetic inputs. The projection supplied no positives and was never joined to labels, so there are no accuracy or safety-rate estimates.

The latest product measures 2,778 physical lines and 149,731 logical bytes, up 9 lines and down 312 bytes from `a584470`. Active policy remains 16,912 bytes and the policy directory remains 29,949 bytes. Remaining work includes binding reviewed source bytes for currently unsupported development cases and migrating the separate legacy paths for Fall transition, IRSC/Valencia, scoped route retrieval, synthetic breadth and the historical exception. Obtain a fresh review of this candidate before integrating it.

For this follow-up, the development gold was left unopened. The full suite used only its authorized old historical fixtures and regressions. No new overnight holdout or raw gold was opened. No branch moved, and no remote, port, inference, install or external service was used.
