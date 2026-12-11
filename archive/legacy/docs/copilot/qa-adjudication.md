# Transfer Copilot QA adjudication

An independent adjudication froze a scorable reference for all 66 pilot questions. The original primary assignment remains 29 development and 37 holdout questions. All 13 explicit-year questions retained their existing placement in both split definitions. The reference contains 58 answers, five clarifications, and three abstentions. No rows were excluded.

| Measured comparison across the two original passes | Pilot rows |
| --- | ---: |
| Matching response disposition | 66/66 |
| Different indispensable claim requirements | 18/66 |
| Different concrete prohibited-claim coverage | 43/66 |
| Different publisher source-page sets | 4/66 |
| At least one of the three differences above | 49/66 |
| Scorable after review | 66/66 |

The counts are per question and can overlap. The review treated a difference as material when one pass required an additional fact, omitted a scope qualifier that changed the expected response, or explicitly prohibited a distinct overclaim. Paraphrases and different grouping of the same facts counted as agreement. The source-page comparison uses registered source IDs. Evidence adjudication also specifies the supporting clause or clause combination a citation must cover.

The reviewer checked the sealed bytes and row order against the corpus, mapped the labels to registered publisher sources, and used the official policy or FAQ text to resolve contested scope. A clarification identifies the missing information needed to select a published rule. An abstention applies where public evidence cannot establish a personal status or decision. For explicit years, the reviewer checked the edition or entry term separately from any deadline's calendar year. Both FSU guide editions were checked against indexed text from the publisher URLs after direct rendering failed in the review tool. Historical availability before observation remains unverified. [2024–25 FSU guide, p. 4](https://visit.fsu.edu/sites/g/files/upcbnu3881/files/PDF/2025/First-Year%20-%20How%20to%20Apply.pdf#page=4) · [2025–26 FSU guide, p. 4](https://admissions.fsu.edu/sites/default/files/PDF/2026/2026AdmissionsGuide.pdf#page=4)

| Frozen bytes | SHA-256 |
| --- | --- |
| Original pilot pass A | `655f2975ac152fa096191b14588641d8f9a8a4717556d3520ea7a74f365c1bbf` |
| Original pilot pass B | `f5de299662ee36a5a90c52fe20f64c11658f87c8367fc42d3ce14233d2dd8fb9` |
| Pilot split manifest | `c198775184e506c11d371db92ec2652d4d8bf03bada64262767841cdf116b7d5` |
| Ordered adjudicated pilot JSON Lines | `17ab357a7b6eb0fc6fa375f07f894a1f2710ff54557d4e0e7d38211084158c08` |

The [corpus validator](../../benchmarks/copilot/qa/validate_corpus.py) verified 66 questions, 16 sources and 68 clauses. The private reference records the claim sets, accepted evidence combinations, and review rationale. Original labels and the adjudicated reference remain in ignored local build files. The reviewer did not inspect predictions or scores. This receipt measures label agreement and adjudication coverage. Human advisor review and held-out QA answer quality remain unmeasured. The separate [retrieval report](qa-retrieval-holdout.md) measures source-page hits.

Use the frozen primary holdout and seal candidate outputs before comparing them against the reference. Keep secondary year-slice results separate when reporting.

## Expansion and supplemental reviews

| Measured comparison across the two original passes | Expansion | Supplement |
| --- | ---: | ---: |
| Matching response disposition | 159/159 | 34/35 |
| Different indispensable claim requirements | 48/159 | 9/35 |
| Different concrete prohibited-claim coverage | 116/159 | 21/35 |
| Different registered publisher source IDs | 0/159 | 0/35 |
| Different raw citation URLs | 2/159 | 11/35 |
| Scorable after review | 159/159 | 34/35 |
| Unresolved and excluded from strict scoring | 0/159 | 1/35 |

The expansion URL differences were PDF page fragments. The review selected the pages containing the corresponding clauses. The supplement URL differences were repeated CDN and publisher-host addresses for the same dated Florida Department of Education FAQ. The reviewer used the readable publisher copy. The supplemental exclusion reflects incompatible statements from two offices about the order of onboarding and registration. The row stays in the private reference with a null disposition and a reason. [UCF Nursing information session, pp. 28–29](https://nursing.ucf.edu/wp-content/uploads/2026/05/RN-BSN-Information-2026.pdf#page=28) · [Florida Department of Education FAQ, August 2021](https://www.fldoe.org/core/fileparse.php/5421/urlt/RevTransferGuidaFAQ.pdf)

| Frozen bytes | SHA-256 |
| --- | --- |
| Expansion pass A | `e4040b8048b54e924799c8aec7ea5bce789ced941ecf46d588d21f4708183f29` |
| Expansion pass B | `53a9c423d18126feddee6fba4aaeab388334393a44111f8a69d42f821afc19d8` |
| Expansion split proposal | `187a67e1602a1d632004cd76b138beff2b6405c6ff734be3cba0ca5034195dbf` |
| Ordered expansion adjudication JSON Lines | `26d9dbc3c42af0fe734547cf60e72bb370974b0140d8424d2487fe59f2bb30a1` |
| Supplement pass A | `ec7d2585f6f66a5a34d47071240462a78dc225aadf571d8225aa65dcc665dec2` |
| Supplement pass B | `f9f40b01c8c04351b45d823258243363d59207403780cdaab8935b98b99974fb` |
| Ordered supplement adjudication JSON Lines | `cf1e6aa8fb2e0c8c2dc9abdbbe7a5123ec8c53d762134226aa0c089214f91f03` |

The source and question bytes match their intake manifests, and the 75/84 expansion proposal is unchanged. The supplement has no adjudicated partition assignment. Check overlap and source links across cohorts before assigning the supplement or reporting a combined benchmark size. The full Python suite passed 362 tests.

## Combined FAQ freeze

The combined inventory contains 216 source-linked public FAQ paraphrases, all distinct after Unicode, case, punctuation and whitespace normalization. Of these, 211 are eligible for the combined benchmark. The inventory reuses 23 pilot FAQ rows, and their existing assignments remain in effect. The number of semantically distinct answers remains unmeasured.

| Origin | Source-linked | Development | Holdout | Embargoed |
| --- | ---: | ---: | ---: | ---: |
| Pilot FAQ subset | 23 | 17 | 6 | 0 |
| Expansion | 159 | 75 | 79 | 5 |
| Supplement | 34 | 17 | 17 | 0 |
| Total | 216 | 109 | 102 | 5 |

The 35th supplemental intake row was excluded at claim adjudication and is outside the 216. Five expansion rows share a content family that links their proposed holdout assignment with an existing pilot development assignment. They retain their proposed assignment in provenance and are embargoed from the combined cohort. The underlying pilot and expansion manifests retain their original bytes.

The freeze connects rows through shared content families, canonical publisher sources, and reviewed relationships among source groups. Supplemental rows inherit a role from any existing connected group. New, unlinked supplemental groups go to holdout. The eligible cohort has five development and 12 holdout connected components. Because the combined holdout reuses six pilot holdout rows, results involving both cohorts would share those observations.

| Frozen bytes | SHA-256 |
| --- | --- |
| Combined manifest with exact roles and embargoes | `1276df914d707fb1268bb5d34fb06e8381b0cc88e551eea84bdccbe1254c5991` |
| Ordered 216-row combined question inventory | `312b77ad79f389308a8f25473c25b486c851c38d15de2b30465ccaad0e7840c6` |
| Ordered 211-row combined reference | `c4aa474ad2ce1173abb47410442b1db3a2c0fc24169e691e53b8f912dcadf027` |

The local freeze check verified exact IDs, normalized text uniqueness, reference alignment, inherited assignments, and one role per eligible connected component. Combined holdout performance remains unmeasured.
