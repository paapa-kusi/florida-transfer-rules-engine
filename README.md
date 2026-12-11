# Florida Transfer Pathway Auditor

Check how a completed course is listed at a destination university, what remains for a reviewed prerequisite, and which official source supports the result.

[Open the course audit](https://paapa-kusi.github.io/florida-transfer-rules-engine/showcase/copilot/) · [Verification workflow](https://github.com/paapa-kusi/florida-transfer-rules-engine/actions/workflows/verify.yml)

## Run locally

```sh
open "$(bash .github/ci/package_pages.sh)/index.html"
```

On another operating system, open the printed `index.html` path in a browser after running the packaging script. The page works offline and sends no transcript or selected course to a server.

The default audit compares **FSCJ ACG 2021** with **UF ACG 2021** for Warrington business prerequisites. The source catalog shows **3 credits** and the UF catalog shows **4 credits**. The audit shows the difference and the documented match. Ask UF how those hours apply to your degree. The Broward example shows why ACG 2001 alone leaves its two-course bundle incomplete. [UF mapping table](https://warrington.ufl.edu/current-students/undergraduate/advising/course-equivalencies/) · [FSCJ catalog](https://catalog.fscj.edu/courses/1000961) · [UF catalog](https://catalog.ufl.edu/UGRD/courses/accounting/)

## Evidence and verification

- The snapshot contains 2,419 distinct published matches, 1,362 explicit USF no-equivalent results, and four separate matches derived from the statewide numbering rule. It covers Broward, FSCJ, Miami Dade, Santa Fe and Valencia. Destinations are UF, USF and UCF. [Coverage and source receipts](data/transfer/README.md)
- A published denial, an incomplete bundle and a course absent from the snapshot get different results. For a requested term, the audit requires evidence that covers that term. A catalog observation date identifies when the source was checked.
- The test deck uses authored student scenarios grounded in public records. It measures whether the shipped interface's decision engine reproduces those records and withholds out-of-period claims. Real student outcomes require a different study. [Frozen scenarios](data/transfer/student-audit-questions.json)

| Packaged auditor, frozen student scenarios | Observed | 95% Wilson interval |
| --- | ---: | ---: |
| Exact disposition on covered scenarios | 79/79 | 95.4–100% |
| Correct withholding on unsupported term scenarios | 26/26 | 87.1–100% |
| Wrong-version affirmatives across all scenarios | 0/105 | 0–3.5% |

The first replay matched 71/79 covered scenarios. The table reports the unchanged regression deck after the full USF nursing capture fixed all eight misses. Cases share source tables, and the item-level intervals do not account for that dependence.


```sh
python3 -B scripts/import_transfer_sources.py --check
node scripts/check_transfer_audits.cjs "$(bash .github/ci/package_pages.sh)"
```

Prior experiments and historical notes remain available at the [pre-audit revision](https://github.com/paapa-kusi/florida-transfer-rules-engine/tree/a8550d8a876d2fca634a512bf983c73ba06dbe06). The [security policy](SECURITY.md) explains vulnerability reporting. [MIT license](LICENSE)
