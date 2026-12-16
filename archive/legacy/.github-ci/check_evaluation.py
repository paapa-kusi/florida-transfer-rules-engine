"""Gate the public evaluation report on fixed synthetic fixture results."""

import json
import sys
from pathlib import Path


def main():
    report = json.loads(Path(sys.argv[1]).read_text())
    frozen = report["independent_review"]
    decision = report["decision_comparison"]["qualified"]["metrics"]
    retrieval = report["retrieval_comparison"]["qualified"]["metrics"]
    checks = (
        ("frozen fixtures", frozen["proposed"], 30),
        (
            "qualified fixtures evaluated",
            frozen["metrics"]["qualified"]["evaluated"],
            25,
        ),
        (
            "qualified wrong-version affirmatives",
            frozen["metrics"]["qualified"]["wrong_version_affirmatives"],
            0,
        ),
        (
            "latest-only wrong-version affirmatives",
            frozen["metrics"]["latest_only"]["wrong_version_affirmatives"],
            6,
        ),
        ("curated decision matches", decision["exact"], 13),
        ("curated decision false approvals", decision["dangerous_false_approvals"], 0),
        ("retrieval matches", retrieval["exact_status_and_citations"], 6),
        ("retrieval authority promotions", retrieval["nonauthoritative_promotions"], 0),
    )
    failures = [
        f"{label}: expected {expected}, observed {actual}"
        for label, actual, expected in checks
        if actual != expected
    ]
    if failures:
        sys.exit("\n".join(failures))
    print("Verified fixed synthetic evaluation results.")


if __name__ == "__main__":
    main()
