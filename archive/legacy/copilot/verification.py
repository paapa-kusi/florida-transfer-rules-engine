"""Project authenticated typed policy decisions into the Copilot answer schema."""

import re
from urllib.parse import urlsplit

from typed_policy import evaluate_exact


def _official_link(value):
    try:
        url = urlsplit(value or "")
    except ValueError:
        return False
    return url.scheme == "https" and bool(url.hostname) and url.username is None


def _citation(clause, registry, cutoff):
    artifact = registry.verified_artifact(clause, cutoff)
    digest = artifact.sha256 if artifact else clause.source_sha256
    observed = artifact.captured_date if artifact else clause.source_observed_date
    if not _official_link(clause.source_url) or not re.fullmatch(r"[0-9a-f]{64}", digest or ""):
        return None
    return {
        "clause_id": clause.clause_id,
        "source_url": clause.source_url,
        "source_sha256": digest,
        "observed_on": observed.isoformat(),
        "capture_kind": "archive" if artifact else "registry",
    }


def verify_policy(fact, registry):
    """Publish only the question, polarity and controlling evidence confirmed by the verifier."""
    result = evaluate_exact(fact, registry)
    clauses = {clause.clause_id: clause for clause in registry.clauses}
    citations = [_citation(clauses[clause_id], registry, fact.effective_cutoff) for clause_id in result.cited_clause_ids]
    citations = [] if None in citations else citations
    answer = {
        "status": "abstain",
        "decision": None,
        "reason": result.reason.name if result.reason else "MISSING_CONTROLLING_EVIDENCE",
        "citations": citations,
        "case_id": fact.case_id,
        "scope": fact.scope.name,
        "subject": fact.subject,
        "modality": fact.modality.name,
        "term_kind": fact.term_kind.name,
        "question": fact.question.name,
        "target_term": fact.target_term.label() if fact.target_term else None,
        "explanation": result.explanation,
        "qualifiers": list(result.qualifiers),
    }
    if result.polarity != "ABSTAIN" and citations:
        answer.update(status="verified", decision=result.status.name, reason=None)
    elif result.polarity != "ABSTAIN":
        answer["explanation"] = "The controlling evidence could not be established."
    return answer
