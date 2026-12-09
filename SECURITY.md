# Security

Please report suspected vulnerabilities privately to a repository maintainer through a private contact listed on their GitHub profile. If none is available, open an issue asking for a private channel and leave out the technical details. Never include credentials, transcripts, student data, or exploit details in a public issue.

## Security review

Scope covers the public GitHub Pages site, the checked-in Python CLI and benchmark tools, GitHub Actions, and this project's local swarm database. The frozen accuracy benchmark was outside the review. A dash means the item is still open. Candidate fixes require review and CI before release.

| Item | Verdict | Evidence |
| --- | --- | --- |
| 1. Secrets in published files | PASS | The staged Pages artifact returned zero findings in Gitleaks 8.30.1. The history scan covered tracked documentation and browser sources. The repository contains no tracked notebooks or `dist/` files. |
| 2. Credential ignore rules | FIXED | `.gitignore` covers environment files, keys, token files, Kaggle credentials and private-data directories. Verified with `git check-ignore`. |
| 3. Git history and GitHub secret scanning | PASS | Gitleaks scanned all refs after an all-branch fetch. The 20 generic matches were digests and fixture strings. GitHub reports secret scanning and push protection enabled. |
| 4. Row-level security | N/A | The deployed site has no application database. The swarm database is a local operator tool. |
| 5. External data validation | PASS | `benchmarks/copilot/qa/validate_corpus.py` checks source, clause and question lineage. `copilot/course_eval.py` validates artifacts, courses, labels and splits before scoring. |
| 6. API authentication | N/A | The site serves static assets and has no application API routes. |
| 7. Data ownership | N/A | The app has no user accounts or stored student records. |
| 8. Account rate limits | N/A | The app has no login, signup or reset endpoints. |
| 9. AI rate limits | N/A | Pages has no model endpoint or provider credential. The shipped Ollama CLI uses loopback and makes one selection call per verified question. |
| 10. AI and cloud spending | — | Production Pages has no billed inference path. Checked-in frontier code requires a caller-supplied transport. Account-level Gemini billing and Colab unit settings were outside the repo review. |
| 11. SQL parameters | PASS | Product and Pages code do not use SQL. The local swarm board uses parameter binding for application data and constant SQL for schema and operator statements. |
| 12. Browser rendering | FIXED | The showcase renders external text using DOM nodes and `textContent`. Bundled citation URLs receive an HTTPS and URL-credential check before becoming links. The browser audit checks that a non-HTTPS corpus URL stays inert. |
| 13. CORS | N/A | The site has no app server or browser API integration. The Ollama CLI is a local Python client. |
| 14. HTTPS and HSTS | PASS | The Pages API reports HTTPS enforcement and the live response includes HSTS. No HTTP asset or link appeared in shipped HTML, CSS or JS. |
| 15. Cookies | N/A | The app sets no cookies. |
| 16. Password and account storage | N/A | The app has no accounts or password storage. |
| 17. Sessions and tokens | N/A | There are no application sessions or issued user tokens. |
| 18. CSRF | N/A | The app has no server-side mutations. |
| 19. Uploads | N/A | The public site accepts form selections and search text. It has no file uploader. |
| 20. Storage buckets | N/A | The product uses GitHub Pages assets and has no provisioned storage buckets. |
| 21. Webhooks | N/A | The app does not receive webhooks. |
| 22. Error reporting | FIXED | The typed-question CLI returns a generic message and exit 2 for malformed input or unavailable evidence. The student UI already uses a fixed unavailable-evidence message. |
| 23. Logs and evidence privacy | — | The scan found operator filesystem details in historical handoffs. Existing archived evidence needs a separate disposition before this row can pass. |
| 24. Dependency advisories | FIXED | npm audit found zero advisories. pip-audit flagged Black 24.10.0. The patched Black 26.10.1 lock set audits cleanly. |
| 25. Dependency identity and pins | PASS | The Python CI requirement set resolved by exact version on PyPI. Python requirements use version pins, while npm also verifies package integrity hashes. npm resolved the integrity-pinned browser lock. Action commit IDs were resolved against each upstream tag. |
| 26. Untrusted catalog text | PASS | `copilot/agent.py` serializes the question and passages as JSON data. The new `test_catalog_text_cannot_supply_a_policy_decision` puts misleading text in a catalog comment and checks that a model-supplied decision is withheld and a valid source selection preserves the existing policy decision. |
| 27. Agent inputs and compute boundaries | — | The security track ran local scanners and tests. No model calls ran. Credentials and full historical compute access could not be attested from repository contents. |
| 28. Actions, tools and skills | FIXED | External Actions use full commit pins. This audit used local Git, GitHub/T3 PR tools, Gitleaks, pip-audit, npm audit and Playwright/axe. A Claude reviewer checked the candidate through T3 Code. The audit resolved the Action pins directly from the upstream Git tags. The local project review workflow is documented in `.omp/skills/independent-review/SKILL.md`. |
| 29. Security headers | FIXED | Each Pages entry point declares a strict CSP and no-referrer policy. Pages supplies HSTS. Pages cannot configure custom response headers here, so framing remains possible and nosniff is controlled by the host. CSP meta cannot set frame-ancestors or HSTS. |
| 30. Independent defensive review | FIXED | A blind cross-family review identified missing URL checks and an incomplete prompt-boundary test. The candidate addresses those findings. The review used source inspection and neutral local tests. CUDA kernels and tensor deserialization are outside this repository. |

## CI and settings

Verification runs on `pull_request`, `push` and explicit workflow dispatch. The workflow grants read-only repository access. The reusable Pages package job has contents-read access. Only its deployment job gets Pages and identity write access, and the deployment job checks for `refs/heads/main`.

GitHub reports that `main` is unprotected and private vulnerability reporting is disabled. Dependabot security alerts are disabled. These are repository settings.

| Dependabot PR | Disposition |
| --- | --- |
| #5 mypy | Open. Quality and browser failed at its current head. No advisory from this audit requires that upgrade. |
| #6 packaging | Open. Browser failed at its current head. No advisory from this audit requires that upgrade. |
| #7 pathspec | Open. Browser failed at its current head. The security candidate pins the same version as a patched Black dependency. |
| #8 pyflakes | Open. Browser failed at its current head. No advisory from this audit requires that upgrade. |
| #9 mypy-extensions | Open. Browser failed at its current head. No advisory from this audit requires that upgrade. |
