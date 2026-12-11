# Florida transfer policy scopes: statewide 2+2, IRSC/UCF DirectConnect, UF CLAS Computer Science

Observation date for all fetches below: 2026-12-06 (retrieved by WebFetch, which returns a model-extracted summary, not raw bytes; the quotes are as returned by that tool). Where the repo's blind packet (docs/florida-results-blind-2026-12-06.json, observed 2026-12-06T06:44:26Z, with SHA-256 receipts) is cited, I did not independently re-hash. Labels: VERIFIED = read today with the locator given; REPO-ONLY = taken from repo artifacts, not re-read; UNKNOWN = not found, with where I looked.

## (a) Statewide 2+2 / A.A. articulation scope

### Takeaway
Section 1007.23 F.S. guarantees A.A. graduates upper-division admission to a state university or an FCS baccalaureate institution, but expressly excludes limited-access, teacher-certification and audition programs. The statute proves a system-level guarantee, not admission to any particular institution or major. FLDOE returned HTTP 403 today, and I found no SBE or BOG rule text, so those parts are unknown.

### Cited Findings
- VERIFIED. Publisher: Florida Senate (flsenate.gov), 2026 Florida Statutes, s. 1007.23(2)(a). The guarantee is that an A.A. graduate "must be granted admission to the upper division of a:" state university or FCS baccalaureate institution. Observed 2026-12-06. — [s.1007.23](https://www.flsenate.gov/Laws/Statutes/2026/1007.23)
- VERIFIED. Same section, (2)(a)1 and 2: the exception reads "except for a limited access or teacher certification program or a major program requiring an audition." This is the statutory basis for scope (c). — [s.1007.23](https://www.flsenate.gov/Laws/Statutes/2026/1007.23)
- VERIFIED. s. 1007.23(8): "2+2" targeted pathway agreements give "guaranteed access to the state university and a degree program at that university." Each FCS institution and state university must execute at least one by 2019-2020. Students must enroll before 30 credit hours, complete an A.A., and meet the university's transfer requirements. This is a separate, narrower construct from the general A.A. guarantee. — [s.1007.23](https://www.flsenate.gov/Laws/Statutes/2026/1007.23)
- VERIFIED. History note: amendments from 2002 through the most recent, "s. 3, ch. 2021-162". So the 2026 text carries no post-2021 session-law amendment. Publication and version id: "2026 Florida Statutes". — [s.1007.23](https://www.flsenate.gov/Laws/Statutes/2026/1007.23)
- REPO-ONLY. policy/florida-sources.json "fldoe-2plus2" cites the FLDOE postsecondary-articulation page (observed 2026-12-03) for the claim that the A.A. pathway guarantees admission to one state university, not a chosen institution or program. I could not re-read it. — [FLDOE page](https://www.fldoe.org/schools/higher-ed/fl-college-system/dual-enroll-transfer/postsecondary-articulation)

### Inferences
- The statute is the outermost layer. DirectConnect (b) and UF criteria (c) sit inside it, and the limited-access exception in (2)(a)1 is why a statewide guarantee cannot answer a limited-access major question.
- The statute proves nothing about UF or UCF course lists, or about any term-specific effective date.

### Gaps
- FLDOE page: HTTP 403 Forbidden on 2026-12-06. Stopped; no bypass attempted. Page date and wording unknown.
- SBE Rule 6A-10.024 F.A.C., BOG Reg. 6.004 and BOG Reg. 6.002: not fetched (flrules.org and flboe.org not attempted). The FTIC/dual-enrollment boundary is cited by the repo only via UCF's FAQ, which I did not re-read. Unknown.
- No statewide-articulated A.S. text was read. The partner pages mention "statewide articulated" A.S. (see b).

## (b) Institution-specific partner program: IRSC/UCF DirectConnect

### Takeaway
IRSC joined in 2025: UCF's own news says Fall 2025, and the multi-college resolution lists IRSC as a current partner as of September 2025. The IRSC board ratification date is unknown. UCF's trustees committee recommended the consortium agreement (AESC-4) on 2025-09-22. IRSC's news item of 2025-09-29 says A.A. or A.S., but IRSC's live page says it does not currently offer qualifying A.S. programs. No rescission or sunset was found, and none of the pages states a catalog year or an exact effective date.

### Cited Findings
Timeline, each date typed:
- 2005-11-09, original executed resolution (five institutions; IRSC not among them). VERIFIED in the Valencia packet: "on November 9, 2005, the original five institutions ... executed". — [Valencia board item](https://valenciacollege.edu/about/board-of-trustees/documents/2025-09-11-reaffirmation-direct-connect-partnership-commitment-and-adoption-revised-resolution.pdf)
- 2025-09-11, Valencia District Board item "Reaffirmation of DirectConnect to UCF partnership commitment and adoption of revised Joint Resolution" (memo date; meeting and vote date not shown in the text I read). Publisher: Valencia College. Quote: "unanimously agreed to invite Indian River State College (IRSC) to the join the Consortium at IRSC's request in 2025". Also lists IRSC among current partners. The resolution replaces the original resolution, the Regional Partnership Operational Plan and the First Addendum. Section 2 Operations: guarantee "for all Consortium Associate in Arts (A.A.) graduates, selected Associate in Science (A.S.) graduates" and S.A.A.T. graduates. Section 6: "not a legally binding contract". Admission is "consistent with University and Florida Board of Governors policies". The signature block for IRSC (President Timothy Moore, Board Chair Christa Luna) is blank, with no dates. The document is Valencia's copy, so it does not prove an IRSC board vote. — [Valencia PDF](https://valenciacollege.edu/about/board-of-trustees/documents/2025-09-11-reaffirmation-direct-connect-partnership-commitment-and-adoption-revised-resolution.pdf)
- 2025-09-22, UCF Board of Trustees Academic Excellence and Student Success Committee (publisher: UCF BOT). Draft minutes p. 3, "DirectConnect to UCF Consortium Agreement (AESC-4)": "The agreement also adds an additional state partner, Indian River State College." Vote: "was unanimously recommended for approval." This is a committee recommendation. The minutes are marked draft and the signature lines are blank. I did not find the full-board ratification date or an effective date. Meeting page: https://bot.ucf.edu/meeting/september-22-2025-board-of-trustees-meeting/ (listed the committee meeting 8:45-10:15 am and the minutes link; the page text did not itself contain AESC-4). — [Draft minutes PDF](https://bot.ucf.edu/wp-content/uploads/sites/31/2025/10/AESC-Minutes_09.22.25_Draft.pdf)
- 2025-09-29, IRSC news release (issuer-dated, publication). Dateline "FORT PIERCE, Fla. (September 29, 2025)". Eligibility: "an Associate in Arts (A.A.) or Associate in Science (A.S.) degree" and "students and alums who obtain, or have previously obtained" a degree. The only launch reference is a photo caption, "IRSC's launch into DirectConnect to UCF". The release names no board approval, no effective term and no limited-access caveat. — [IRSC news](https://irsc.edu/news/indian-river-state-college-university-of-central-florida-partner-to-establish-transfer-agreement/); the same text is at [irsc.edu/?p=19773](https://irsc.edu/?p=19773) (headline "DirectConnect to UCF to offer streamlined transfers ..." per search listing; the fetch returned the same dateline)
- 2025-10-20, UCF Today article by Kyle Martin (publication). Quote: "In Fall 2025, Indian River State College became the seventh partner to join the consortium." This is the only effective-term evidence found, and it is a news statement, not an agreement clause. — [UCF News](https://www.ucf.edu/news/20-years-of-directconnect-to-ucf-making-college-possible-for-more-students/)
- Live, observed 2026-12-06, IRSC DirectConnect page (WordPress creation date 2025-09-23 per repo blind packet, REPO-ONLY). Quotes: guarantees admission "(consistent with university policy)" to students who "earn an Associate of Arts" (the fetch tool's summary also says "statewide articulated Associate of Science"). "Admission to limited-access programs may require additional requirements." "Indian River State College does not currently offer any Associate in Science (A.S.) degree programs" meeting the requirements. The fetch found no start term, effective term, catalog year or prior-degree rule on the page. Students apply after "earned at least 45 college credits" (summary wording). — [IRSC page](https://irsc.edu/direct-connect-to-ucf/)
- Repo blind packet (REPO-ONLY) records the UCF FAQ and homepage (undated, observed 2026-12-06): IRSC is one of seven partners; A.S. transfer requires a statewide articulated A.S.-to-B.S. program (Criminal Justice, Hospitality Management, Nursing); FTIC/dual-enrollment boundary under BOG Reg. 6.002 with a 12-credit post-high-school threshold. — [UCF DC FAQ](https://directconnect.ucf.edu/faq/); [repo packet](docs/florida-results-blind-2026-12-06.json)
- Repo-recorded IRSC board PDFs (Aug 26, Sep 23, Oct 28, 2025): the blind packet reports them as HTTP 200 but image-only (0 extracted characters), so unreadable without OCR. I did not re-fetch them. Agendas for Sep 23 and Oct 28 reportedly have 0 mentions of UCF/DirectConnect. This is a negative check, not a finding on the vote date. — REPO-ONLY, docs/florida-results-blind-2026-12-06-method.md

Conflict: IRSC's 2025-09-29 release states A.A. or A.S.; IRSC's live legal note says no A.S. programs currently qualify; the consortium resolution says "selected" A.S. graduates (those are state-level articulated programs). The three are consistent only if the A.S. eligibility is limited to articulated programs that IRSC does not currently offer. The release is dated; the legal note is present tense and observed only 2026-12-06.

Date types, kept apart:
- Publication: 2025-09-29 (IRSC release), 2025-10-20 (UCF news), 2025-09-11 (Valencia memo date).
- Board action: UCF committee recommendation 2025-09-22 (draft minutes). IRSC DBOT date: UNKNOWN.
- Effective term: Fall 2025 (UCF news only).
- Catalog year: none stated on any IRSC/UCF page read.
- Observation: 2026-12-06.
- Student course completion and evaluation dates: not policy facts; they come from the synthetic student records (e.g., IRSC-02, an A.A. awarded May 2023, applying Spring 2027). The IRSC page does not restrict prior awards, so a past A.A. is only supported by the release's "have previously obtained" wording.

### Inferences
- A pre-Fall 2025 entry term (e.g., Summer 2025) is outside the documented partner window, on UCF's Fall 2025 statement. This depends on one news sentence.
- "As-of" present-tense wording ("does not currently offer") supports only the observation date. It does not support a Spring 2027 or Fall 2028 determination, so a future-term A.S. case should stay unknown.
- A DirectConnect award supports UCF institution-level admission only, and the limited-access caveat is explicit on the IRSC page.

### Gaps
- IRSC District Board of Trustees ratification date: UNKNOWN. Looked at the IRSC release and ?p=19773 (no mention), the Valencia copy (IRSC signature dates blank), and the repo's recorded unreadable minutes. Not read: any later IRSC minutes or the Nov 2025 and 2026 packets that web search surfaced (e.g., IRSC Feb 24, 2026 agenda packet), and the IRSC catalog (irsc.smartcatalogiq.com).
- UCF full Board of Trustees vote date and agreement effective date: UNKNOWN. Only the committee recommendation was found; the agenda packet (onboardmeetings) was not read.
- Rescission or sunset: none found on any page read (no search of 2026 board minutes beyond one web search). Treat as "not found," not "does not exist."
- Launch date: only "Fall 2025" (UCF) and a caption; no exact day.
- IRSC catalog wording on A.S. and prior awards: not read.

## (c) Restricted/limited-access major prerequisites: UF CLAS Computer Science

### Takeaway
UF CLAS's Computer Science list requires MAC 2311/2312/2313, PHY 2053 w/ lab (or 2048 w/ lab) and PHY 2054 w/ lab (or 2049 w/ lab). The page says Physics II with lab is required before transfer starting with the Spring 2027 application term, with Fall 2026 flexibility. The page shows no last-updated or publication date. The CISE (Engineering) list is a different list, with different mechanics.

### Cited Findings
- VERIFIED. Publisher: UF Academic Advising Center, CLAS Transfer Center, "Prospective Students," Computer Science section. Observed 2026-12-06. Course list: "Complete MAC 2311, MAC 2312, MAC 2313, PHY 2053 w/ lab (or 2048 w/ lab), and PHY2054 w/ lab (or 2049 w/ lab)." GPA: "Must typically have a minimum 3.0 overall GPA to be competitive. Must typically have a minimum 3.0 GPA on all attempts of these courses to be competitive." — [UF CLAS](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/)
- VERIFIED. Transition clause: "the addition of PHY2054 w/ lab (or PHY2049 w/ lab) as a pre-transfer requirement is new for the incoming class of Fall 2026 and beyond". Then: "During the Fall 2026 transition period, we will be more flexible with applicants who have completed all other prerequisites". Spring clause: "Starting with the Spring 2027 application term, PHY2054 w/ lab (or PHY2049 w/ lab) must also be completed prior to transfer for all applicants to this major." Same URL.
- VERIFIED. No last-updated, publication or effective date on the page; the only date is the footer "© 2026 University of Florida." Archive history: UNKNOWN (the repo's reconciliation file records a retrospective capture at 2026-12-06T05:49:33Z, SHA-256 3d1325e2..., and the blind packet one at 06:44:26Z with SHA 6b31d60d...; the two hashes differ, which is a dynamic-page observation, not evidence of a change). — [repo reconciliation](docs/florida-reconciliation-2026-12-06.json)
- VERIFIED. Different list: UF CISE CPS transfer page (Engineering). Critical Tracking: MAC 2311/2312/2313, PHY 2048 + 2048L, PHY 2049 + 2049L, COP 3502C. Rules: "Complete 3 of 6 with a C or better at application, and 5 of 6 by matriculation"; combined tracking GPA 2.5 or higher; PHY 2048/2048L at application; PHY 2049/2049L before matriculation. The page states no effective term or date. It does not mention CLAS. It also says "State College CS coursework will not meet requirements" for COP 3502C. So CLAS and CISE differ in the physics alternatives (CLAS accepts PHY 2053/2054 sequence; CISE lists only 2048/2049 with labs) and in the timing of Physics II. — [UF CISE](https://cise.ufl.edu/admissions/transfer/cps-transfer-requirements/)
- REPO-ONLY. UF CLAS page "Fully-Online Programs" callout redirects to CLAS UF Online; UF Online CS is out of scope of the residential page (UFCS-05). "At least half of the required prerequisite major courses" must be graded at review (Tips for Junior Transfers). I did not re-read these.

Date types: publication date UNKNOWN; effective terms are Fall 2026 (transition) and Spring 2027 application term (mandatory), both stated on the page; observation 2026-12-06; student course completion and evaluation dates come from synthetic cases only. The Spring 2027 date is an application term, and the page does not say whether it applies by entry term; do not equate application term with entry term.

### Inferences
- A student who finished PHY 2049 lecture without the lab does not meet the list's "w/ lab" wording for a Spring 2027 application, but the page does not rule on credit equivalency for any given course.
- The repo's earlier "uf-clas-economics" criteria are a different major's list and must not be reused for CS.

### Gaps
- Page publication or revision date; the Wayback archive was not attempted (no archive history available).
- UF catalog (catalog.ufl.edu) wording for limited-access/CS: not read.
- Engineering CISE comparison with CLAS is mine, not the sources'; neither page compares them.

## Scope separation (summary)
- (a) Statewide: s.1007.23(2)(a) guarantees A.A. holders upper-division admission to a state institution, excluding limited-access programs. It does not reach a chosen university.
- (b) Partner: DirectConnect adds a UCF institution-level guarantee, conditional on "university policy"; effective Fall 2025 per UCF news; A.S. unsupported currently per IRSC.
- (c) Program prerequisites: UF CLAS CS list, term clauses and GPA are program-level competitiveness criteria ("typically ... to be competitive"), and no source read guarantees admission.
- Not found: any source on whether a limited-access prerequisite check is overridden by (a) or (b); both (a) and (b) explicitly except limited-access programs.
