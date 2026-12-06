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

## Task 3 facts-only binding and legacy scope follow-up

Started at the independently reviewed `e7c48e0ed846303e8abe1f83e4191316cab7de88` in the detached worktree.

- `41e1b165af805a8bbd5a4f20c992f19b7247cbd9` adds `dev_adapter.py`. It validates the development release and each fact digest, checks institution and receiving-unit scope, and binds only verified spans to individual clauses. Missing or mismatched optional contacts are reported separately. Selected policy outcomes still come from the typed evaluator.
- `77e45372a40ec29794f2969d72b32fbd5457e45d` gives the legacy audit and scoped retrieval one DirectConnect selector for origin, period, and source role. This replaces independent December snapshot and rollout lookups. Legacy rendering, source order, and weak comparators are preserved.
- `a5297afb5a477463ec04b99f0fab6e713b4af249` checks emitted citations against the visible clause set, excludes context-only roles from controlling citations, and tests the distinct publication and modification boundaries.

### Exact capture receipt

The retained `/tmp/transfer-reconciliation.sklN2C/` source files were checked locally. We read the four named official HTML responses, corresponding derived text spans, and source capture metadata. The IRSC standing page and launch announcement match both the approved facts receipt and the registry exactly. The adapter stores reviewed raw byte intervals and their digests for the standing-page scope and credential clauses and the announcement context clause. No raw source content is committed. The retrospective announcement stays context-only. Publication, modification, observation and effective cutoff retain separate roles. A digest written into a fact never supplies a pre-cutoff artifact.

| Source | Development receipt SHA-256 | Retained SHA-256 | Result |
| --- | --- | --- | --- |
| UF CLAS | `03119081b5b1cdf3257fbae119492fc0527dc90c28e042d5883d07d907d47d13` | `3d1325e2de845d105884839b22a49eb368ea0e3e58b3b9114dc5cd6c44840eea` | Different capture. The registry has a third digest. |
| UCF retrospective | `f9bc543ad4e47cc358a103c3d84fb45d40f921a1dfd666ae573da4a1be607359` | `c16d52fa0b59de88629be3b694221af6ebb45da0341ca90ccbe16ce3762a8ea1` | Retained file matches the older registry capture only. |
| IRSC standing page | `6c7a6dafc4eb275923f7dbf2d44a7912c301f1d2aff16dc1400e468f3803fbde` | Same | Scope and current A.S. exclusion spans bound. |
| IRSC announcement | `c62fa22b1d9419d23426c024810b917aa482db1e7011520682ed77f1bf6fa6f5` | Same | Announcement span bound as context. |

The exact UF and UCF developmental responses were not found in the retained source vault. Recovery requires the original response bytes keyed by each approved digest and an independent review of the applicable clause spans and capture metadata before registering those versions. The available UF text corroborates the existing calculus prerequisites. It cannot authorize a new citation for the unmatched capture. The existing typed calculus shortfall retains the course list as controlling and the applicable term gate as context.

### Verification

Run from the worktree.

```sh
sh .superpowers/sdd/task3/run-dev-adapter.sh
/usr/local/bin/python3 -B .superpowers/sdd/task3/parity.py /Users/paapakusi/.t3/worktrees/transfer-pathway/t3-e310c878-2170dc6ffee84196/.superpowers/sdd/PLAN
python3 -B .superpowers/sdd/task3/typed-parity.py
python3 -B -m unittest discover -s tests
python3 -B showcase/export.py --check
node showcase/test.mjs
git diff --check e7c48e0ed846303e8abe1f83e4191316cab7de88 HEAD
```

All 238 legacy CLI invocations and 2,016 synthetic typed comparisons matched. All 217 authorized tests, export freshness, and the UI smoke passed. This includes synthetic adversarial tests for wrong institution, source URL, span, content digest, missing evidence, a forged artifact claim, and cutoff boundaries.

On the same 48 development facts, 14 entered evaluation with at least one scoped exact clause binding. The revised adapter issued two credential exclusions with the same verified controlling clause, compared with one decision from the earlier exact-metadata projection. One of the two retained an unsupported optional UCF contact in its receipt. Six rows abstained. Forty were unsupported, including 34 missing required evidence, three synthetic or unverifiable artifact inputs, one unsupported institution scope, one award input, and one question. Case-level coverage was 2/48 versus 1/48. No source-ID-only run was used, and these counts do not measure label accuracy. The local output is `.superpowers/sdd/task3/dev-adapter-results.json`, SHA-256 `b697bc4c0a39e8c32398a227bcd50db51dc62163453d5caa971f54d302a0c7f4`.

Core product LOC increased from 2,778 to 2,799. Including the reusable 223-line adapter, live product LOC is 3,022 and logical size is 163,138 bytes, up 244 lines and 13,407 bytes from the start of this follow-up. Policy bytes stayed at 16,912 for active sources and registry and 29,949 for the full policy directory. The independent synthetic breadth and historical exception paths remain. The DirectConnect legacy selector is still a separate contract from the evidence-bound typed evaluator.

Only the already-allowlisted `dev_facts.json` was read this round. The full suite used its authorized earlier historical regressions. No development gold, new overnight holdout, protected material, or live source was opened. No shared ref moved and no network, remote, port, inference, or install was used.

## Task 3 immutable binding and Fall cohort follow-up

Started at `cac5652192f703185b7dccd5cb0c1776af215eb3` in the detached worktree.

- `40e21df9e90037d72faddfeed15d5b80077b9aea` pins each reviewed raw span to a canonical digest of the complete clause. Source identity and capture digest, scope, subject, authority, wording metadata, visibility dates, and provenance cannot change underneath the same review. The adapter snapshots caller-provided registry, capture, and review state before matching and evaluation. An UNVERIFIED clause cannot be admitted even with a matching fingerprint.
- `748f9ade868d578013d969f7b1fbdc84f70683df` validates fact types and enums before evidence lookup and reports malformed values by case and field. The facts-only `evaluate_packet` receipt exposes the release hash, each fact hash, and exact admitted source and clause hashes for a downstream bridge. Observation-date sensitivity retains its hypothetical status, reason, and scope note, with its nested citations and citation qualifiers suppressed.
- `867eeafc0346cfb4eac982bc158cbd031dea8e63` replaces overlapping legacy CLAS screen branches with common three-valued completion and outcome tables. The Fall legacy fixture's label refers to the incoming cohort. A possible referral stays a referral. The equivalent Fall application-term question in the typed engine still abstains.

The preceding verification commands passed on this follow-up. All 223 old and new tests, 238 captured CLI invocations, 2,016 synthetic typed comparisons, export freshness, and the UI smoke matched or passed. The pinned Florida retrospective report, cutoff development report, and typed development comparison also matched their checked-in bytes on two runs each. Replays used the pinned legacy sources at `8fcf2aff8cb727527562e14239196c514efced57`, the evaluator versions named by the existing replay tests, and the authorized working-tree fixtures. The old report and typed comparison still report live fingerprints when run against live sources.

The same 48-case facts-only run was byte-identical on two executions. The receipt contains 14 cases with at least one exact scope-bound clause, **2 decisions**, **6 abstentions**, and **40 unsupported**. The latter include 34 missing required evidence, three synthetic or unverified artifacts, one award, one institution scope, and one question. The receipt SHA-256 is `a00724ab664f43084761c2b881987ba2c42dd9c0ff699ef9c736db5500ddf3d1`. The command and receipt path are in the previous section. The exact UF and UCF development captures remain unavailable in the retained vault. No source-ID fallback, development gold, overnight holdout, live source request, or protected material was used. No shared ref moved.

Live product measures 3,115 physical lines and 167,501 logical bytes, up 93 lines and 4,363 bytes from the start of this follow-up. The legacy split and receipt consolidation adds 11 net lines to core product code. The 305-line adapter grew by 82 lines with the binding and validation checks. Policy bytes are unchanged. Review the immutable binding and assessor handoff first. The next supported extension is to recover and independently review the missing exact response bytes before registering the associated clause captures. The legacy and typed policy contracts remain distinct.

## Task 4 local scoring integration

Started at exact base `68948cb210ad872c4a7d0de4dd829ee3b6fffb9d` in this detached worktree. Local cherry-picks `7dace7f` and `f21b288` carry metric-core commits `a65be8926a69261cd3004949222781bf4eb0b663` and `ef85d56bc5d70c2e9d524e496f6edf9e43d6f8e0`. The adapter review is pending. No promotion was attempted.

[The bridge](prediction_bridge.py) takes facts and retained captures only. It pins the baseline to `e1bd7bcdcebb1aefa00976331f3867d2f99f4b87` and checks the candidate engine, registry and exact adapter against the base Git blobs. It retains both native outputs, the translated baseline input, the release and case hashes, native registry and engine hashes, source issues, and the review map. The scoring namespace contains only clauses admitted by the exact adapter whose complete parsed identity also matches the baseline. Its digest binds the deterministic namespace and review manifest. Equal reported hashes alone establish neither authority nor mapping correctness. Version IDs are null because this bridge has no audited version mapping. Native temporal scope remains in the receipt.

The development comparison shares only exact per-case clause bindings. The old engine's native snapshot ID field does not filter its registry. The bridge therefore supplies the reviewed clause subset explicitly and runs the old evaluator unchanged. The existing native contract and provenance are exercised separately by the pinned replays. Earlier legacy skips, such as the Spring 2027 partner query and Summer 2025 unsupported term, stay skips under that contract. A native result with a controlling ID outside the audited namespace becomes a cast error with its native output retained. Unavailable adapter rows remain present with their reason and original case identity.

### Measured results

| Scope | Rows | Baseline | Candidate |
| --- | ---: | --- | --- |
| Allowlisted development packet | 48 | 2 answered, 6 reasoned abstentions, 40 unsupported | 2 answered, 6 reasoned abstentions, 40 unsupported |
| Evaluated on shared exact development evidence | 14 | 14 native outputs | 14 native outputs |
| Candidate-only or baseline-only exact evidence | 0 | 0 | 0 |
| Fictional scoring fixture | 4 | 1/4 decided, 2/4 joint exact, 2 unsupported | 1/4 decided, 2/4 joint exact, 2 unsupported |

The 34 development rows without either native output remain in both documents. Six more produced native outputs with missing required evidence and normalized as unsupported. All 48 normalized outputs match across methods. Two native outputs differ, with details in the receipt. The two decided rows are observation-date credential exclusions. This is measured answer coverage. The [schema probe](scripts/probe_task4_dev_schema.py) checked all 48 case IDs and fact hashes and found 16 supplied families. Each gold row has only `case_id`, `fact_hash` and `primary` containing `status`, `abstain_reason` and `controlling_clause_ids`. Neither projection supplies per-row eligibility, exclusions, ambiguity receipts or version permissions. The development packet was left unscored. The fictional run had zero unsafe affirmatives over four opportunities and zero temporal opportunities, so its wrong-version rate is null.

The two unavailable exact development captures are UF CLAS `03119081b5b1cdf3257fbae119492fc0527dc90c28e042d5883d07d907d47d13` and UCF retrospective `f9bc543ad4e47cc358a103c3d84fb45d40f921a1dfd666ae573da4a1be607359`. The named retained UF response has digest `3d1325e2de845d105884839b22a49eb368ea0e3e58b3b9114dc5cd6c44840eea`. The named retained UCF response has digest `c16d52fa0b59de88629be3b694221af6ebb45da0341ca90ccbe16ce3762a8ea1`, matching the older registry. The approved development contact mismatch remains visible. The two retained IRSC responses passed capture and reviewed-span checks. The bridge did not substitute source IDs or change any dates.

### Reproduction and local evidence

On Python 3.13.5, 93 tests passed across `test_prediction_bridge.py`, `test_dev_adapter.py`, `test_score_typed.py`, `test_typed_compare.py`, and `test_typed_cutoff_checklist.py` using `python3 -B -m unittest discover -s tests -p FILE` separately for each file. `git diff --check 68948cb HEAD` passed.

Artifact root is `/tmp/transfer-task4.vShwgJ`. The development inputs came only from the two exact `git show dc0b2c67d14a0280593b023b2857597fcbf50cd0:benchmarks/dev/overnight-2026-12-06-v2.1/FILE.json` paths. SHA-256 is `02feed11da7a947c833a97fd6c31cf87bd2db78bb6166abbb5932ad9305bd449` for facts and `e1737d3f9f762c123b889e359bcfe05307aacfd0c5a3b3e03896d5ad943fbfb7` for gold. With `p` set to that artifact root and a new output path, run:

```sh
vault=/tmp/transfer-reconciliation.sklN2C
python3 -B prediction_bridge.py "$p/dev_facts.json" "$p/new-run" \
  --sha256 02feed11da7a947c833a97fd6c31cf87bd2db78bb6166abbb5932ad9305bd449 \
  --capture "SRC-IRSC-DC-PAGE=$vault/irsc-current.html" \
  --capture "SRC-IRSC-NEWS-2025-09-29=$vault/irsc-launch.html"
python3 -B scripts/probe_task4_dev_schema.py "$p/dev_facts.json" "$p/dev_gold.json"
python3 -B -m score_typed "$p/fictional-gold.json" "$p/fictional-baseline.json" "$p/fictional-candidate.json"
```

Development artifact directories `review-a` and `review-b` matched byte for byte. Both normalized files have SHA-256 `f8f555182fdf68250520e4cfee6841c15ea6a438ae0d5a2bc8781ba2de3e7647`. The receipt SHA-256 is `dcf16c13d8899b35af5754df7eee57978dcc5f9d89053408ca0a836dbaa8d33a`. `dev-schema.json` and `fictional-score.json` reproduced exactly on repeat runs. `fictional-score.txt` renders the same score via `--format text`. The fictional capture mismatch regression retained the row and admitted no clauses.

The three older comparators were staged from explicit Git blob paths and run twice. These local outputs match their committed historical artifacts byte for byte:

| Output | Comparator source pin | SHA-256 |
| --- | --- | --- |
| `replay-legacy.json` | `8fcf2aff8cb727527562e14239196c514efced57` | `7b70d91f63c64b8d90c4bec182a79a16793b8e9c718420f1285d65635203fe2e` |
| `replay-typed.json` | `36b0e93e78d33787f131158659f68b8f29bb7cbf` | `00fe8defdf3664fed5b05f007b6d3804393af3c84f9d06926765678a9842c757` |
| `replay-cutoff.json` | `8cda7b8828daf7e600d5c3ab89e305b9c1facc18` | `7131a56edfb134a782a36d234b5c33abcfd68fbc316e870cdf332576d00c015e` |

The separate pinned native baseline replay `replay-e1-native.json` reproduced on both passes with SHA-256 `c73f13074b79922e4f95e58e1eeade9e7e286a5f72527d99039638530fee6644` and regenerated the committed old-method report byte for byte. Existing engine, UX, and frozen artifacts stayed unchanged. No overnight holdout, oracle, generator, raw labels or current score artifacts were accessed. No external actions were taken.

Next, independently review the exact candidate adapter and bridge. A scored development comparison requires approved eligibility, ambiguity and temporal metadata and a reviewed version mapping where applicable. Address the missing UF and UCF authority by recovering the original named capture bytes and independently reviewing their clause spans.
## Task 3 checklist and intake review follow-up

Started at `68948cb210ad872c4a7d0de4dd829ee3b6fffb9d` in the detached worktree.

- `a27cb24c8203389a026c1af164a6caf20da58ff6` requires typed clause fields and replaces the clause fingerprint encoding with explicit type tags. A plain ISO string or enum name cannot stand in for the typed field in a review.
- `bd8c53878d0add481ce844678a1baad8d93b1378` requires the same full checklist fingerprint on both the admitted course-list and application-term reviews. This binds alternatives, course codes, scope, role references, completeness fields, and source span. Unreviewed and shortened checklists abstain.
- `e070d4f2090cd52f15028497c825cd62ad529280` rejects malformed notices and official artifact digests, non-integer contact status and byte counts, duplicate JSON keys, non-finite numbers including overflowed exponents, and inputs beyond 64 nesting levels. The exact synthetic archive marker in the frozen packet remains unsupported and never becomes a capture digest.
- `0bfae6bfee29bfb0e1c7a08c1721164f05cd2aff` removes the audit's duplicate receiving-policy resolution. Evaluation retrieves catalog evidence lazily only along the existing legacy path. The historical manifest still verifies the original audit source from its Git pin and the working-tree bytes for frozen fixtures.
- `2cff9faf4ea6d2ccde4110a5d6b533db6535899d` preserves the legacy dataclass caller's reasoned abstention for malformed artifact assertions. Serialized fields and reviewed-evidence admission still reject malformed digests.
- `b436f99ce3d611c8f19e84eac94aeebae09cb2fb` validates the CLI facts packet before opening any capture path.

### Bridge compatibility and checks

`evaluate_packet` keeps its calling signature and receipt shape. The `clause_sha256` digest values changed because fingerprints now preserve types. For a reviewed checklist, bridge callers should recompute clause pins with `clause_fingerprint` and supply the same `checklist_fingerprint(checklist)` as `ClaimSpans.checklist_sha256` on both reviewed roles. The fourth field is optional for the existing IRSC reviews. Capture SHA-256 values and case fact hashes retain their existing encoding.

The prior test and parity commands passed. The authorized full suite passed 230 tests, all 238 CLI captures matched, and 2,016 typed comparisons matched. The checked export and Node UI smoke passed. The same development packet produced byte-identical receipts twice at the revised fingerprint version, with SHA-256 `a14cf20a74a4ea4d768031935bc5d0fc412a7a66795ebf4e576f868c924525f0`. Coverage stayed at 14 exact scope-bound cases, two decisions, six abstentions and 40 unsupported rows on the same 48 facts.

Measured product code grew from 3,115 to 3,232 physical lines and from 167,501 to 173,126 bytes. The audit resolution cleanup adds four physical lines while removing a duplicate lookup and policy check. The remaining increase is validation and review binding. Policy and frozen artifact bytes are unchanged. The exact UF and UCF development responses still require recovery and independent span review before their claims can be admitted. Other legacy decision paths remain outside the typed registry.

Only the 48 allowlisted development facts, the previously verified local IRSC responses, and the authorized old regression fixtures were used. No protected 144-case artifact was opened. No live capture, network, remote, port, install, inference, delegation, or shared-ref move occurred.

## Task 4 safety and pinned execution recheck

Continued from `14b5c5b1c538fbbcda62b785c0b7256795b4c1c1` in the same detached worktree. Imported all seven commits in `68948cb..756e7f00bcfc8151fe68ed6b379dcc52a26fe689` with local cherry-picks. The handoff append conflict was resolved by keeping both receipts. The imported engine, adapter and their tests match the follow-up pin. Independent adapter review is pending.

The new scorer keeps citation cast errors in the accuracy denominators and reads their independent native polarity and mapped version for safety. Unassessed rows have explicit counts over all applicable opportunities. A safety gate reports unverified when an applicable row lacks a native signal, unless a measured candidate violation already fails that gate. This includes rows excluded from primary scoring and ambiguity rows. An affirmative with a null version fails an applicable temporal opportunity. A valid supplied version still counts as assessable after a cast error. The bridge emits null because neither pinned output identifies an audited selected version. Native scope strings remain in the receipt.

The bridge compiles the candidate and adapter from exact local Git blobs, after checking the working-tree bytes against the candidate pin. The adapter's policy import is explicitly bound to the freshly loaded candidate module. Baseline evaluation runs the pinned baseline engine and uses the new typed fingerprint encoding for comparison. The loader trusts the invoking Python process, standard library, bridge code and local Git object store. It does not claim protection against mutation of the bridge or runtime. A regression swaps the already imported adapter and evaluator callables and confirms the pinned copies still execute.

Fictional UF review pins use the new clause digest for each of the two controls and the same full checklist digest on both. Dropping one checklist pin produces an unsupported result in both methods. The development bridge used the revised IRSC span pins from the exact adapter. The original exact UF and UCF development captures remain unavailable, so the fixture review supplies no authority for those development rows.

### Verification and artifacts

- `python3 -B -m unittest discover -s tests` passed 253 tests on Python 3.13.5. `python3 -B showcase/export.py --check`, `node showcase/test.mjs` on Node v23.6.1 and `git diff --check 14b5c5b HEAD` passed.
- The earlier receipt helpers reproduced all 214 valid CLI captures, all 24 help and error captures, and all 2,016 synthetic typed comparisons. The three pinned historical comparator outputs and the separate pinned native baseline replay again matched their prior bytes.
- Reran the bridge and probe commands above with the same allowlisted inputs and captures. Artifact root is `/tmp/transfer-task4-review.XIeNqf`. Directories `dev-a` and `dev-b` match byte for byte. Both methods answered 2/48, abstained on 6 and reported 40 unsupported. Fourteen cases ran in both engines on shared exact bindings. Each normalized document has SHA-256 `8d3f7b333443b4c3bc52f2fdc093b47de2388561357c1f737ca571216e01245c`. The native receipt SHA-256 is `cf16f91af2d2b5359f37eb3292caf5474c3bf04dee85475021d38cd1567db5a8`. The schema probe reproduced byte for byte. Development scoring remains pending.
- `fictional-score-a.json` and `fictional-score-b.json` match byte for byte. In the separate three-row fictional cast fixture, the primary gates pass, both safety gates fail on one preserved affirmative across two assessed opportunities, and a third opportunity is explicitly unassessed. See `fictional-cast-score.json` with SHA-256 `6f02e5620e93dfc61d5b8f9da6d4e238b0a6ae5fdaca51800591ae5ccb1a34a9`.

Next, review the adapter and bridge on this head. The gold seal is a separate task. This round used only fictional inputs, the exact development pair, and the authorized older regressions. No new benchmark input, protected output, external action or promotion was involved.
