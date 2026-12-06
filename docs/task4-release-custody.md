# Task 4 local release custody

Use the release command only for an authorized run with an independently reviewed manifest. Obtain the manifest SHA-256 from the reviewer through a separate trusted channel. Keep the original manifest and its pins with the retained release artifacts.

```sh
python3 -I -S -B score_release.py /path/to/release.json /path/to/new-output \
  --manifest-sha256 REVIEWER_SUPPLIED_SHA256
```

The output directory must be new and its parent must exist. Input paths are relative to the manifest directory. Use regular single-link files and canonical relative paths. Symlinks, traversal, duplicate paths and duplicate capture source IDs are rejected. The release command reads only the listed capture files. Run it on a local filesystem with atomic directory rename and directory sync support.

## Manifest v1

| Field | Value |
| --- | --- |
| `schema_version` | Integer `1` |
| `split` | `dev` or `holdout`, matching the facts envelope and each case |
| `facts`, `review_manifest`, `gold` | Objects with `path` and `sha256` |
| `cases` | Object mapping every exact case ID to its frozen `fact_hash` |
| `captures` | Exact list of objects with `source_id`, `path` and `sha256`. Use an empty list if the release admits no captures. |
| `engine_pins.pins` | `baseline` and `candidate` full commit IDs used by the bridge |
| `engine_pins.native_code_sha256` | `baseline`, `candidate` and `adapter` source digests |
| `engine_pins.native_registry_sha256` | `baseline` and `candidate` native registry digests |
| `bridge_sha256`, `scorer_sha256` | SHA-256 of the exact `prediction_bridge.py` and `score_typed.py` bytes |
| `authority_sha256` | Reviewed digest of canonical JSON for the manifest-based scoring authority |

The pinned `review_manifest` follows the contract in [prediction_bridge.py](../prediction_bridge.py). The scorer expects normalized schema-v1 gold. Its case identities, fixture and registry digests, and complete canonical clause namespace must align. Unknown or incomplete temporal permissions belong in `version_mapping_state` as described in [score_typed.py](../score_typed.py).

The reviewer should independently confirm the exact inputs, code, manifests, capture list and authority before issuing the release digest. The wrapper trusts the invoking Python interpreter, standard library, wrapper code, local Git object store and output filesystem. A digest supplied by the same unreviewed source as the manifest establishes byte integrity only. Use a private output directory. The seal provides integrity evidence and the wrapper checks it before gold and again before publishing the result.

## Artifacts and failure states

- `predictions/baseline.json`, `predictions/candidate.json` and `predictions/receipt.json` are deterministically serialized. The bridge receives facts, reviewed mappings and allowed captures. Gold stays unopened until the prediction directory is atomically published and `predictions/seal.json` and its file digests are checked.
- `result/score.json` reports diagnostic metrics. `result/custody.json` links the release digest, prediction seal, gold and score digests. Both result files appear together after gold alignment and a final seal check. Verified custody is separate from metric gates and human approval.
- A failure or cancellation can leave a sealed prediction directory without a result. Preserve it as evidence. Use a new directory for an independently authorized retry.
- Missing UF or UCF capture authority can produce unsupported rows. The bridge receipt retains source and case reasons, and the score reports unsupported outcomes, mapping gaps and unassessed safety opportunities.

## Fictional verification

```sh
python3 -B -m unittest discover -s tests -p 'test_score_release.py'
python3 -B -m unittest discover -s tests -p 'test_prediction_bridge.py'
python3 -B -m unittest discover -s tests -p 'test_score_typed.py'
```

The release tests build temporary fictional manifests and packets. They check deterministic output, the pre-gold seal, loading of verified code, changed cases and hashes, malformed capture plans, mismatched capture bytes and gold, path handling, cancellation and prediction-file tampering. Development verification used the fictional workflow and the authorized existing regression suite.
