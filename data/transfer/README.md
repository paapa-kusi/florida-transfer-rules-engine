# Transfer source snapshot

Observed December 11, 2026 UTC. The browser snapshot contains 4,241 decision and rule records. Collapsing versions and repeated observations by origin, destination, course bundle, target, disposition and program leaves 3,785 distinct identities.

| Evidence | Distinct identities |
| --- | ---: |
| UF Warrington business prerequisite matches | 40 |
| UCF named Valencia course matches | 1,807 |
| USF named course matches | 572 |
| USF explicit no-equivalent results | 1,362 |
| Santa Fe to UF physics matches derived from the statewide numbering rule | 4 |

All five sending colleges are represented at UF and USF. The UCF observation covers Valencia. Equivalency sources support planning. The receiving university determines individual transfer awards and program applicability.

- **UF business.** The table explicitly pairs each Florida origin course or bundle with a UF tracking course. It gives no effective dates. Broward's `ACG 2001` and `ACG 2011` form one bundle for `ACG 2021`. The Florida State College at Jacksonville and UF catalogs give their respective `ACG 2021` courses 3 and 4 credits. The admissions checklist comes from its own section and treats `MAC 2233` and `MAC 2311` as alternatives. [Warrington matrix](https://warrington.ufl.edu/current-students/undergraduate/advising/course-equivalencies/#equivalent-universal-tracking-courses) · [UF business admissions](https://warrington.ufl.edu/admissions-aid/undergraduate-admissions/#h-3-complete-your-prerequisite-courses-baba-and-bsba) · [FSCJ catalog](https://catalog.fscj.edu/courses/1000961) · [UF catalog](https://catalog.ufl.edu/UGRD/courses/accounting/)
- **UCF.** A guest browser search returned 1,842 Valencia rows. Thirty-one rows assign generic reviewed credit, including subject-level `1000R`, `2000R` and `3000R` codes. Four rows lack a sending identifier. Those 35 rows provide no named mapping. The table supplies neither effective dates nor credit hours. To find a cited row, search for Valencia College in the portal and open its table. [UCF Registrar and portal link](https://registrar.ucf.edu/transfer-student-resources/)
- **USF.** Active lookup records with a single named target, or an empty target list plus USF’s explicit no-equivalent disposition, are eligible. Pseudo-course targets and unresolved or unrepresentable records were omitted. Only non-placeholder validity dates were retained. Zero or absent hour values are left unknown. Each included row links to the public tool and identifies its source record and receipt. The receipt contains the actual read-only search request, UTC observation and response digest. The query prefixes reflect the bounded sample. Full `NUR` search results were captured across all five colleges and passed through the same filter. [USF public lookup](https://main.d15lv3xo04q0ui.amplifyapp.com/search) · [USF transfer office](https://www.usf.edu/undergrad/transfer-student-success/transfer-resources/transfer-credit-new.aspx)
- **UF Computer Science (CISE).** The UF Registrar’s statewide numbering rule connects four Santa Fe 2026–27 physics lecture and lab identifiers to the same identifiers in the UF catalog. These four matches are marked as rule-derived. CISE specifies Physics I with lab at application, then both Physics I and II with labs before enrollment, subject to its tracking-course, grade and GPA requirements. The checklist covers the four physics identifiers. [Registrar’s rule](https://registrar.ufl.edu/registration/transfer-credits) · [Santa Fe catalog](https://epublic.sfcollege.edu/eSfcc?BEG_ACAD_YR=&ORG_CD=1850&ORG_TITLE_NAM=PHYSICS&hptAppId=SR1097P&hptExec=Y&hptUIRecordPackage=sr1097p.pkg.&hptRecord=SR1097UI1) · [UF physics catalog](https://catalog.ufl.edu/UGRD/courses/physics/) · [CISE transfer requirements](https://cise.ufl.edu/admissions/transfer/cps-transfer-requirements/)

[Source receipts](source-receipts.json) record the scope and exact observations. The export contains course identifiers, dispositions, bounded credit quantities and provenance. It excludes course descriptions and raw publisher content. The sources were available without sign-in. Their notices did not establish a dataset license. The December 11 observation found the reviewed UF, FSCJ and USF paths allowed by robots rules. The UCF portal, UF Registrar and Santa Fe catalog hosts returned 404 for robots files. For UCF, the normal browser guest path worked.

## Verify or re-observe

Run the offline validator first.

```sh
python3 -B scripts/import_transfer_sources.py --check
```

The recorded queries can be re-observed in an ignored local directory. The browser capture requires Playwright and installed Chrome. Re-observation may return different records or dates as publishers update their sources.

```sh
python3 -B scripts/import_transfer_sources.py --recapture private/transfer-refresh
node scripts/capture_ucf_transfer.mjs private/transfer-refresh
python3 -B scripts/import_transfer_sources.py --captures private/transfer-refresh
```
