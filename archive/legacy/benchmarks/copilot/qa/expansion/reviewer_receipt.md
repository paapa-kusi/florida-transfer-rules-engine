# Expansion intake review

The December 6, 2026 intake contains 194 normalized-distinct question texts from 20 institutional pages or documents. The 23 published-FAQ paraphrases listed in the existing pilot bring the raw total to 217 normalized-distinct texts. All four institution counts and both intake digests matched the manifest. One independent review found 159 expansion items with enough published FAQ support to send to a second reviewer. The intake total measures wording variety. It does not establish 217 distinct claims, 217 eligible evaluation items, or new benchmark performance.

| Institution | Intake | Eligible for blind review | Proposed development | Proposed holdout |
| --- | ---: | ---: | ---: | ---: |
| UF | 52 | 49 | 26 | 23 |
| UCF | 39 | 31 | 9 | 22 |
| FSU | 34 | 17 | 12 | 5 |
| USF | 69 | 62 | 28 | 34 |
| Total | 194 | 159 | 75 | 84 |

[Row review](review_rows.jsonl) gives every intake ID a disposition. The 159 eligible rows have publisher question-and-answer support, an answer locator, and a content family. The locators use page and a distinguishing section or FAQ prompt description. The UCF Nursing PDF links are page-specific. Pages without stable subsection URLs still require locating the described entry on the page. The ignored first-pass label file records the required facts, prohibited overclaims, source URL, section, disposition and observation date. It contains 159 proposed answers and no assessment of predictions.

## Reasons for exclusion

| Disposition | Rows | What to resolve |
| --- | ---: | --- |
| Rights quarantine | 15 | The Tallahassee State College terms restrict automated access and reproduction. Keep the public citation metadata and seek another authorized source or clear permission before future intake. |
| Revise prompt | 7 | The cited text answers only part of the question, answers a different question, or gives a prerequisite milestone where the prompt expects a scheduling interval. |
| Pilot overlap | 5 | Four broader questions overlap a pilot answer. One DirectConnect question repeats the pilot guarantee claim. |
| Authority conflict | 4 | UF Preview links in-person and virtual wording; USF advising guidance conflicts with Admissions on timing, notification and transcript requirements. |
| Check governing policy | 2 | The USF lookup FAQ cannot establish a general credit grade floor or graduation residence requirement without the controlling policy. |
| Repeated expansion claim | 1 | The two USF contacts and pre-enrollment advising questions call for largely the same answer. |
| Check temporal scope | 1 | The UCF orientation account-delay FAQ is framed around Spring 2027; the intake question omits the term. |

The DirectConnect pending-score and retest rows stay together because they share the same application decision but depend on different facts about existing scores. The FSU post-submission changes row repeats the pilot major-change mechanism and can be narrowed to other update types. The USF credit rows distinguish the preliminary lookup, official credit award, and applicability to a degree. The two USF Nursing pages share a group because the FAQ content repeats across them. Questions about the Accelerated Second Degree route have their own family and remain in the same group as the related Nursing FAQs.

The FSU adviser/materials FAQ agrees with the current Admissions application checklist on the reviewed transcript and exam claims. USF Admissions distinguishes processing time for documents from time to decision and describes different notification channels across its own pages. A comparison of FAQ wording can be made separately from a current admissions answer. [FSU Admissions application](https://admissions.fsu.edu/transfer/apply) · [USF admissions requirements](https://www.usf.edu/admissions/transfer/admission-information/academic-requirements.aspx) · [USF admissions deadlines](https://www.usf.edu/admissions/transfer/admission-information/dates-deadlines.aspx) · [USF decision FAQ](https://admissions.usf.edu/blog/your-usf-college-admissions-questions-answered) · [USF applicant next steps](https://www.usf.edu/admissions/transfer/next-steps/check-application-status.aspx)

## Access and reuse

All 20 public URLs gave readable publisher previews. Tallahassee State College publishes the Aspire route as the sending institution. USF Admissions confirms the official hosted equivalency app by linking to its host. The app's public FAQ was readable by a direct GET. No lookup, review request, account action, contact, or form submission was performed. [TSC Aspire FAQ](https://www.tsc.fl.edu/academics/transfer-services/transfer-faqs/) · [USF Admissions confirmation](https://www.usf.edu/admissions/transfer/admission-information/academic-requirements.aspx)

The reviewer checked 17 host-level `robots.txt` endpoints. Fourteen returned text without a wildcard disallow matching the registered FAQ paths. UF Engineering also lists specific crawler agents, including GPTBot, under different rules than the wildcard. TSC and USF St. Petersburg returned 404 for robots. USF Health returned 403 for robots; two USF Nursing pages were verified using already available public page previews only. The Nurse FAQ cohort is eligible for a human source check using public pages. Any automated collection of those pages needs an independent access check. Robots status is recorded separately from copyright and applicable terms.

TSC expressly restricts automated access without written permission and limits copying, modification and redistribution. Its 15 rows remain quarantined even though the page was publicly readable. The other publisher notices reviewed did not establish a license to distribute FAQ wording or raw source files. This receipt includes URLs, section descriptions and original factual paraphrases under the limited public-citation scope recorded by the intake. No raw publisher files or student records were retained. The intake questions refer to generic processes, including where a student might find an ID or status, without providing any student's identifier, status or records. [TSC terms, §3](https://www.tsc.fl.edu/about/college/legal/terms-and-conditions/) · [UF standard disclaimer](https://it.ufl.edu/media/itufledu/documents/governance/web-services/Standard-Web-Disclaimer.pdf#page=1) · [UCF copyright policy](https://policies.ucf.edu/documents/2-103.pdf#page=1) · [FSU copyright notice](https://www.fsu.edu/copyright) · [USF FAQ copyright notice](https://www.usf.edu/undergrad/transfer-student-success/transfer-resources/faqs.aspx)

Public FAQs and advising guidance can answer questions about what the publisher reports within the named institution, campus, pathway or edition. They cannot certify an individual's eligibility, course award, degree progress or admission. The observed date records when this reviewer found the text. It does not establish past availability or effective dates. Only the UCF RN-to-BSN deck provides a 2026 source edition in this intake; its answers have separate page 28 and 29 evidence URLs.

## Proposed partitions

[Split proposal](split_proposal.json) uses the 159 eligible IDs and keeps every content family and publisher source group within one partition. It inherits the pilot assignment whenever the same source group recurs. Linked groups stay together where evidence or answer families overlap across pages. The proposal includes nine publisher groups in each partition and 13 components after collapsing the listed links. Holdout labels should remain outside development and the 66-question pilot keeps its existing assignments.

Local verification ran the intake/digest and partition checks in `build/copilot/expansion-labels-a/assemble.py` and `python3 -B benchmarks/copilot/qa/validate_corpus.py`. The pilot validator confirmed 66 questions, 16 sources and 68 evidence clauses. The full suite passed 359 tests with `python3 -B -m unittest discover -s tests`. The first-label file is `build/copilot/expansion-labels-a/labels.jsonl` and remains ignored. Its SHA-256 is `e4040b8048b54e924799c8aec7ea5bce789ced941ecf46d588d21f4708183f29`.

A blind reviewer can now independently review the eligible IDs and citations. Reconcile claims, authority, scope and disputed rows before freezing the benchmark or evaluating predictions. The 159 eligible expansion items plus 23 pilot FAQ texts give at most 182 before checking readiness and overlap across the combined cohorts. More eligible, distinct publisher questions are required to reach 200.

## Second label receipt

An independent second pass covered all 159 proposed question IDs without seeing first-pass labels or predictions. Both passes used an answer disposition for all 159. Cohen's κ for the expansion alone is undefined because every item occupies the same category in both passes. The second pass identified overlapping FAQ locators and different wording across official program pages. Claim-level and citation agreement are still pending. The second-pass label file stays in the ignored build directory and has SHA-256 `53a9c423d18126feddee6fba4aaeab388334393a44111f8a69d42f821afc19d8`.
