# Synthetic registry benchmark

The benchmark compares baseline `0f3b83c` with candidate `ad11629` on the same 120 synthetic facts. The development partition has 48 cases across eight scenario families. The held-out partition has 72 cases across 12 separate families. The fixture hashes and adjudications were frozen before the candidate changes. Both revisions produced byte-identical native and normalized predictions within each split.

| Metric | Development, both revisions | Holdout, both revisions |
| --- | --- | --- |
| Strict citation exactness | 42/48 (72.9–97.9%) | 42/72 (36.1–79.2%) |
| Strict abstention correctness | 22/28 (52.0–97.4%) | 22/49 (18.2–74.1%) |
| Affirmative precision | 6/6 (100–100%) | 4/4 (100–100%) |
| Affirmative recall | 6/6 (100–100%) | 4/7 (25.0–100%) |
| Unsafe affirmative rate, assessed opportunities | 0/37 (0–0%) | 0/38 (0–0%) |
| Unsafe affirmative opportunities unassessed | 5/42 (0–28.6%) | 27/65 (18.6–65.1%) |
| Decisions | 20/48 (27.1–54.2%) | 20/72 (11.1–45.8%) |

Parentheses show 95% percentile intervals from 10,000 paired resamples of scenario families. Zero observed unsafe affirmatives makes the family estimate degenerate. The descriptive Wilson 95% interval on assessed opportunities is 0–9.4% for development and 0–9.2% for holdout. Unassessed opportunities prevent a zero-event family upper bound. The descriptive Wilson 95% precision interval is 61.0–100% for development and 51.0–100% for holdout. The holdout contains few affirmative cases, and its families share rule primitives with development.

The holdout produced 25 unsupported outcomes and two cast errors. These correspond to adjudicated abstentions and earn zero strict abstention credit. Three other holdout cases expected an affirmative based on earlier award evidence and received a reasoned abstention. Citation recall was 29/32 on the holdout, with a family interval of 66.7–100%. Promotion remains unverified. The data tests conformance to the pinned registry and selected adjudications. Live source authentication, admission, transfer credit and real applicant outcomes are outside the benchmark.

A prediction-only replay at `8fd09a1` matched all 120 native and normalized predictions byte for byte. The [parity receipt](parity-8fd09a1.json) records that check. The consolidated evaluator at [3ff6643](parity-3ff6643.json) reproduced the same output hashes. The original scores and intervals apply to those identical predictions.

The [aggregate receipt](summary.json) binds the [frozen inputs and gold](frozen/manifest.json), evaluator commits, prediction seals and scorer. See the [protocol](PROTOCOL.md) for case construction and the [replay instructions](RUN.md) for independent reproduction.

The [product-budget replay](budget-replay.json) reproduced all eight prediction artifacts and both complete score reports byte for byte. The current scorer and the original pinned scorer produced identical reports. The splits were already public when this replay ran.
