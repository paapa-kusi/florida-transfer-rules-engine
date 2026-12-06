# Transfer Pathway Auditor

![Transfer Pathway Auditor showing a dated college rule, its decision, and the evidence used](docs/images/showcase.png)

Change a term, not the applicant. See the same hypothetical record move from UF CLAS Computer Science transition review to a missing prerequisite. Then test how Indian River State College joining DirectConnect changes the documented route to UCF, not admission to a specific major.

## Try it in your browser

If you're viewing this repository online, choose **Code → Download ZIP** and unzip it. If you already have the project folder, skip that step. Open **`showcase/index.html`** in your browser. No Python, account, or server is required.

- **Start with Florida · UF CLAS CS Fall 2026 vs Spring 2027.** The same fictitious Santa Fe record is missing Physics II and lab and has completed the other prerequisites. Fall returns **Transition review** and Spring returns **Selected check not met**. Credit equivalence and eligibility remain unknown. The event timeline uses synthetic dates to illustrate proposal, approval, opening, and the evidence cutoff.
- **Explore DirectConnect policy versions.** In **Florida · Policy change explorer**, try the IRSC cases before expansion, at the uncertain Fall 2025 cutoff, and with a current A.A. or A.S. Valencia is a separate named route.
- **Inspect evidence precedence.** Choose Florida · Evidence audit vs search. Compare matching clauses, context-only evidence, and the top text-search result. The limited-access cases show why a real award does not answer a different application stage.
- **Explore the Santa Fe snapshot.** Compare UF Economics and Engineering Computer Science examples under a December 3, 2026 policy snapshot. Try the Engineering CS case with a missing or below-C Physics I lab: the statewide A.A. route may apply even when a selected UF check is unknown or not met. No scenario confirms admission.
- **Change the date or college in the fictional lab.** Start on September 1 with continuity set to **Unknown**. Switch from Letters & Science to the fictional Legacy college and compare the outcomes and evidence IDs. Try October 1 and October 2 to see how a conflicting rule expires.
- **Inspect a historical exception.** Select **Historical Cal-GETC course** and compare matching, missing, and mismatched Area 4 evidence for the same fictional course. The exception comes from the official Cal-GETC standard.
- **Compare retrieval.** See the exact evidence sets returned by the temporal graph and by a keyword-only baseline. The graph matched **5/5** and the baseline **1/5** on five hand-labeled fictional queries. That shows what time filtering changes in this fixture, not general retrieval accuracy.

**Version regression:** the scoped evaluator matched **13/13** exact status-and-citation pairs; the same evaluator using only the latest version matched **7/13**. Wrong-version applications: **0 vs 6**. Unsupported positive named-route decisions: **0 vs 2**. Eight exact-match status labels were independently corroborated by an internal reviewer before they saw the implementation. The cases remain curated and hypothetical; no independent citation grading, student decisions, or external advisor validation.

**Independent review of the fixed-facts pair.** A December 6 retrospective source check supports Fall 2026 transition review and the unmet Physics II with lab prerequisite for UF’s Spring 2027 application term. The scoped evaluator matched both selected statuses and controlling citations. The latest-only evaluator matched one. Both cases use hypothetical coursework and overlap the curated regression set. Across the 25 evaluated frozen inputs, the scoped evaluator made zero wrong-version affirmatives and the latest-only evaluator made six. [Evaluation report](docs/florida-evaluation-report.md).

The IRSC board vote and launch dates are evidence events, not an exact effective date. The 2025 launch material uses broad A.S. language; the current operational note says there are no eligible IRSC A.S. programs. The explorer shows the scope and competing evidence without backdating the current rule. A named institution route is conditional, not a guarantee of the preferred term, major or limited-access program.

**Evidence retrieval regression:** on six curated boundary questions, the explicit stage/term/campus gate found **6/6** exact applicable-clause sets versus **2/6** for unfielded BM25 top one over the same seven public snippets. It surfaced **0** noncontrolling clauses versus **4**, and incorrectly returned evidence on **0/2** required abstentions versus **2/2**. BM25 is a search-only comparator, not an admissions system; the gate receives manually supplied scope metadata and depends on an audited, narrow clause registry. The parent reviewer independently derived the authority boundaries from the policy inputs before inspecting the implementation; this is not general retrieval accuracy or external student validation.

**Florida snapshot regression:** the scope-separated checks matched **10/10** source-derived pairs of outcomes versus **4/10** for a deliberately naive A.A.-only baseline. These curated cases are hypothetical, not actual decisions or a held-out validation set.

**Published outcomes:** UF’s Fall 2024 Common Data Set reports **5,870 applied, 2,633 admitted, and 2,124 enrolled** among all degree-seeking transfers at UF Main Campus. The demo displays these separately. They do not describe Santa Fe or either major and do not predict individual chances.

**Scope:** Florida coursework inputs are hypothetical. The Santa Fe cases are evaluated only under the verified snapshot; other dates return **Outside verified snapshot**. The version explorer only supports the explicitly modeled terms or snapshots and abstains for unverified versions. The date-and-college lab uses invented policies and synthetic student assertions. The historical lab uses one real, cited clause with fictional course and approval inputs. It evaluates whether one course contributes to one area, not certification, admissions, or academic advising.

## How it works

The Python engine matches rules by exact institution or receiving college, filters them by effective interval, and reports a decision with rule IDs and provenance. The browser demo uses data exported from that CLI rather than reimplementing the rules in JavaScript.

<details>
<summary>Run or verify the Python CLI (verified with Python 3.11.0)</summary>

```sh
/usr/local/bin/python3 -B app.py florida-clas-pair
/usr/local/bin/python3 -B evaluation.py
python3 -B app.py florida-retrieval
python3 -B app.py florida-versions
python3 -B app.py florida-clas-cs --term fall-2026 --physics-ii missing --other-prereqs complete
python3 -B app.py florida-directconnect --origin irsc --term dec-2026 --credential as-other
python3 -B app.py florida
python3 -B app.py florida-audit --program engineering-cs --aa yes --course MAC2311=B- --course MAC2313=C+ --course PHY2048=A- --course PHY2048L=unknown
python3 -B app.py demo
python3 -B app.py audit --date 2025-09-01 --certification legacy --continuity yes
python3 -B app.py historical
python3 -B app.py compare
python3 -B -m unittest discover -s tests -v
```

Use your Python 3.11 executable if it is installed at a different path. The [Florida evaluation report](docs/florida-evaluation-report.md) documents the frozen fixture counts and the independent label reconciliation command. Both evaluators abstain on the two frozen cases with an unsupported or missing DirectConnect origin. The 30 frozen inputs still have zero reconciled blind labels.

The custom command accepts only supported course codes and letter grades, `unknown` or `not-completed`; omitted courses remain unknown. It does not save inputs. Use hypothetical records only and do not paste private transcript details into a shell.

After changing the Python logic, regenerate and check the browser data:

```sh
python3 -B showcase/export.py
python3 -B showcase/export.py --check
node showcase/test.mjs
```

</details>

## Primary sources

- [UF CLAS Transfer Center, Computer Science](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/): the named Fall 2026 transition and Spring 2027 requirement.
- [UCF Board of Trustees, September 22, 2025](https://bot.ucf.edu/meeting/september-22-2025-board-of-trustees-meeting/), [current IRSC DirectConnect policy](https://irsc.edu/direct-connect-to-ucf/), [Valencia’s current catalog](https://catalog.valenciacollege.edu/articulationandtransferpathways/directconnecttoucf/directconnecttoucf.pdf), and [UCF’s DirectConnect guarantee](https://directconnect.ucf.edu/question/what-is-the-dc2ucf-guarantee/): why partner, term and awarded credential matter separately from statewide or major-level policy.

- [2026 Florida Statutes §1007.23](https://flsenate.gov/Laws/Statutes/2026/1007.23), [FLDOE 2+2 guidance](https://www.fldoe.org/schools/higher-ed/fl-college-system/dual-enroll-transfer/postsecondary-articulation), and [Santa Fe College articulation](https://www.sfcollege.edu/transfer/guaranteed/articulation.html): scope and boundaries of the statewide A.A. pathway.
- [UF CLAS Economics transfer criteria](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/) and [UF CISE Engineering Computer Science transfer requirements](https://cise.ufl.edu/admissions/transfer/cps-transfer-requirements/): the named programs' selected course criteria. The model does not comprehensively evaluate GPA, attempts, course equivalencies, deadlines or final review.
- [UF Common Data Set 2024–25, D2](https://data-apps.ir.aa.ufl.edu/public/cds/CDS_2024-2025_UFMAIN_Post_v1.pdf#page=19): real campus-wide application, admission and enrollment counts.

**Earlier lab references**

- [ICAS Cal-GETC Standards v1.4, §10.2(1)](https://icas-ca.org/wp-content/uploads/2026/07/Cal-GETC_Standards_1v4_Final_r.pdf#page=32): the basis for testing whether a formerly approved course can contribute to the same area even if its ASSIST listing is inactive.
- [ASSIST 2025–26 rollout notice](https://resource.assist.org/News/2025-2026-academic-year-is-now-live-on-assistorg): why an agreement or course listing needs a version and time scope.
- [UC Berkeley Letters & Science transfer policies](https://ls.berkeley.edu/prospective-students/new-policies-transfer-student-applicants): real-world motivation for modeling receiving-college scope separately. The fictional lab does not implement Berkeley's actual policies.

See [HANDOFF.md](HANDOFF.md) for the checks run and the limits of the demo.
