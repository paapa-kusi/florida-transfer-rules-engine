# Transfer Pathway Auditor handoff

Open the static explorer with `open showcase/explorer/index.html`. Run these local checks from a checkout with the pinned Git history:

```sh
python3 -B -m unittest discover -s tests
python3 -B showcase/export.py --check
node showcase/test.mjs
node showcase/explorer/test.mjs
python3 -B .github/ci/check_pins.py
python3 -B scripts/replay_historical.py
```

The one authorized 96-case holdout attempt on `b528794ee3a53a21158f30347b90dfa9556d1069` exited 2 after 0.27 s. The adapter rejected the frozen `IN_PROGRESS` coursework state before prediction sealing or gold access. Keep the failed attempt receipt and sealed packet in local custody. Do not rerun this release.

The local explorer uses hypothetical facts and scoped policy evidence. Admission is undetermined. The holdout provides no scored quality or safety evidence. Exact authority remains limited by missing source captures and the lack of an audited native version ID. Lighthouse, full Actions execution, hosted CI and deployment remain unverified.

See the [outcome report](archive/overnight/outcome.md) for the measurements, remaining gates and a schema-only preflight for any future authorized evaluation. The [blue review handoff](archive/overnight/blue-review-handoff.md) preserves the original receipt verbatim. Its repository-relative links were written for the root.
