# UF Physics II student check

Open `showcase/copilot/index.html` from a fresh clone. The check applies to the Spring 2027 **application term**, residential UF CLAS Computer Science, for PHY 2054 or PHY 2049 and the corresponding lab. Select whether each component will be complete before transfer. The check can report the requirement met, not met, or completion not established. It cannot determine that a course from another institution is equivalent, that credit will be awarded, or that a student will be admitted. [Official UF guidance](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/)

The browser selects a precomputed outcome exported from the existing Python verifier. The only two inputs are fixed-status selections. They stay in the page and the check requires no account, network request, or model. Determinate results require the two registered clauses from the UF source snapshot observed December 6, 2026. The publisher page gives an application-term boundary and displays no publication date. The browser fails closed if the bundled result omits its required citations.

## Paired release check

The reference was fixed from the official requirement and independently reviewed before implementation. The nine status pairs exhaust the form's input domain. The baseline evidence browser offered no scoped decision for any pair. The updated journey returned six determinates with exact controlling IDs and three abstentions for unestablished completion. This checks interface fidelity on one policy slice. There is no sampling interval or held-out generalization estimate.

| Surface measure | Evidence browser | Student form and evidence browser |
| --- | ---: | ---: |
| Correct scoped results delivered in the interface | 0/9 | 9/9 |
| Uncompressed HTML, JavaScript, generated data and CSS | 57,653 bytes | 55,388 bytes |
| Product physical lines across the repository | 7,117 | 7,063 |
| Maximum product Python and JavaScript CC | 10 and 8 | 10 and 8 |

The in-page benchmark dashboard and its compiled metrics were removed. The same public reports remain linked from the page. The repo is still 1,428 product lines above the original budget. The scoped change makes no head-to-head latency claim. [Decision record](../adr/0014-uf-student-check.md)

```sh
python3 -B benchmarks/copilot/export_pilot.py --check
python3 -B scripts/check_product_budget.py --offline
```

The second command exits 1 while the existing repository-wide product size gate remains unmet. The [browser audit](../../showcase/copilot/browser-audit.mjs) checks every pair at 390, 768 and 1440 px, verifies citations, checks layout and axe, and exercises a missing-citation failure.
