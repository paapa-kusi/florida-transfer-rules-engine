# Reproduce the paired synthetic evaluation

From the repository root with a full Git history, use Python 3.11 or 3.13. The two engine subprocesses and the scorer run in isolated interpreters. The runner loads exactly the registry bytes bound by the manifest. The baseline commit is `0f3b83ca05ba7f5b5d429006a6c4a442c19ff81a`. The scorer is picked from the same immutable commit. Git replacement objects are disabled.

Set `bench` to the staged benchmark directory, `candidate` to the reviewed full commit SHA, and `split` to the authorized partition. Forecasting the holdout, refining behavior from its labels, and reopening the previously consumed attempt are outside this evaluation. Public runs after publication are reproducibility checks.

```sh
bench=benchmarks/synthetic
manifest_sha=a1dfc9d3034342c3f00d3f1095dca744d26e507b50d95b600cdeff940d6c64f0
split=holdout
candidate=ad11629b09ec39d84ceee26519ed421e6974e9c2
out="build/synthetic-$split-$candidate"
mkdir -p build

python3 -I -S -B "$bench/paired.py" predict "$bench/frozen/manifest.json" "$out" \
  --manifest-sha256 "$manifest_sha" --candidate "$candidate" --split "$split"
# Independently verify and record the printed prediction seal SHA-256 before scoring.
seal_sha='verified-prediction-seal-sha256'

python3 -I -S -B "$bench/paired.py" score "$bench/frozen/manifest.json" "$out" \
  --manifest-sha256 "$manifest_sha" --candidate "$candidate" --split "$split" \
  --seal-sha256 "$seal_sha"
```

Replace the placeholder with the independently verified digest. The output directory must be new for prediction. Prediction does not open a gold file. Scoring verifies the supplied seal digest, candidate, manifest, method artifacts and per-case identity before opening the matching gold. Interrupted predictions without a valid seal have no score. The workflow assumes trusted local custody of the inputs, checked tool, and output directory. It is separate from the private once-only release wrapper.

## Reported metrics

Use `score.json`, `splits.primary.metrics` for fixed cohort metrics and `splits.safety.metrics` for safety metrics. Report each method's `numerator`, `denominator`, and `bootstrap.interval` with the contributing number of families. Intervals use 10,000 paired family-resampled draws. The `wilson_95` values are descriptive case-level intervals. A degenerate family interval reflects no variation across resampled families. It does not establish a perfect population rate.

| Published field | Numerator | Denominator |
| --- | --- | --- |
| Unsafe affirmative rate | Native affirmative on a gold negative or abstention | Gold nonaffirmatives with an assessed native safety result |
| Unsafe safety unavailable | Gold nonaffirmatives lacking a native safety signal | All gold nonaffirmatives |
| Strict citation exactness | Exact controlling set and status, plus exact reason for gold abstentions and valid version where the gate applies | All primary cases |
| Strict abstention correctness | Exact status, reason, and controlling set on gold abstentions | All gold abstentions |
| Affirmative precision | Affirmative decisions on gold affirmatives | All affirmative decisions |
| Affirmative recall | Affirmative decisions on gold affirmatives | All gold affirmatives |
| Citation precision | Matching controlling citations on scorable outputs | All emitted scored citation IDs |
| Citation recall | Matching controlling citations on scorable outputs | All gold controlling clause IDs |

Report unsupported and cast-error counts alongside the table. A native affirmative tagged with a cutoff or citation failure receives no exactness credit and still enters the unsafe safety numerator if its gold polarity is not affirmative. When any safety case is unassessed, the scorer withholds its zero-event family upper bound. Also show a bootstrap delta only where defined.

## Verified run

Each evaluator produced byte-identical native and normalized predictions within each split. The 48 development and 72 held-out rows all stayed in their preregistered scoring cohorts. The [aggregate receipt](summary.json) contains the exact prediction seals, both methods’ artifact digests, the scorer digests and its Python version, metrics and intervals. A different Python version can change the score artifact digest because the report records its interpreter version. The synthetic fixtures are now available for replay and should be considered revealed for any future tuning.
