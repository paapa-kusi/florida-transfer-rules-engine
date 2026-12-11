# Florida typed holdout runner receipt

- Pinned evaluator and registry commit `36b0e93e78d33787f131158659f68b8f29bb7cbf`
- Fact origin commit `b96bd2063f09144ca5944fbffea39982af352275`. The copied file and the exact blob at the granted path produced the same SHA-256.
- [Exact synthetic fact packet](florida-typed-holdout-facts-2026-12-06.json) SHA-256 `45d66c05f919217e5df2e1cd24657eb0b527d9219ae8c172ca300d0db719e823`
- [Frozen deterministic adapter](../scripts/run_typed_holdout.py) SHA-256 `06632e1559f72afcb52a6bd364c50e80f29b9402a2c1bc7287ecebda76e1ce38`
- [Frozen raw predictions](florida-typed-holdout-predictions-2026-12-06.json) SHA-256 `3e041bc783283543fe55f5293da06f69f2d88cfcdbb7d064fd3aa14c3f384922`
- Gold accesses, label comparisons and correctness judgments each total zero.

## Mapping fixed before evaluation

IRSC-to-UCF admission questions use the entry term and UF CLAS Computer Science prerequisite questions use the application term. An institutional admission question through DirectConnect maps to the partner-route question. The limited-access question targets the named program via that route in the supplied entry term. The UF prerequisite question is broad and maps to `MINIMUM_CRITERIA`. A Physics II-only question would narrow it, so there was no selected-check run. Award status is preserved as awarded or planned and the exact award date is retained beside the award month. Physics II lecture and lab are mapped separately. Physics I, other prerequisites, grades, credit timing and applicant classification are carried as unevaluated facts. The adapter uses the case ID for identification only.

Observation provenance is the latest documented calendar day from the subject registry entries and matching fact packet receipt URLs. Source IDs are attached only for matching hashes with matching observation days. The UF page and UCF Today receipts in the fact packet have different hashes from the pinned registry entries at the same URLs. The fact packet's UCF FAQ has no matching registry URL. Registry-only entries keep their pinned provenance. The packet preserves publication and modification metadata independently of the observation day. The evaluator reads its unchanged registry, including the pinned metadata that governs clause visibility. No term is converted into an exact effective date.

The adapter proposed typed inputs for all eight synthetic cases. FL-TH-01, FL-TH-06 and FL-TH-08 specify earlier cutoffs than the documented December 6 observation. `FactRecord` rejects those date pairs. Their proposed payload, provenance and constructor error are retained with null raw outputs. The five accepted `FactRecord` values each received one pinned `evaluate` call in the prediction run. The deterministic replay repeated the same five calls solely for byte comparison. No alternate adapter mapping was run. The evaluator emitted one built-in, unscored observation sensitivity result, preserved as returned.

## Commands and checks

```sh
git status --short --branch
git switch --detach 36b0e93e78d33787f131158659f68b8f29bb7cbf
git rev-parse HEAD
git diff --check
shasum -a 256 docs/florida-typed-holdout-facts-2026-12-06.json scripts/run_typed_holdout.py
python3 -B scripts/run_typed_holdout.py
python3 -B scripts/run_typed_holdout.py --evaluate > docs/florida-typed-holdout-predictions-2026-12-06.json
python3 -B scripts/run_typed_holdout.py --evaluate | cmp docs/florida-typed-holdout-predictions-2026-12-06.json -
shasum -a 256 docs/florida-typed-holdout-predictions-2026-12-06.json
```

Python 3.13.5. The adapter-only preflight produced eight unique case IDs and zero predictions. After verifying the frozen adapter digest, the prediction run and replay matched byte for byte. The prediction checks confirmed exactly five raw outputs, three adapter failures, matching case IDs, and an unscored sensitivity result. Byte checks against the pinned commit cover both evaluator and registry on every invocation.

All five raw statuses were `ABSTAIN`. Emitted reasons were `INSUFFICIENT_EVIDENCE` (1), `TEMPORAL_LIMIT` (2), `UNKNOWN_VERSION` (1) and `UNSUPPORTED_INPUT` (1). The three adapter failures are outside these counts. These counts describe execution of synthetic fixtures.

A separate scorer can consume the frozen prediction file using the recorded digest and account for the three unavailable raw outputs.
