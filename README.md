# Transfer Pathway Auditor

![Transfer Pathway Auditor showing a dated college rule, its decision, and the evidence used](docs/images/showcase.png)

Start at **Santa Fe College → University of Florida**. See where Florida’s statewide A.A. route ends, where each UF major’s published checks begin, and what the available evidence cannot decide.

## Try it in your browser

If you're viewing this repository online, choose **Code → Download ZIP** and unzip it. If you already have the project folder, skip that step. Open **`showcase/index.html`** in your browser. No Python, account, or server is required.

- **Start with Florida.** Compare UF Economics and Engineering Computer Science examples under a December 3, 2026 policy snapshot. Try the Engineering CS case with a missing or below-C Physics I lab: the statewide A.A. route may apply even when a selected UF check is unknown or not met. No scenario confirms admission.
- **Change the date or college in the fictional lab.** Start on September 1 with continuity set to **Unknown**. Switch from Letters & Science to the fictional Legacy college and compare the outcomes and evidence IDs. Try October 1 and October 2 to see how a conflicting rule expires.
- **Inspect a historical exception.** Select **Historical Cal-GETC course** and compare matching, missing, and mismatched Area 4 evidence for the same fictional course. The exception comes from the official Cal-GETC standard.
- **Compare retrieval.** See the exact evidence sets returned by the temporal graph and by a keyword-only baseline. The graph matched **5/5** and the baseline **1/5** on five hand-labeled fictional queries. That shows what time filtering changes in this fixture, not general retrieval accuracy.

**Florida regression:** the scope-separated checks matched **10/10** source-derived pairs of outcomes versus **4/10** for a deliberately naive A.A.-only baseline. These curated cases are hypothetical, not actual decisions or a held-out validation set.

**Published outcomes:** UF’s Fall 2024 Common Data Set reports **5,870 applied, 2,633 admitted, and 2,124 enrolled** among all degree-seeking transfers at UF Main Campus. The demo displays these separately. They do not describe Santa Fe or either major and do not predict individual chances.

**Scope:** Florida coursework inputs are hypothetical and the records are evaluated only under the verified snapshot. Dates outside it return **Outside verified snapshot**. The date-and-college lab uses invented policies and synthetic student assertions. The historical lab uses one real, cited clause with fictional course and approval inputs. It evaluates whether one course contributes to one area, not certification, admissions, or academic advising.

## How it works

The Python engine matches rules by exact institution or receiving college, filters them by effective interval, and reports a decision with rule IDs and provenance. The browser demo uses data exported from that CLI rather than reimplementing the rules in JavaScript.

<details>
<summary>Run or verify the Python CLI (Python 3.11+)</summary>

```sh
python3 -B app.py florida
python3 -B app.py florida-audit --program engineering-cs --aa yes --course MAC2311=B- --course MAC2313=C+ --course PHY2048=A- --course PHY2048L=unknown
python3 -B app.py demo
python3 -B app.py audit --date 2025-09-01 --certification legacy --continuity yes
python3 -B app.py historical
python3 -B app.py compare
python3 -B -m unittest discover -s tests -v
```

The custom command accepts only supported course codes and letter grades, `unknown` or `not-completed`; omitted courses remain unknown. It does not save inputs. Use hypothetical records only and do not paste private transcript details into a shell.

After changing the Python logic, regenerate and check the browser data:

```sh
python3 -B showcase/export.py
python3 -B showcase/export.py --check
node showcase/test.mjs
```

</details>

## Primary sources

- [2026 Florida Statutes §1007.23](https://flsenate.gov/Laws/Statutes/2026/1007.23), [FLDOE 2+2 guidance](https://www.fldoe.org/schools/higher-ed/fl-college-system/dual-enroll-transfer/postsecondary-articulation), and [Santa Fe College articulation](https://www.sfcollege.edu/transfer/guaranteed/articulation.html): scope and boundaries of the statewide A.A. pathway.
- [UF CLAS Economics transfer criteria](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/) and [UF CISE Engineering Computer Science transfer requirements](https://cise.ufl.edu/admissions/transfer/cps-transfer-requirements/): the named programs' selected course criteria. The model does not comprehensively evaluate GPA, attempts, course equivalencies, deadlines or final review.
- [UF Common Data Set 2024–25, D2](https://data-apps.ir.aa.ufl.edu/public/cds/CDS_2024-2025_UFMAIN_Post_v1.pdf#page=19): real campus-wide application, admission and enrollment counts.

**Earlier lab references**

- [ICAS Cal-GETC Standards v1.4, §10.2(1)](https://icas-ca.org/wp-content/uploads/2026/07/Cal-GETC_Standards_1v4_Final_r.pdf#page=32): the basis for testing whether a formerly approved course can contribute to the same area even if its ASSIST listing is inactive.
- [ASSIST 2025–26 rollout notice](https://resource.assist.org/News/2025-2026-academic-year-is-now-live-on-assistorg): why an agreement or course listing needs a version and time scope.
- [UC Berkeley Letters & Science transfer policies](https://ls.berkeley.edu/prospective-students/new-policies-transfer-student-applicants): real-world motivation for modeling receiving-college scope separately. The fictional lab does not implement Berkeley's actual policies.

See [HANDOFF.md](HANDOFF.md) for the checks run and the limits of the demo.
