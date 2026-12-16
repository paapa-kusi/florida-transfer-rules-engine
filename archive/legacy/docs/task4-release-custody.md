# Task 4 local release custody

This is the archived procedure for the consumed release. Its executable is retained at `14ec23da688e1609ecc7da4d38cf9264e0e0bee0`. Run `python3 -B scripts/check_retired_release.py` for the pinned public regression tests. The real 96-case attempt is closed. [Retirement and replay](copilot/retired-release.md)

The designated custodian runs this command once for the independently reviewed manifest in the reviewer-designated private release root. Obtain the manifest SHA-256 from the reviewer through a separate trusted channel. Keep the original manifest and its pins with the retained release artifacts.

```sh
python3 -I -S -B score_release.py /canonical/private-root/release.json /canonical/private-root/new-output \
  --manifest-sha256 REVIEWER_SUPPLIED_SHA256
```

Place the manifest in an existing canonical directory owned by the invoking custodian with no group or other access. Use the physical path with no symlink in its ancestry. The output must be a new direct child of that directory. Input paths are relative to the manifest directory. Use regular single-link files and canonical relative paths. Symlinks, traversal, duplicate paths and duplicate capture source IDs are rejected. The release command reads only the listed capture files. Run it on a local filesystem with atomic directory rename, directory sync and advisory directory lock support. The wrapper holds an exclusive directory lock during each invocation and rejects a second active custodian.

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

The pinned `review_manifest` follows the contract in [archived prediction_bridge.py](https://github.com/paapa-kusi/florida-transfer-rules-engine/blob/14ec23da688e1609ecc7da4d38cf9264e0e0bee0/prediction_bridge.py). The scorer expects normalized schema-v1 gold. Its case identities, fixture and registry digests, and complete canonical clause namespace must align. Unknown or incomplete temporal permissions belong in `version_mapping_state` as described in [score_typed.py](../score_typed.py).

The reviewer should independently confirm the exact inputs, code, manifests, capture list and authority before issuing the release digest. The wrapper trusts the invoking Python interpreter, standard library, wrapper code, local Git object store and output filesystem. It assumes a single custodian and no malicious third-party writers or processes sharing the custodian's UID. A digest supplied by the same unreviewed source as the manifest establishes byte integrity only.

## Artifacts and failure states

- `predictions/baseline.json`, `predictions/candidate.json` and `predictions/receipt.json` are deterministically serialized. The bridge receives facts, reviewed mappings and allowed captures. Gold stays unopened until the prediction directory is atomically published and `predictions/seal.json` and its file digests are checked.
- `result/score.json` reports diagnostic metrics. A paired promotion pass requires each method to have at least one primary decision that matches strictly with a nonempty exact set of controlling citations. Empty-citation abstentions can still count as diagnostically exact. Zero-event safety counts and fixed denominators remain visible. Known regressions still fail.
- `result/custody.json` records `custody_verified: true` and links the release, prediction seal, gold and score digests. Both result files appear together after gold alignment. The wrapper rechecks the sealed prediction bytes after staging the result, immediately before publication. Custody status is separate from metric gates and human approval.
- After authenticating the manifest bytes, the wrapper exclusively creates `.release-attempt-<manifest-sha256>.json` before opening facts or executing prediction code. That marker consumes the attempt in this release root. A different output name in the same root still encounters the same marker. The wrapper uses one local exclusive marker and has no global or cryptographic once guarantee across different roots, copies or custodians.
- Preserve the attempt marker, any `.failed.json` or `.cancelled.json` sidecar, the CLI diagnostic and any sealed predictions. An interrupted or failed run can leave these artifacts without a result. Return them to the reviewer for disposition and do not clear the marker or rerun under a different output name.
- Use the result only after a successful command exit with no failure or cancellation sidecar for the attempt. A directory sync failure after result rename can leave the final files alongside a `.failed.json` sidecar. The sidecar takes precedence over `custody_verified: true` in the final file. Preserve the files for the reviewer, leave the consumed attempt marker in place, and refrain from using the result or rerunning the release.
- Missing UF or UCF capture authority can produce unsupported rows. The bridge receipt retains source and case reasons, and the score reports unsupported outcomes, mapping gaps and unassessed safety opportunities.

## Fictional verification

```sh
python3 -B -m unittest discover -s tests -p 'test_score_release.py'
python3 -B -m unittest discover -s tests -p 'test_prediction_bridge.py'
python3 -B -m unittest discover -s tests -p 'test_score_typed.py'
```

The release tests build temporary fictional manifests and packets. They check deterministic output, the pre-gold seal, loading of verified code, changed cases and hashes, malformed capture plans, mismatched capture bytes and gold, path handling, cancellation and prediction-file tampering. Development verification used the fictional workflow and the authorized existing regression suite.
