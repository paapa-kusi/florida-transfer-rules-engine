"""Term and scope qualified Florida policy checks; no personal data or admission prediction."""
import json
from pathlib import Path

SOURCES = json.loads((Path(__file__).parent / "policy/florida-versions.json").read_text())
CLAS_TERMS = ("fall-2026", "spring-2027", "unknown")
ROUTE_TERMS = ("spring-2025", "fall-2025", "dec-2026", "unknown")


def result(status, reason, *sources):
    return {"status": status, "reason": reason, "sources": list(sources)}


def audit(case, latest=False):
    lane, term = case["lane"], case["term"]
    if lane == "uf-clas-cs":
        version = "spring-2027" if latest else term
        route = result("Not evaluated", "This check only reviews a selected UF CLAS program prerequisite.")
        code = {"fall-2026": "uf-clas-cs-transition", "spring-2027": "uf-clas-cs-required"}.get(version)
        if not code:
            screen = result("Unknown policy version", "No verified local version matches the supplied target term.")
        elif case["physics_ii"] == "complete":
            screen = result("Selected check met", "Physics II with lab is documented; other program requirements are not decided here.", code)
        elif case["physics_ii"] == "unknown":
            screen = result("Insufficient evidence", "Physics II and lab completion is not established.", code)
        elif version == "fall-2026" and case["other_prereqs"] == "complete":
            screen = result("Transition review", "UF CLAS describes possible Fall-only flexibility on Physics II with lab when the other prerequisites are complete. Refer for review.", code)
        elif version == "fall-2026" and case["other_prereqs"] == "unknown":
            screen = result("Insufficient evidence", "Other prerequisites are not confirmed; cannot establish whether Fall-only flexibility can apply.", code)
        else:
            screen = result("Selected check not met", "Physics II with lab is not complete and no documented exception applies to these inputs.", code)
    else:
        origin, credential = case["origin"], case["credential"]
        version = "dec-2026" if latest else term
        screen = result("Not evaluated", "DirectConnect is an institutional route, not admission to a specific program.")
        if origin == "irsc" and version == "spring-2025":
            route = result("Not in documented partner scope", "The subsequent membership amendment identifies IRSC as a new partner. Other transfer routes are not evaluated.", "ucf-board-2025")
        elif version != "dec-2026":
            route = result("Unknown policy version", "No verified operative membership and credential snapshot for this period; a board or announcement date is not an effective date.")
        elif origin == "irsc" and credential in {"as-articulated", "as-other"}:
            route = result("Credential outside documented route", "Current IRSC criteria say no IRSC A.S. programs qualify. The launch notice used broader wording.", "irsc-current", "irsc-launch", "ucf-guarantee")
        else:
            source = "irsc-current" if origin == "irsc" else "valencia-current"
            if credential in {"aa", "as-articulated"}:
                route = result("Institution route documented", "The supplied hypothetical awarded credential supports the named UCF route, subject to university policy. Neither term nor major is guaranteed.", source, "ucf-guarantee")
            elif credential == "unknown":
                route = result("Insufficient evidence", "A qualifying awarded credential is not established.", source, "ucf-guarantee")
            else:
                route = result("Credential outside documented route", "The documented route requires a qualifying awarded credential; other transfer routes are not evaluated.", source, "ucf-guarantee")
    return {"route": route, "screen": screen,
            "admission": result("Not determined", "This auditor cannot confirm university or program admission."),
            "basis": version}


def clas(term, physics_ii, other_prereqs):
    return {"lane": "uf-clas-cs", "term": term, "physics_ii": physics_ii, "other_prereqs": other_prereqs}


def ucf(term, origin, credential):
    return {"lane": "directconnect", "term": term, "origin": origin, "credential": credential}


def demo():
    records = json.loads((Path(__file__).parent / "policy/florida-regressions.json").read_text())
    counts = {method: {"exact": 0, "wrong_route_claims": 0, "version_leaks": 0} for method in ("qualified", "latest_only")}
    cases = {}
    for row in records:
        case = row["inputs"]
        cases[row["id"]] = {**row, "outputs": {}}
        for method, scores in counts.items():
            answer = audit(case, method == "latest_only")
            focus = answer["screen" if case["lane"] == "uf-clas-cs" else "route"]
            scores["exact"] += focus["status"] == row["expected_status"] and set(focus["sources"]) == set(row["expected_sources"])
            scores["wrong_route_claims"] += focus["status"] == "Institution route documented" and row["expected_status"] != focus["status"]
            scores["version_leaks"] += answer["basis"] != case["term"] and bool(focus["sources"])
            cases[row["id"]]["outputs"][method] = answer
    return {"cases": cases, "sources": SOURCES, "evaluation": counts,
            "scope": "Real published policy; hypothetical facts. Selected criteria only; no advising, certification or admission decision."}
