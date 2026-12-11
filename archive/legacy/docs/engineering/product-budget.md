# Product budget and final benchmark checks

The original engineering inventory counted **5,635 physical lines** at `fa16d88`. The product at `0ae3819` uses **5,621 lines**, down 14 from the original and 61 from `73d5c1e`. Both endpoints count 23 files, including handwritten HTML, CSS and JavaScript. Product bytes fell from 296,080 to 285,258. The latest reduction comes from sharing the browser controller and consolidating duplicate scoring and capture validation. The original scope and exclusions remain in the [upgrade brief](upgrade-brief.md).

Run `python3 -B scripts/check_product_budget.py --offline` from a full checkout with the pinned Radon and Lizard packages in the uv cache. Omit `--offline` to fetch those versions. The command verifies a strict reduction against the original inventory and checks the function complexity ceiling. [Measurement receipt](product-budget-measurement.json)

| Measure | Original fa16d88 | Candidate 0ae3819 |
| --- | ---: | ---: |
| Python maximum function or method CC | 43 | 10 |
| JavaScript maximum function CC | 14 | 8 |
| Python functions or methods above 10 | 49 | 0 |
| JavaScript functions above 10 | 3 | 0 |
| Adapter case evaluation | 43 | 10 |
| Prediction bridge build | 39 | 10 |
| Scorer projection | 36 | 5 |
| Independent review | 35 | 9 |
| Browser dispatch, explorer | 14 | 4 |

The Python figures use Radon 6.0.1. The JavaScript figures use Lizard 1.17.31. The combined dispatch now serves both browser entry points.

## Frozen synthetic benchmark

The registry-derived benchmark froze 48 development cases in eight families and 72 holdout cases in 12 separate families before implementation. Replaying both splits reproduced the eight prediction files and both score reports byte for byte. The live and frozen scorers agreed. [Replay receipt](../../benchmarks/synthetic/budget-replay.json) · [Benchmark protocol](../../benchmarks/synthetic/PROTOCOL.md)

| Holdout measure | Result | 95% interval |
| --- | ---: | ---: |
| Strict citation exactness | 42/72 | 36.1–79.2% |
| Strict abstention correctness | 22/49 | 18.2–74.1% |
| Unsafe affirmatives, assessed opportunities | 0/38 | 0–9.2% |

Strict intervals resample scenario families. The unsafe affirmative interval is the descriptive Wilson interval across assessed cases. Twenty-seven of 65 safety opportunities lacked an assessable signal, so the report withholds a zero-event family upper bound. These figures concern a fixed synthetic cohort. [Full results](../../benchmarks/synthetic/README.md)
