"use strict";

// Keep native options short. The selected case's full exported wording is shown below it.
const shortLabels = {
  "fall-complete": "Fall 2026 · Physics II lab done",
  "spring-complete": "Spring 2027 · Physics II lab done",
  "irsc-limited": "IRSC → UCF · limited access",
  "valencia-limited": "Valencia → UCF · limited access",
  "rollout-unknown": "IRSC Fall 2025 · start unknown",
  "engineering-mismatch": "Engineering CS · Physics II",
  "clas-fall": "CLAS Fall · missing Physics II",
  "clas-fall-incomplete": "CLAS Fall · other courses missing",
  "clas-fall-unknown": "CLAS Fall · other courses unknown",
  "clas-spring": "CLAS Spring · missing Physics II",
  "clas-spring-ok": "CLAS Spring · Physics II present",
  "clas-term-unknown": "CLAS · term unknown",
  "irsc-before": "IRSC · Spring 2025 A.A.",
  "irsc-current-aa": "IRSC · Dec 2026 A.A.",
  "irsc-current-as": "IRSC · Dec 2026 A.S.",
  "irsc-rollout": "IRSC · Fall 2025 rollout",
  "valencia-current-aa": "Valencia · A.A.",
  "valencia-current-as": "Valencia · articulated A.S.",
  "valencia-unknown": "Valencia · credential unknown",
  "cps-aa-not-awarded": "Engineering CS · no A.A. yet",
  "cps-check-met": "Engineering CS · check met",
  "cps-lab-failed": "Engineering CS · lab below C",
  "cps-lab-unknown": "Engineering CS · lab unknown",
  "cps-too-few": "Engineering CS · tracking gap",
  "econ-calculus-alternate": "Economics · alternate calculus",
  "econ-stats-missing": "Economics · statistics missing",
  "econ-stats-unknown": "Economics · statistics unknown",
};

startShowcase({explorer: true, labels: shortLabels});
