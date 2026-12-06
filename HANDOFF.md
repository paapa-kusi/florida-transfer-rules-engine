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
