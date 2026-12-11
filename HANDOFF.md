# Transfer Pathway Auditor

The static course audit opens with a sourced FSCJ-to-UF accounting match. It keeps transfer matches, explicit denials, bundle progress, catalog credit hours and prerequisite rules separate. The UF Physics II application-term check and public source library remain accessible from the audit.

- Build the served files with `bash .github/ci/package_pages.sh`.
- Validate the snapshot with `python3 -B scripts/import_transfer_sources.py --check`.
- Test the packaged engine with `node scripts/check_transfer_audits.cjs "$(bash .github/ci/package_pages.sh)"`.
- Verify official source and capture references in `data/transfer/source-receipts.json`. Previous research is pinned at `a8550d8`.

The dated policy-QA evaluation uses a separate frozen dataset. Its grades do not measure credit awards or the multi-school audit. The public site requires an approved merge and deployment to serve this branch.
