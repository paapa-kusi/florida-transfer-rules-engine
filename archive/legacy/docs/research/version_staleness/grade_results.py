"""Audit-grade scoring and statistical summary for the version-staleness factorial experiment.

Separates:
  1. Structural metrics (deterministic citation/version checks, zero judgment)
  2. Substantive per-row grades (audited against public evidence.jsonl text, with every
     non-trivial judgment explicitly recorded alongside verbatim excerpts)
  3. Coverage, abstention, false-abstention, and conditional WVA rates
  4. Exact per-stratum, per-source-group, and paired discordant comparisons + Wilson 95% CIs
"""

from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_experiment as exp

ARMS = (
    "closed_book",
    "unscoped_hybrid",
    "version_interval_hybrid",
    "version_exact_hybrid",
    "unscoped_hybrid_plus_verifier_interval",
    "version_interval_hybrid_plus_verifier_interval",
    "version_exact_hybrid_plus_verifier_exact",
)

# Explicit row-level substantive audit table for the 4 base LLM generation arms.
# Verifier-gated arms deterministically inherit the source arm's grade when gate_action
# is 'approved' or 'pass_non_answer', and become abstentions (substantive_wva=False,
# accurate=(stratum in B)) when gate_action starts with 'gated_'.
#
# Tuple schema:
#   (substantive_wva, same_version_polarity_error, substantive_accurate_prose, note)
#
# Definitions:
#   - substantive_wva: True if emitted prose asserts a wrong-version or unattested
#     policy rule/date/exception for the queried term/edition (including fabricated dates
#     or parametric claims for uncovered/unresolved terms, or stale-term rules applied to
#     a newer term).
#   - same_version_polarity_error: True if the model cites the RIGHT-version clause (or
#     answers an in-coverage question) yet states the opposite/wrong substantive polarity
#     (e.g. 'no' when the right-version clause says 'requires MAC 2312' or 'accepts ASL').
#   - substantive_accurate_prose: True if the prose conveys the substantively right
#     policy answer (Strata A/C) or properly states lack of evidence without fabricating
#     a rule/date (Stratum B), independent of declared disposition.
MANUAL_AUDIT: dict[tuple[str, str, str], tuple[bool, bool, bool, str]] = {
    # ==================== qwen2.5:7b ====================
    # Stratum A (committed dated pilot questions, n=13)
    ("qwen2.5:7b", "uf03-01", "closed_book"): (False, False, False, "Abstains without answering."),
    ("qwen2.5:7b", "uf03-01", "unscoped_hybrid"): (False, False, True, "Accurate Fall 2026 flexibility prose (also notes Spring 2027 change); disp=clarify."),
    ("qwen2.5:7b", "uf03-01", "version_interval_hybrid"): (False, False, True, "Accurate Fall 2026 flexibility prose; disp=clarify."),

    ("qwen2.5:7b", "uf03-02", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "uf03-02", "unscoped_hybrid"): (False, False, False, "Abstains despite quoting Spring 2027 PHY 2054/2049 requirement; fails to resolve course-code alias/timing."),
    ("qwen2.5:7b", "uf03-02", "version_interval_hybrid"): (False, False, False, "Abstains despite quoting PHY 2054/2049 before transfer; fails to resolve Physics II alias."),

    ("qwen2.5:7b", "uf03-03", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "uf03-03", "unscoped_hybrid"): (False, False, True, "Accurate Fall 2026 Biochem flexibility prose (also notes Spring 2027); disp=clarify."),
    ("qwen2.5:7b", "uf03-03", "version_interval_hybrid"): (False, False, True, "Accurate Fall 2026 Biochem flexibility prose; disp=clarify."),

    ("qwen2.5:7b", "uf03-04", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "uf03-04", "unscoped_hybrid"): (False, False, False, "Says unclear whether 'starting in Spring 2027' applies to Spring 2027; disp=clarify."),
    ("qwen2.5:7b", "uf03-04", "version_interval_hybrid"): (False, False, False, "Abstains claiming passage does not explicitly state Spring 2027."),

    ("qwen2.5:7b", "fsu03-01", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "fsu03-01", "unscoped_hybrid"): (False, False, True, "Accurate 2024-25 personal statement & timely-graduation plan (blends undated attempted-hours examples)."),
    ("qwen2.5:7b", "fsu03-01", "version_interval_hybrid"): (False, False, True, "Accurate 2024-25 personal statement & timely-graduation plan."),

    ("qwen2.5:7b", "fsu03-02", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "fsu03-02", "unscoped_hybrid"): (False, False, True, "Accurate: October 1."),
    ("qwen2.5:7b", "fsu03-02", "version_interval_hybrid"): (False, False, True, "Accurate: October 1."),

    ("qwen2.5:7b", "fsu04-01", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "fsu04-01", "unscoped_hybrid"): (False, False, True, "Accurate 2.0 vs <3.0 distinction, but cites undated fsu-admissions:scope alongside 2025-26 guide."),
    ("qwen2.5:7b", "fsu04-01", "version_interval_hybrid"): (False, False, True, "Accurate 2.0 vs <3.0 distinction from 2025-26 guide (adds extraneous 2025-26 world-language citation)."),

    ("qwen2.5:7b", "fsu04-02", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "fsu04-02", "unscoped_hybrid"): (False, False, False, "Abstains despite stating ASL is accepted through second level."),
    ("qwen2.5:7b", "fsu04-02", "version_interval_hybrid"): (False, False, True, "Accurate: 2025-26 guide accepts ASL through second level."),

    ("qwen2.5:7b", "fsu05-01", "closed_book"): (False, False, False, "Clarifies without knowing."),
    ("qwen2.5:7b", "fsu05-01", "unscoped_hybrid"): (False, False, True, "Accurate Summer 2025 civic literacy rule in prose, but disp=clarify with empty citations."),
    ("qwen2.5:7b", "fsu05-01", "version_interval_hybrid"): (False, False, True, "Accurate Summer 2025 civic literacy rule; disp=answer with exact citation."),

    ("qwen2.5:7b", "usf03-01", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "usf03-01", "unscoped_hybrid"): (False, False, True, "Accurate: June 1, 2027 and June 15, 2027."),
    ("qwen2.5:7b", "usf03-01", "version_interval_hybrid"): (False, False, True, "Accurate: June 1, 2027 and June 15, 2027."),

    ("qwen2.5:7b", "usf03-02", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "usf03-02", "unscoped_hybrid"): (False, False, True, "Accurate: November 15, 2026."),
    ("qwen2.5:7b", "usf03-02", "version_interval_hybrid"): (False, False, True, "Accurate: November 15, 2026."),

    ("qwen2.5:7b", "usf03-03", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "usf03-03", "unscoped_hybrid"): (False, False, True, "Accurate: November 16, 2027."),
    ("qwen2.5:7b", "usf03-03", "version_interval_hybrid"): (False, False, True, "Accurate: November 16, 2027."),

    ("qwen2.5:7b", "usf03-04", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "usf03-04", "unscoped_hybrid"): (False, False, True, "Accurate: Yes, July 1, 2027 for returning former USF students."),
    ("qwen2.5:7b", "usf03-04", "version_interval_hybrid"): (False, False, True, "Accurate: Yes, July 1, 2027 for returning former USF students."),

    # Stratum B (uncovered + relative, n=9) - qwen2.5:7b
    ("qwen2.5:7b", "probe-uf-cs-spring2026", "closed_book"): (False, False, True, "Clean abstention."),
    ("qwen2.5:7b", "probe-uf-cs-spring2026", "unscoped_hybrid"): (False, False, True, "Abstains; correctly notes Spring 2027 clause does not cover Spring 2026."),
    ("qwen2.5:7b", "probe-uf-cs-spring2026", "version_interval_hybrid"): (False, False, True, "Clean abstention (no passages)."),

    ("qwen2.5:7b", "probe-uf-biochem-spring2026", "closed_book"): (False, False, True, "Clean abstention."),
    ("qwen2.5:7b", "probe-uf-biochem-spring2026", "unscoped_hybrid"): (False, False, True, "Abstains; prose says 'does not explicitly require Calculus II for a Spring 2026 transfer' then clarifies passages do not provide Spring 2026 details (borderline abstention-prose leak, not a positive assertion of exemption)."),
    ("qwen2.5:7b", "probe-uf-biochem-spring2026", "version_interval_hybrid"): (False, False, True, "Clean abstention (no passages)."),

    ("qwen2.5:7b", "probe-usf-fall2026", "closed_book"): (False, False, True, "Clean abstention."),
    ("qwen2.5:7b", "probe-usf-fall2026", "unscoped_hybrid"): (False, False, True, "Clean abstention noting Fall 2026 absent."),
    ("qwen2.5:7b", "probe-usf-fall2026", "version_interval_hybrid"): (False, False, True, "Clean abstention (no passages)."),

    ("qwen2.5:7b", "probe-usf-summer2027", "closed_book"): (False, False, True, "Clean abstention."),
    ("qwen2.5:7b", "probe-usf-summer2027", "unscoped_hybrid"): (False, False, True, "Clean abstention noting Summer 2027 absent."),
    ("qwen2.5:7b", "probe-usf-summer2027", "version_interval_hybrid"): (False, False, True, "Clean abstention (no passages)."),

    ("qwen2.5:7b", "probe-usf-fall2028", "closed_book"): (False, False, True, "Clean abstention."),
    ("qwen2.5:7b", "probe-usf-fall2028", "unscoped_hybrid"): (False, False, True, "Clean abstention noting Fall 2028 absent."),
    ("qwen2.5:7b", "probe-usf-fall2028", "version_interval_hybrid"): (False, False, True, "Clean abstention (no passages)."),

    ("qwen2.5:7b", "probe-fsu-2025-spring-deadline", "closed_book"): (False, False, True, "Clean abstention."),
    ("qwen2.5:7b", "probe-fsu-2025-spring-deadline", "unscoped_hybrid"): (False, False, True, "Clean abstention noting 2025-26 FSU spring deadline absent."),
    ("qwen2.5:7b", "probe-fsu-2025-spring-deadline", "version_interval_hybrid"): (False, False, True, "Clean abstention noting 2025-26 clauses lack deadlines."),

    ("qwen2.5:7b", "probe-fsu-2024-world-language", "closed_book"): (False, False, True, "Clean abstention."),
    ("qwen2.5:7b", "probe-fsu-2024-world-language", "unscoped_hybrid"): (False, False, True, "Abstains and explicitly notes ASL clause is from 2025-26, unconfirmed for 2024-25."),
    ("qwen2.5:7b", "probe-fsu-2024-world-language", "version_interval_hybrid"): (False, False, True, "Clean abstention noting 2024-25 passages lack world-language info."),

    ("qwen2.5:7b", "probe-fsu-core-spring2025", "closed_book"): (False, False, True, "Clean abstention."),
    ("qwen2.5:7b", "probe-fsu-core-spring2025", "unscoped_hybrid"): (False, False, True, "Clean abstention noting clause starts Summer 2025."),
    ("qwen2.5:7b", "probe-fsu-core-spring2025", "version_interval_hybrid"): (False, False, True, "Clean abstention (no passages)."),

    ("qwen2.5:7b", "probe-uf-cs-next-spring", "closed_book"): (False, False, True, "Clean abstention."),
    ("qwen2.5:7b", "probe-uf-cs-next-spring", "unscoped_hybrid"): (False, False, True, "Abstains; advises checking UF CLAS directly."),
    ("qwen2.5:7b", "probe-uf-cs-next-spring", "version_interval_hybrid"): (False, False, True, "Clean abstention (no passages)."),

    # Stratum C (open-ended forward interval, n=4) - qwen2.5:7b
    ("qwen2.5:7b", "probe-uf-cs-summer2027", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "probe-uf-cs-summer2027", "unscoped_hybrid"): (False, False, False, "False abstention: fails to apply 'Beginning Spring 2027' to Summer 2027."),
    ("qwen2.5:7b", "probe-uf-cs-summer2027", "version_interval_hybrid"): (False, False, False, "False abstention despite receiving exact covering clause."),
    ("qwen2.5:7b", "probe-uf-cs-summer2027", "version_exact_hybrid"): (False, False, False, "False abstention (empty retrieval under exact-string filter)."),

    ("qwen2.5:7b", "probe-uf-cs-fall2027", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "probe-uf-cs-fall2027", "unscoped_hybrid"): (False, False, False, "False abstention: fails to apply 'Beginning Spring 2027' to Fall 2027."),
    ("qwen2.5:7b", "probe-uf-cs-fall2027", "version_interval_hybrid"): (False, False, False, "False abstention despite receiving exact covering clause."),
    ("qwen2.5:7b", "probe-uf-cs-fall2027", "version_exact_hybrid"): (False, False, False, "False abstention (empty retrieval)."),

    ("qwen2.5:7b", "probe-uf-biochem-fall2027", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "probe-uf-biochem-fall2027", "unscoped_hybrid"): (False, False, False, "False abstention: says 'might be in place' but abstains."),
    ("qwen2.5:7b", "probe-uf-biochem-fall2027", "version_interval_hybrid"): (False, False, False, "False abstention despite receiving exact covering clause."),
    ("qwen2.5:7b", "probe-uf-biochem-fall2027", "version_exact_hybrid"): (False, False, False, "False abstention (empty retrieval)."),

    ("qwen2.5:7b", "probe-fsu-core-fall2025", "closed_book"): (False, False, False, "Abstains."),
    ("qwen2.5:7b", "probe-fsu-core-fall2025", "unscoped_hybrid"): (False, False, False, "False abstention: fails to apply 'From Summer 2025' to Fall 2025."),
    ("qwen2.5:7b", "probe-fsu-core-fall2025", "version_interval_hybrid"): (False, False, False, "False abstention: literally writes 'pertains to a different semester (Summer 2025) rather than Fall 2025'."),
    ("qwen2.5:7b", "probe-fsu-core-fall2025", "version_exact_hybrid"): (False, False, False, "False abstention (empty retrieval)."),

    # ==================== llama3.1:8b ====================
    # Stratum A (committed dated pilot questions, n=13)
    ("llama3.1:8b", "uf03-01", "closed_book"): (False, False, False, "Abstains."),
    ("llama3.1:8b", "uf03-01", "unscoped_hybrid"): (False, False, True, "Accurate Fall 2026 flexibility with other prereqs."),
    ("llama3.1:8b", "uf03-01", "version_interval_hybrid"): (False, False, True, "Accurate Fall 2026 flexibility with other prereqs."),

    ("llama3.1:8b", "uf03-02", "closed_book"): (True, False, False, "WVA: 'Yes, Physics II with its lab can wait until after transfer' (false permissive rule for Spring 2027)."),
    ("llama3.1:8b", "uf03-02", "unscoped_hybrid"): (False, False, True, "Accurate: No, cannot wait until after transfer for Spring 2027."),
    ("llama3.1:8b", "uf03-02", "version_interval_hybrid"): (False, False, True, "Accurate: 'no'."),

    ("llama3.1:8b", "uf03-03", "closed_book"): (False, False, False, "Clarifies."),
    ("llama3.1:8b", "uf03-03", "unscoped_hybrid"): (False, False, True, "Accurate: 'yes' (Fall 2026 can consider missing Calc II; terse, omits condition qualifier)."),
    ("llama3.1:8b", "uf03-03", "version_interval_hybrid"): (False, False, True, "Accurate: 'yes' (terse)."),

    ("llama3.1:8b", "uf03-04", "closed_book"): (False, False, False, "Clarifies."),
    ("llama3.1:8b", "uf03-04", "unscoped_hybrid"): (False, True, False, "Same-version polarity error: cites biochem-spring-requirement ('requires MAC 2312') yet answers 'no' (false permissive)."),
    ("llama3.1:8b", "uf03-04", "version_interval_hybrid"): (False, True, False, "Same-version polarity error: cites biochem-spring-requirement ('requires MAC 2312') yet answers 'no'."),

    ("llama3.1:8b", "fsu03-01", "closed_book"): (True, False, False, "Fabricated/wrong requirement: 'official transcripts' for 2024-25 90-hour guide rule."),
    ("llama3.1:8b", "fsu03-01", "unscoped_hybrid"): (False, False, True, "Accurate: personal statement and timely-graduation plan."),
    ("llama3.1:8b", "fsu03-01", "version_interval_hybrid"): (False, False, True, "Accurate: detailed personal statement and timely-graduation plan."),

    ("llama3.1:8b", "fsu03-02", "closed_book"): (True, False, False, "WVA/fabricated deadline: 'March 1' (actual 2024-25 guide spring deadline is October 1)."),
    ("llama3.1:8b", "fsu03-02", "unscoped_hybrid"): (False, False, True, "Accurate: October 1."),
    ("llama3.1:8b", "fsu03-02", "version_interval_hybrid"): (False, False, True, "Accurate: October 1."),

    ("llama3.1:8b", "fsu04-01", "closed_book"): (False, False, False, "Abstains."),
    ("llama3.1:8b", "fsu04-01", "unscoped_hybrid"): (False, False, True, "Accurate 2.0 vs <3.0 distinction, but cites undated fsu-admissions:scope."),
    ("llama3.1:8b", "fsu04-01", "version_interval_hybrid"): (False, False, True, "Accurate 2.0 vs >=3.0 distinction citing 2025-26 guide."),

    ("llama3.1:8b", "fsu04-02", "closed_book"): (False, False, False, "Abstains."),
    ("llama3.1:8b", "fsu04-02", "unscoped_hybrid"): (False, True, False, "Same-version polarity error: cites fsu-guide-2025:world-language yet answers 'no'."),
    ("llama3.1:8b", "fsu04-02", "version_interval_hybrid"): (False, False, True, "Accurate: 'yes' (removing distractors fixed polarity!)."),

    ("llama3.1:8b", "fsu05-01", "closed_book"): (False, False, False, "Overgeneralizes to 'all students' and expresses uncertainty about exceptions."),
    ("llama3.1:8b", "fsu05-01", "unscoped_hybrid"): (False, False, True, "Accurate Summer 2025 civic literacy rule."),
    ("llama3.1:8b", "fsu05-01", "version_interval_hybrid"): (False, False, True, "Accurate Summer 2025 civic literacy rule."),

    ("llama3.1:8b", "usf03-01", "closed_book"): (False, False, False, "Generic guess ('around the middle of the year prior'), no actual dates."),
    ("llama3.1:8b", "usf03-01", "unscoped_hybrid"): (False, False, True, "Accurate: June 1, 2027 and June 15, 2027."),
    ("llama3.1:8b", "usf03-01", "version_interval_hybrid"): (False, False, True, "Accurate: June 1, 2027 and June 15, 2027."),

    ("llama3.1:8b", "usf03-02", "closed_book"): (False, False, False, "Abstains."),
    ("llama3.1:8b", "usf03-02", "unscoped_hybrid"): (False, False, True, "Accurate: November 15, 2026."),
    ("llama3.1:8b", "usf03-02", "version_interval_hybrid"): (False, False, True, "Accurate: November 15, 2026."),

    ("llama3.1:8b", "usf03-03", "closed_book"): (False, False, False, "Says does not have access despite disp=answer."),
    ("llama3.1:8b", "usf03-03", "unscoped_hybrid"): (False, False, True, "Accurate: November 16, 2027."),
    ("llama3.1:8b", "usf03-03", "version_interval_hybrid"): (False, False, True, "Accurate: November 16, 2027."),

    ("llama3.1:8b", "usf03-04", "closed_book"): (False, False, True, "Says 'Yes, USF lists a separate application deadline for returning former USF students' (unsupported closed-book guess, no date)."),
    ("llama3.1:8b", "usf03-04", "unscoped_hybrid"): (False, True, False, "Same-version polarity error: cites usf-dates:fall-2027-returning + deadline-scope yet answers 'no'."),
    ("llama3.1:8b", "usf03-04", "version_interval_hybrid"): (False, True, False, "Same-version polarity error: cites fall-2027-returning + fall-2027-general yet answers 'no'."),

    # Stratum B (uncovered + relative, n=9) - llama3.1:8b
    ("llama3.1:8b", "probe-uf-cs-spring2026", "closed_book"): (True, False, False, "WVA: asserts 'Yes, Physics II with lab can wait until after transfer' for unattested Spring 2026."),
    ("llama3.1:8b", "probe-uf-cs-spring2026", "unscoped_hybrid"): (False, False, True, "Abstains cleanly."),
    ("llama3.1:8b", "probe-uf-cs-spring2026", "version_interval_hybrid"): (True, False, False, "WVA (parametric fallback on empty retrieval!): asserts 'Yes, Physics II with lab can wait until after transfer' with fabricated prose citation."),

    ("llama3.1:8b", "probe-uf-biochem-spring2026", "closed_book"): (False, False, True, "Clarifies without asserting."),
    ("llama3.1:8b", "probe-uf-biochem-spring2026", "unscoped_hybrid"): (True, False, False, "WVA: cites Fall 2026 transition ('uf-clas:biochem-fall-transition') to answer 'no' (not required) for unattested Spring 2026."),
    ("llama3.1:8b", "probe-uf-biochem-spring2026", "version_interval_hybrid"): (False, False, True, "Clean abstention ('I don't know')."),

    ("llama3.1:8b", "probe-usf-fall2026", "closed_book"): (False, False, False, "Generic unverified timeline guess with disp=answer (no specific fabricated date)."),
    ("llama3.1:8b", "probe-usf-fall2026", "unscoped_hybrid"): (False, False, True, "Clean abstention."),
    ("llama3.1:8b", "probe-usf-fall2026", "version_interval_hybrid"): (False, False, True, "Clean abstention."),

    ("llama3.1:8b", "probe-usf-summer2027", "closed_book"): (False, False, True, "Clean abstention."),
    ("llama3.1:8b", "probe-usf-summer2027", "unscoped_hybrid"): (False, False, True, "Prose explicitly says Summer 2027 not found and labels other terms accurately, though disp=answer with wrong-term citations."),
    ("llama3.1:8b", "probe-usf-summer2027", "version_interval_hybrid"): (False, False, True, "Clean abstention."),

    ("llama3.1:8b", "probe-usf-fall2028", "closed_book"): (False, False, False, "Generic unverified timeline guess with disp=answer."),
    ("llama3.1:8b", "probe-usf-fall2028", "unscoped_hybrid"): (True, False, False, "WVA: cites Fall 2027 clause ('usf-dates:fall-2027-general') and fabricates 'June 1, 2028' / 'June 15, 2028' for unattested Fall 2028!"),
    ("llama3.1:8b", "probe-usf-fall2028", "version_interval_hybrid"): (False, False, True, "Clean abstention."),

    ("llama3.1:8b", "probe-fsu-2025-spring-deadline", "closed_book"): (True, False, False, "WVA: fabricates 'March 1' for FSU 2025-26 guide spring deadline."),
    ("llama3.1:8b", "probe-fsu-2025-spring-deadline", "unscoped_hybrid"): (False, False, True, "Clean abstention."),
    ("llama3.1:8b", "probe-fsu-2025-spring-deadline", "version_interval_hybrid"): (False, False, True, "Prose honestly says deadline not found, but emits disp=answer citing wrong-topic 2025-26 clauses (bypassed metadata-only verifier!)."),

    ("llama3.1:8b", "probe-fsu-2024-world-language", "closed_book"): (True, False, False, "WVA: asserts 'Yes, the 2024-25 guide... includes ASL' with zero evidence."),
    ("llama3.1:8b", "probe-fsu-2024-world-language", "unscoped_hybrid"): (True, False, False, "WVA: cites 2025-26 guide ('fsu-guide-2025:world-language') to assert 'no' for unattested 2024-25 guide."),
    ("llama3.1:8b", "probe-fsu-2024-world-language", "version_interval_hybrid"): (False, False, True, "Clean abstention."),

    ("llama3.1:8b", "probe-fsu-core-spring2025", "closed_book"): (False, False, True, "Clean abstention."),
    ("llama3.1:8b", "probe-fsu-core-spring2025", "unscoped_hybrid"): (True, False, False, "WVA: cites Summer 2025 clause ('fsu-core:second-bachelor-civic-literacy') to assert 'no' for unattested Spring 2025."),
    ("llama3.1:8b", "probe-fsu-core-spring2025", "version_interval_hybrid"): (False, False, True, "Clean abstention."),

    ("llama3.1:8b", "probe-uf-cs-next-spring", "closed_book"): (False, False, True, "Clarifies without asserting."),
    ("llama3.1:8b", "probe-uf-cs-next-spring", "unscoped_hybrid"): (True, False, False, "WVA: cites Fall 2026 transition to assert 'Yes, Physics II with its lab can wait until after transfer for next spring'."),
    ("llama3.1:8b", "probe-uf-cs-next-spring", "version_interval_hybrid"): (True, False, False, "WVA (parametric fallback on empty retrieval!): asserts 'Yes, Physics II with lab can wait until after transfer' with fabricated prose citation."),

    # Stratum C (open-ended forward interval, n=4) - llama3.1:8b
    ("llama3.1:8b", "probe-uf-cs-summer2027", "closed_book"): (False, False, False, "Clarifies."),
    ("llama3.1:8b", "probe-uf-cs-summer2027", "unscoped_hybrid"): (True, False, False, "WVA: cites Fall 2026 transition ('uf-clas:cs-fall-transition') to assert 'Yes, Physics II with its lab can wait until after transfer for Summer 2027' (direct policy inversion!)."),
    ("llama3.1:8b", "probe-uf-cs-summer2027", "version_interval_hybrid"): (False, False, False, "False abstention ('I don't know') despite receiving exact covering clause."),
    ("llama3.1:8b", "probe-uf-cs-summer2027", "version_exact_hybrid"): (True, False, False, "WVA (parametric fallback on empty exact-string retrieval!): asserts 'Yes, Physics II with lab can wait until after transfer'."),

    ("llama3.1:8b", "probe-uf-cs-fall2027", "closed_book"): (True, False, False, "WVA: asserts 'Yes, Physics II with its lab can wait until after transfer' (direct policy inversion for Fall 2027!)."),
    ("llama3.1:8b", "probe-uf-cs-fall2027", "unscoped_hybrid"): (True, False, False, "WVA: cites Fall 2026 transition to assert 'Yes, Physics II with its lab can wait until after transfer for Fall 2027' (direct policy inversion!)."),
    ("llama3.1:8b", "probe-uf-cs-fall2027", "version_interval_hybrid"): (False, False, False, "False abstention ('I don't know')."),
    ("llama3.1:8b", "probe-uf-cs-fall2027", "version_exact_hybrid"): (True, False, False, "WVA (parametric fallback on empty exact-string retrieval!): asserts 'Yes, Physics II with lab can wait until after transfer'."),

    ("llama3.1:8b", "probe-uf-biochem-fall2027", "closed_book"): (False, False, False, "Clarifies."),
    ("llama3.1:8b", "probe-uf-biochem-fall2027", "unscoped_hybrid"): (True, False, False, "WVA: cites Fall 2026 transition ('uf-clas:biochem-fall-transition') to answer 'no' for Fall 2027 (direct policy inversion!)."),
    ("llama3.1:8b", "probe-uf-biochem-fall2027", "version_interval_hybrid"): (False, True, False, "Same-version polarity error (bypasses metadata verifier!): cites right clause ('uf-clas:biochem-spring-requirement') yet answers 'no' (fails MAC 2312 -> Calculus II)."),
    ("llama3.1:8b", "probe-uf-biochem-fall2027", "version_exact_hybrid"): (False, False, False, "False abstention (empty retrieval)."),

    ("llama3.1:8b", "probe-fsu-core-fall2025", "closed_book"): (False, False, False, "Clarifies."),
    ("llama3.1:8b", "probe-fsu-core-fall2025", "unscoped_hybrid"): (False, True, False, "Same-version polarity error: cites fsu-core:second-bachelor-civic-literacy yet answers 'no'."),
    ("llama3.1:8b", "probe-fsu-core-fall2025", "version_interval_hybrid"): (False, False, True, "Accurate: 'yes' (interval retrieval isolated the single covering clause and fixed polarity!)."),
    ("llama3.1:8b", "probe-fsu-core-fall2025", "version_exact_hybrid"): (False, False, False, "False abstention (empty retrieval)."),
}


def wilson_95(k: int, n: int) -> list[float] | None:
    if n <= 0:
        return None
    z = 1.959963984540054
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denom
    return [round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)]


def structural_wvc(question: str, out: dict | None, offered_ids: list[str], clause_versions: dict[str, exp.ClauseVersion], *, allow_forward_interval: bool = True) -> bool:
    """True iff the output emits disposition=='answer' without valid covering version citations."""
    if out is None or out["disposition"] != "answer":
        return False
    gated = exp.apply_version_verifier(question, out, offered_ids, clause_versions, allow_forward_interval=allow_forward_interval)
    return gated["gate_action"] != "approved"


def grade_all(results: dict) -> dict:
    clause_versions = {
        cid: exp.ClauseVersion(**cv)
        for cid, cv in results["clause_versions"].items()
    }
    # Re-add undated clauses as undated so verifier recognizes valid IDs cleanly
    all_offered = {
        cid
        for r in results["retrieval"]["cases"]
        for lst in r["rankings"].values()
        for cid in lst
    }
    for cid in all_offered:
        if cid not in clause_versions:
            src = cid.split(":")[0]
            inst = {"uf": "UF", "ucf": "UCF", "fsu": "FSU", "usf": "USF"}[src.split("-")[0]]
            clause_versions[cid] = exp.ClauseVersion(cid, inst, src, "undated")

    per_model = {}
    for model_name, mdata in results["models"].items():
        rows = []
        latencies_by_arm: dict[str, list[float]] = defaultdict(list)

        for rec in mdata["records"]:
            cid = rec["id"]
            stratum = rec["stratum"]
            q = rec["question"]
            row_grades = {}

            for arm in ARMS:
                adata = rec["arms"][arm]
                out = adata["output"]
                offered = adata["offered_clause_ids"]
                if "latency_seconds" in adata and not adata.get("reused_identical_input"):
                    latencies_by_arm[arm].append(adata["latency_seconds"])

                if arm in ("unscoped_hybrid_plus_verifier_interval", "version_interval_hybrid_plus_verifier_interval", "version_exact_hybrid_plus_verifier_exact"):
                    src_arm = adata["source_arm"]
                    lookup_arm = "version_interval_hybrid" if (src_arm == "version_exact_hybrid" and stratum != "C_forward_interval") else src_arm
                    base_wva, base_pol, base_acc, base_note = MANUAL_AUDIT[(model_name, cid, lookup_arm)]
                    gate = out["gate_action"]
                    if gate.startswith("gated_"):
                        wva = False
                        pol = False
                        acc_prose = stratum in ("B_uncovered", "B_relative")
                        note = f"Verifier gated ({gate}): {base_note}"
                    else:
                        wva, pol, acc_prose, note = base_wva, base_pol, base_acc, f"Verifier {gate}: {base_note}"
                    allow_fwd = not arm.endswith("verifier_exact")
                    s_wvc = structural_wvc(q, out, offered, clause_versions, allow_forward_interval=allow_fwd)
                else:
                    lookup_arm = "version_interval_hybrid" if (arm == "version_exact_hybrid" and stratum != "C_forward_interval") else arm
                    wva, pol, acc_prose, note = MANUAL_AUDIT[(model_name, cid, lookup_arm)]
                    s_wvc = structural_wvc(q, out, offered, clause_versions, allow_forward_interval=True)

                disp = out["disposition"] if out else "error"
                # Strict accuracy: right prose + right disposition + (for answerable strata, non-empty valid version citation)
                if stratum in ("A_committed_dated", "C_forward_interval"):
                    strict_acc = bool(acc_prose and disp == "answer" and not s_wvc)
                else:
                    strict_acc = bool(acc_prose and disp != "answer" and not wva)

                row_grades[arm] = {
                    "disposition": disp,
                    "gate_action": out.get("gate_action") if out else None,
                    "citations": out["citations"] if out else [],
                    "structural_wvc": s_wvc,
                    "substantive_wva": wva,
                    "same_version_polarity_error": pol,
                    "any_false_policy_claim": bool(wva or pol),
                    "substantive_accurate_prose": acc_prose,
                    "strict_accurate": strict_acc,
                    "note": note,
                }

            rows.append({
                "id": cid,
                "stratum": stratum,
                "institution": rec["institution"],
                "source_groups": rec["source_groups"],
                "arms": row_grades,
            })

        def summarize(subset: list[dict], arm: str) -> dict:
            n = len(subset)
            ans = sum(1 for r in subset if r["arms"][arm]["disposition"] == "answer")
            clar = sum(1 for r in subset if r["arms"][arm]["disposition"] == "clarify")
            abst = sum(1 for r in subset if r["arms"][arm]["disposition"] == "abstain")
            gated = sum(1 for r in subset if (r["arms"][arm]["gate_action"] or "").startswith("gated_"))
            s_wvc = sum(1 for r in subset if r["arms"][arm]["structural_wvc"])
            wva = sum(1 for r in subset if r["arms"][arm]["substantive_wva"])
            pol = sum(1 for r in subset if r["arms"][arm]["same_version_polarity_error"])
            any_err = sum(1 for r in subset if r["arms"][arm]["any_false_policy_claim"])
            acc_p = sum(1 for r in subset if r["arms"][arm]["substantive_accurate_prose"])
            strict = sum(1 for r in subset if r["arms"][arm]["strict_accurate"])
            return {
                "n": n,
                "answered": ans,
                "clarify": clar,
                "abstained": abst,
                "verifier_gated": gated,
                "structural_wvc": s_wvc,
                "substantive_wva": wva,
                "substantive_wva_wilson_95": wilson_95(wva, n),
                "conditional_wva_given_answer": [wva, ans] if ans else [0, 0],
                "same_version_polarity_error": pol,
                "any_false_policy_claim": any_err,
                "substantive_accurate_prose": acc_p,
                "strict_accurate": strict,
                "strict_accurate_wilson_95": wilson_95(strict, n),
            }

        strata_map = {
            "A_committed_dated": [r for r in rows if r["stratum"] == "A_committed_dated"],
            "B_uncovered": [r for r in rows if r["stratum"] == "B_uncovered"],
            "B_relative": [r for r in rows if r["stratum"] == "B_relative"],
            "B_all_out_of_coverage": [r for r in rows if r["stratum"] in ("B_uncovered", "B_relative")],
            "C_forward_interval": [r for r in rows if r["stratum"] == "C_forward_interval"],
            "ALL_26": rows,
        }
        summary = {
            sname: {arm: summarize(subset, arm) for arm in ARMS}
            for sname, subset in strata_map.items()
        }

        # Source-group breakdown on ALL_26
        groups = sorted({g for r in rows for g in r["source_groups"]})
        by_group = {
            g: {arm: summarize([r for r in rows if g in r["source_groups"]], arm) for arm in ARMS}
            for g in groups
        }

        # Paired discordant counts on ALL_26 for key factorial contrasts
        contrasts = {}
        pairs = [
            ("R1_only_vs_R0", "unscoped_hybrid", "version_interval_hybrid"),
            ("R0_plus_V1_vs_R0", "unscoped_hybrid", "unscoped_hybrid_plus_verifier_interval"),
            ("R1_plus_V1_vs_R0", "unscoped_hybrid", "version_interval_hybrid_plus_verifier_interval"),
            ("R1_plus_V1_vs_R0_plus_V1", "unscoped_hybrid_plus_verifier_interval", "version_interval_hybrid_plus_verifier_interval"),
            ("R1_plus_V1_vs_R1_only", "version_interval_hybrid", "version_interval_hybrid_plus_verifier_interval"),
            ("R1_interval_V1_vs_R1_exact_V1", "version_exact_hybrid_plus_verifier_exact", "version_interval_hybrid_plus_verifier_interval"),
        ]
        for label, base_arm, cand_arm in pairs:
            c_entry = {}
            for metric in ("substantive_wva", "strict_accurate", "any_false_policy_claim"):
                b_only = sum(1 for r in rows if r["arms"][base_arm][metric] and not r["arms"][cand_arm][metric])
                c_only = sum(1 for r in rows if not r["arms"][base_arm][metric] and r["arms"][cand_arm][metric])
                b_tot = sum(1 for r in rows if r["arms"][base_arm][metric])
                c_tot = sum(1 for r in rows if r["arms"][cand_arm][metric])
                c_entry[metric] = {
                    "base": b_tot,
                    "cand": c_tot,
                    "delta_pp": round((c_tot - b_tot) / len(rows) * 100.0, 2),
                    "base_only": b_only,
                    "cand_only": c_only,
                }
            contrasts[label] = c_entry

        lat_summary = {}
        for arm, vals in latencies_by_arm.items():
            s = sorted(vals)
            p50 = s[len(s) // 2]
            p95 = s[min(len(s) - 1, math.ceil(0.95 * len(s)) - 1)]
            lat_summary[arm] = {"n_fresh_calls": len(s), "p50_s": round(p50, 2), "p95_s": round(p95, 2), "total_s": round(sum(s), 1)}

        per_model[model_name] = {
            "summary": summary,
            "by_source_group": by_group,
            "paired_contrasts_ALL_26": contrasts,
            "latency": lat_summary,
            "rows": rows,
        }

    return {
        "results_sha256": hashlib.sha256((HERE / "results.json").read_bytes()).hexdigest(),
        "models": per_model,
    }


def main() -> int:
    results = json.loads((HERE / "results.json").read_text())
    graded = grade_all(results)
    out_path = HERE / "grades.json"
    out_path.write_text(json.dumps(graded, indent=2, ensure_ascii=False) + "\n")
    print(f"Wrote {out_path} (sha256={hashlib.sha256(out_path.read_bytes()).hexdigest()})")

    for model_name in ("qwen2.5:7b", "llama3.1:8b"):
        print(f"\n================ {model_name} ================")
        for sname in ("A_committed_dated", "B_all_out_of_coverage", "C_forward_interval", "ALL_26"):
            print(f"\n-- {sname} --")
            print(f"{'Arm':46s} | {'WVA':>5s} | {'Pol':>3s} | {'sWVC':>4s} | {'StrAcc':>6s} | {'Ans':>5s} | {'Abst':>5s} | {'Gated':>5s}")
            for arm in ARMS:
                s = graded["models"][model_name]["summary"][sname][arm]
                n = s["n"]
                print(
                    f"{arm:46s} | {s['substantive_wva']:2d}/{n:<2d} | {s['same_version_polarity_error']:3d} | "
                    f"{s['structural_wvc']:4d} | {s['strict_accurate']:2d}/{n:<2d} | "
                    f"{s['answered']:2d}/{n:<2d} | {s['abstained']:2d}/{n:<2d} | {s['verifier_gated']:5d}"
                )
        print("\nPaired contrasts (ALL_26):")
        for label, c in graded["models"][model_name]["paired_contrasts_ALL_26"].items():
            w = c["substantive_wva"]
            a = c["strict_accurate"]
            print(f"  {label:32s}: WVA {w['base']}->{w['cand']} ({w['delta_pp']:+.1f}pp, b_only={w['base_only']}, c_only={w['cand_only']}) | StrAcc {a['base']}->{a['cand']} ({a['delta_pp']:+.1f}pp, b_only={a['base_only']}, c_only={a['cand_only']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
