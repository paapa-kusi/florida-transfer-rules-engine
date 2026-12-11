"""Pure record rules for the SCNS descriptor audit (stdlib only, unit-tested).

Protocol: docs/research/scns-descriptor-audit.md. Labels come from course codes;
model text never contains them.
"""
import re
import unicodedata

TRAINING_PREFIXES = frozenset("ACG AMH AML AST CHM ENC FIN GLY LIT MAC MAR PHI PHY SPC STA WOH".split())
PILOT_PREFIXES = frozenset("ANT ARH BSC ECO MAN POS".split())
APPLIED_ARTS = frozenset("MVB MVH MVJ MVK MVO MVP MVS MVV MVW DAA".split())
ACADEMY = frozenset({"CJK"})
EXCEPTION_TITLE = re.compile(
    r"\b(special topics?|topics in|internship|practicum|practica|clinic(?:al)?|co-?op|cooperative education|"
    r"study abroad|seminar|independent study|directed (?:study|individual)|honors?)\b", re.I)
CROSSREF = re.compile(r"\b(same as|same course description as|equivalent to|cross-listed|also offered as)\b", re.I)
CODE_TOKEN = re.compile(r"\b[A-Z]{3}[ \t–-]*[0-9]{4,5}[A-Z]?\b", re.I)
SCHOOL_NAME = re.compile(
    r"\b(?:Indian River State College|Hillsborough (?:Community )?College|IRSC|HCC)\b", re.I
)
ZERO_CREDITS = re.compile(r"0+(?:\.0+)?")

# Headings. IRSC: "ACG 2001 - Title  (3 credits)" with optional title wrap.
# HCC: code line, title line(s), "3 Credits" line.
HEADING = {
    "IRSC": re.compile(
        r"^[ \t]*(?P<prefix>[A-Z]{3})[ \t]+(?P<number>[0-9]{4})(?P<suffix>[A-Z]?)[ \t]+[-–][ \t]+"
        r"(?P<title>[^\n]{1,140}?(?:\n(?![ \t]*\()[^\n]{1,80}?)?)\s*(?P<flags>(?:\(\s*[A-Z]\)\s*)*)"
        r"\((?P<units>[0-9.\s\-–]{0,12}?)\s*(?P<unit_kind>credits?|hours?|clock hours?)\s*\)",
        re.M | re.I),
    "HCC": re.compile(
        r"^[ \t]*(?P<prefix>[A-Z]{3})[ \t]+(?P<number>[0-9]{4})(?P<suffix>[A-Z]?)[ \t]*\n"
        r"(?![ \t]*[A-Z]{3}[ \t]+[0-9]{4})"
        r"(?P<title>[^\n]{2,140}(?:\n(?![ \t]*[0-9.\-–]+[ \t]+(?:Credits?|Contact|Clock|Hours?))"
        r"(?![ \t]*[A-Z]{3}[ \t]+[0-9]{4})[^\n]{2,80})?)\n"
        r"[ \t]*(?P<units>[0-9.\-– ]{1,9}?)[ \t]*(?P<unit_kind>Credits?|Contact Hours?|Clock Hours?|Hours?)\b[^\n]*$",
        re.M),
}
# Any recognized next heading is a hard record boundary (ADR 0018), even when the
# strict pattern cannot parse its title or units.
BOUNDARY = {
    "IRSC": re.compile(r"^[ \t]*[A-Z]{3}[ \t]+(?:[0-9]{4}[A-Z]?[ \t]+)?[-–][ \t]+[A-Za-z]", re.M),
    "HCC": re.compile(r"^[ \t]*[A-Z]{3}[ \t]+[0-9]{4}[A-Z]?[ \t]*\n(?![ \t]*[A-Z]{3}[ \t]+[0-9]{4})[ \t]*[A-Z][a-z]", re.M),
}
RUNNING_HEADER = {
    "IRSC": re.compile(r"^[ \t]*(?:\d{1,3}\|[^\n]*CATALOG[^\n]*|[A-Z’'&, ]+\|[ \t]*\d{1,3})[ \t]*$", re.M),
    "HCC": re.compile(r"^[ \t]*(?:HILLSBOROUGH COMMUNITY COLLEGE CATALOG[^\n]*|www\.hccfl\.edu[ \t]+\d{1,3})[ \t]*$", re.M),
}
# IRSC section banners such as "ACR - AIR CONDITIONING, \nREFRIGERATION, AND HEATING".
BANNER = re.compile(r"^[ \t]*[A-Z]{3}[ \t]*[-–][ \t]+[A-Z][A-Z ,&/()'’\-]+$(?:\n^[ \t]*[A-Z][A-Z ,&/()'’\-]+$)*", re.M)


def normalize(text):
    text = text.replace("­\n", "").replace("­", "")
    return unicodedata.normalize("NFKC", text)


def identity_key(prefix, number, suffix):
    """SCNS identity: prefix + last three digits + lab code. Level digit ignored."""
    return (prefix, number[1:], suffix if suffix in ("C", "L") else "")


def mask_codes(text):
    return CODE_TOKEN.sub("[COURSE]", text)


def mask_identifiers(text):
    return mask_codes(SCHOOL_NAME.sub("[SCHOOL]", text))


def unique_top_index(scores):
    top_score = max(scores)
    matches = [index for index, score in enumerate(scores) if score == top_score]
    return matches[0] if len(matches) == 1 else None


def clean_body(institution, body):
    body = RUNNING_HEADER[institution].sub("", body)
    body = BANNER.sub("", body)
    return " ".join(body.split())


def _has_credit_units(record):
    return record["unit_kind"].lower().startswith("credit") and not ZERO_CREDITS.fullmatch(record.get("units", ""))


def _excluded_identity(record):
    prefix, number, suffix = record["prefix"], record["number"], record["suffix"]
    if prefix in TRAINING_PREFIXES:
        return "training_prefix"
    if prefix in PILOT_PREFIXES:
        return "pilot_prefix"
    if number[0] == "0":
        return "career_or_developmental"
    if int(number[1:]) >= 900:
        return "x900_series"
    if record.get("non_transfer"):
        return "non_transfer_flag"
    if not _has_credit_units(record):
        return "non_credit_units"
    if suffix == "H":
        return "honors_variant"
    if suffix and suffix not in ("C", "L"):
        return "other_suffix"
    return None


def _excluded_content(record):
    prefix, number = record["prefix"], record["number"]
    if prefix in APPLIED_ARTS:
        return "applied_performing_arts"
    if prefix == "TPP" and int(number[1:]) < 300:
        return "applied_performing_arts"
    if prefix in ACADEMY:
        return "criminal_justice_academy"
    if EXCEPTION_TITLE.search(record["title"]):
        return "exception_title"
    if CROSSREF.search(record["description"]):
        return "cross_reference"
    if len(record["description"].split()) < 8:
        return "short_description"
    return None


def exclusion_reason(record):
    """Return the first exclusion that applies, else None."""
    return _excluded_identity(record) or _excluded_content(record)


def model_text(record):
    return mask_identifiers(f"{record['title']}. {record['description']}")
