# Design

The browser applies a compact snapshot of official transfer records to the courses a student enters. It keeps outcome authority and catalog hours with their own source records.

1. [Importer](scripts/import_transfer_sources.py) normalizes publisher decisions, bundles and observed dates. The generated [snapshot](showcase/copilot/audit-data.js) is validated against [source receipts](data/transfer/source-receipts.json).
2. [Audit engine](showcase/copilot/audit-engine.js) filters by sending institution, receiver, program and time. It computes matches, explicit denials, bundle progress and reviewed checklist statuses.
3. [Student page](showcase/copilot/index.html) presents the published decision and its citations, including a first-load accounting example. The [Pages packager](.github/ci/package_pages.sh) serves that same page at the root.
4. [Frozen student scenarios](data/transfer/student-audit-questions.json) test the packaged engine against separately selected publisher records. The CLI verifier remains available for dated UF CLAS Physics II and historical policy evidence.

The static audit keeps courses in browser memory. University staff determine individual credits and admission.
