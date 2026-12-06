"""Small typed public evaluator for two Florida transfer scopes.

Scopes: UF CLAS residential Computer Science (Physics II with lab) and the IRSC to UCF
DirectConnect institution route. Every date and term is explicit. There is no parameter that
chooses a policy version. Hypothetical facts only; no credit, eligibility or admission decision.
"""
import _thread
import json
from math import isfinite
import os
from collections import OrderedDict
from dataclasses import dataclass, field, replace
from datetime import date
from enum import Enum
from pathlib import Path
from types import MappingProxyType

from evidence import evidence_all, evidence_any

REGISTRY_PATH = Path(__file__).parent / "policy/florida-typed-clauses.json"
SEASONS = {"SPRING": 1, "SUMMER": 2, "FALL": 3}


class Scope(Enum):
    STATEWIDE_2PLUS2 = "STATEWIDE_2PLUS2"
    INSTITUTION_PARTNER = "INSTITUTION_PARTNER"
    RESTRICTED_MAJOR = "RESTRICTED_MAJOR"


class Modality(Enum):
    RESIDENTIAL = "RESIDENTIAL"
    ONLINE = "ONLINE"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    UNKNOWN = "UNKNOWN"


class TermKind(Enum):
    APPLICATION = "APPLICATION"
    ENTRY = "ENTRY"
    UNKNOWN = "UNKNOWN"


class Question(Enum):
    MINIMUM_CRITERIA = "MINIMUM_CRITERIA"
    SELECTED_PHYSICS_II_LAB = "SELECTED_PHYSICS_II_LAB"
    REVIEW_STAGE_GATE = "REVIEW_STAGE_GATE"
    PARTNER_ROUTE = "PARTNER_ROUTE"
    CREDENTIAL_QUALIFIES = "CREDENTIAL_QUALIFIES"
    LIMITED_ACCESS_ADMISSION = "LIMITED_ACCESS_ADMISSION"
    APPLICANT_CLASSIFICATION = "APPLICANT_CLASSIFICATION"
    REQUIRED_COURSE_CHECKLIST = "REQUIRED_COURSE_CHECKLIST"


class AsOf(Enum):
    OBSERVATION_DATE = "OBSERVATION_DATE"
    TARGET_TERM = "TARGET_TERM"


class CourseStatus(Enum):
    COMPLETE = "COMPLETE"
    MISSING = "MISSING"
    IN_PROGRESS = "IN_PROGRESS"
    UNKNOWN = "UNKNOWN"


class ProgramAccess(Enum):
    LIMITED_ACCESS = "LIMITED_ACCESS"
    NOT_LIMITED_ACCESS = "NOT_LIMITED_ACCESS"
    UNKNOWN = "UNKNOWN"


class AwardKind(Enum):
    AA = "AA"
    AS_ARTICULATED = "AS_ARTICULATED"
    AS_OTHER = "AS_OTHER"
    NONE = "NONE"
    UNKNOWN = "UNKNOWN"


class AwardStatus(Enum):
    AWARDED = "AWARDED"
    PLANNED = "PLANNED"
    UNKNOWN = "UNKNOWN"


class EventKind(Enum):
    STANDING_PAGE = "STANDING_PAGE"
    PROPOSAL = "PROPOSAL"
    COMMITTEE_RECOMMENDATION = "COMMITTEE_RECOMMENDATION"
    ISSUER_ANNOUNCEMENT = "ISSUER_ANNOUNCEMENT"
    PARTNER_TERM_STATEMENT = "PARTNER_TERM_STATEMENT"
    RESCISSION = "RESCISSION"


class Tense(Enum):
    TERM_RULE = "TERM_RULE"
    PRESENT_TENSE = "PRESENT_TENSE"
    DATED_STATEMENT = "DATED_STATEMENT"


class Status(Enum):
    MET = "MET"
    ROUTE_DOCUMENTED = "ROUTE_DOCUMENTED"
    NOT_MET = "NOT_MET"
    NOT_IN_SCOPE_OF_ROUTE = "NOT_IN_SCOPE_OF_ROUTE"
    PRELAUNCH_NOT_AVAILABLE = "PRELAUNCH_NOT_AVAILABLE"
    CREDENTIAL_OUTSIDE_ROUTE = "CREDENTIAL_OUTSIDE_ROUTE"
    ABSTAIN = "ABSTAIN"


class Reason(Enum):
    UNKNOWN_VERSION = "UNKNOWN_VERSION"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    OUT_OF_SCOPE = "OUT_OF_SCOPE"
    TEMPORAL_LIMIT = "TEMPORAL_LIMIT"
    UNSUPPORTED_INPUT = "UNSUPPORTED_INPUT"
    SOURCE_CONFLICT = "SOURCE_CONFLICT"
    TERM_KIND_MISMATCH = "TERM_KIND_MISMATCH"


POSITIVE = {Status.MET, Status.ROUTE_DOCUMENTED}
NEGATIVE = {Status.NOT_MET, Status.NOT_IN_SCOPE_OF_ROUTE, Status.PRELAUNCH_NOT_AVAILABLE, Status.CREDENTIAL_OUTSIDE_ROUTE}
# Which kind of authority each clause role may carry. A recommendation can never pose as a partner term.
ROLE_KINDS = {
    "UF_COURSE_LIST": EventKind.STANDING_PAGE, "UF_PHY2_TERM_RULE": EventKind.STANDING_PAGE,
    "MODALITY_REDIRECT": EventKind.STANDING_PAGE, "GUARANTEE_AND_PROGRAM_SCOPE": EventKind.STANDING_PAGE,
    "AS_NONE": EventKind.STANDING_PAGE, "PARTNER_TERM": EventKind.PARTNER_TERM_STATEMENT,
    "ALUMNI_AA": EventKind.ISSUER_ANNOUNCEMENT, "PROPOSAL": EventKind.PROPOSAL,
    "COMMITTEE_RECOMMENDATION": EventKind.COMMITTEE_RECOMMENDATION, "RESCISSION": EventKind.RESCISSION,
}
CLAUSE_KEYS = ("clause_id", "source_id", "source_url", "source_sha256", "scope", "subject", "role", "event_kind", "tense",
               "term_kind", "from_term", "applies_onward", "publication_date", "last_modified_date", "source_observed_date",
               "pre_cutoff_artifact_sha256", "provenance_status", "summary")
CONTEXT_ONLY_ROLES = ("ALUMNI_AA", "PROPOSAL", "COMMITTEE_RECOMMENDATION", "RESCISSION")
CONTEXT_ROLES = ("PARTNER_TERM", *CONTEXT_ONLY_ROLES[:-1])
SUPPORTED_QUESTIONS = {
    Scope.RESTRICTED_MAJOR: {Question.MINIMUM_CRITERIA, Question.SELECTED_PHYSICS_II_LAB, Question.REQUIRED_COURSE_CHECKLIST},
    Scope.INSTITUTION_PARTNER: {Question.PARTNER_ROUTE, Question.CREDENTIAL_QUALIFIES, Question.LIMITED_ACCESS_ADMISSION},
}


@dataclass(frozen=True)
class Term:
    year: int
    season: str

    def __post_init__(self):
        if self.season not in SEASONS or not isinstance(self.year, int) or not 1990 <= self.year <= 2100:
            raise ValueError(f"Invalid term: {self.year!r} {self.season!r}")

    @property
    def order(self):
        return (self.year, SEASONS[self.season])

    def __lt__(self, other):
        return self.order < other.order

    def __le__(self, other):
        return self.order <= other.order

    def __gt__(self, other):
        return self.order > other.order

    def __ge__(self, other):
        return self.order >= other.order

    def label(self):
        return f"{self.season.title()} {self.year}"


def parse_term(text):
    parts = text.split(" ") if isinstance(text, str) else []
    if (len(parts) != 2 or len(parts[1]) != 4 or not parts[1].isascii() or not parts[1].isdigit()
            or not parts[0].isascii() or parts[0].upper() not in SEASONS or parts[0] != parts[0].title()):
        raise ValueError(f"Term must look like 'Spring 2027': {text!r}")
    return Term(int(parts[1]), parts[0].upper())


def parse_date(text):
    try:
        value = date.fromisoformat(text)
    except (TypeError, ValueError):
        raise ValueError(f"Date must be ISO YYYY-MM-DD: {text!r}") from None
    if value.isoformat() != text:
        raise ValueError(f"Date must be ISO YYYY-MM-DD: {text!r}")
    return value


def parse_month(text):
    if text is None:
        return None
    if (not isinstance(text, str) or len(text) != 7 or not text.isascii() or text[4] != "-"
            or not (text[:4] + text[5:]).isdigit() or text[:4] == "0000" or not 1 <= int(text[5:]) <= 12):
        raise ValueError(f"Month must be YYYY-MM: {text!r}")
    return (int(text[:4]), int(text[5:]))


def _enum(kind, value):
    try:
        return kind[value]
    except (KeyError, TypeError):
        raise ValueError(f"{value!r} is not a {kind.__name__}") from None


def _strict(text):
    def check(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    try:
        decoded = json.loads(text, object_pairs_hook=check)
    except RecursionError:
        raise ValueError("JSON exceeds maximum depth of 64") from None
    pending = [(decoded, "$", 0)]
    while pending:
        value, path, depth = pending.pop()
        if depth > 64:
            raise ValueError(f"JSON exceeds maximum depth of 64 at {path}")
        if isinstance(value, dict):
            pending.extend((child, f"{path}.{key}", depth + 1) for key, child in value.items())
        elif isinstance(value, list):
            pending.extend((child, f"{path}[{index}]", depth + 1) for index, child in enumerate(value))
        elif type(value) is float and not isfinite(value):
            raise ValueError(f"Non-finite JSON number at {path}")
    return decoded


def _is_sha256(value):
    return type(value) is str and len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def _exact_keys(data, expected, label, optional=()):
    if not isinstance(data, dict) or not set(expected) <= set(data) <= set(expected) | set(optional):
        raise ValueError(f"{label} keys must be exactly {sorted(expected)}" + (f" plus optionally {sorted(optional)}" if optional else ""))


def _course_code(code):
    if not isinstance(code, str) or len(code) not in (7, 8) or not code[:3].isalpha() or not code[:3].isupper() \
            or not code[3:7].isdigit() or (len(code) == 8 and code[7] != "L"):
        raise ValueError(f"Course code must look like 'MAC2311' or 'PHY2054L': {code!r}")
    return code


@dataclass(frozen=True)
class Award:
    kind: AwardKind
    status: AwardStatus
    award_month: str | None = None
    award_term: Term | None = None

    def __post_init__(self):
        month = parse_month(self.award_month)
        if month is not None and self.award_term is not None and month[0] != self.award_term.year:
            raise ValueError("award_month and award_term must name the same calendar year")

    @staticmethod
    def from_json(data):
        _exact_keys(data, ("kind", "status", "award_month", "award_term"), "award")
        term = data["award_term"]
        return Award(_enum(AwardKind, data["kind"]), _enum(AwardStatus, data["status"]), data["award_month"],
                     parse_term(term) if term is not None else None)


@dataclass(frozen=True, kw_only=True)
class FactRecord:
    case_id: str
    scope: Scope
    subject: str
    modality: Modality
    question: Question
    term_kind: TermKind
    target_term: Term | None = None
    question_as_of: AsOf
    evaluation_date: date
    observation_date: date
    award: Award = field(default_factory=lambda: Award(AwardKind.NONE, AwardStatus.UNKNOWN))
    physics_ii_lecture: CourseStatus = CourseStatus.UNKNOWN
    physics_ii_lab: CourseStatus = CourseStatus.UNKNOWN
    program_access: ProgramAccess = ProgramAccess.UNKNOWN
    unmodeled_facts: tuple = ()
    source_snapshot_ids: tuple = ()
    # Optional. The last date the evidence may be drawn from. The effective cutoff is the earlier of this and
    # evaluation_date. observation_date is only the date the snapshot was recorded and may follow either cutoff.
    evidence_cutoff_date: date | None = None
    # Optional course-by-course statuses for the required-course checklist. A code that is absent is UNKNOWN.
    course_statuses: tuple = ()

    def __post_init__(self):
        if not isinstance(self.case_id, str) or not self.case_id.strip():
            raise ValueError("case_id is required")
        self._validate_dates()
        statuses = self.course_statuses.items() if isinstance(self.course_statuses, dict) else self.course_statuses
        pairs = tuple((_course_code(code), status) for code, status in statuses)
        if any(not isinstance(status, CourseStatus) for _, status in pairs) or len({code for code, _ in pairs}) != len(pairs):
            raise ValueError("course_statuses must map each course code once to a CourseStatus")
        object.__setattr__(self, "course_statuses", tuple(sorted(pairs)))

    def _validate_dates(self):
        for field_name in ("evaluation_date", "observation_date"):
            if type(getattr(self, field_name)) is not date:
                raise ValueError(f"{field_name} must be a date")
        if self.evidence_cutoff_date is not None and type(self.evidence_cutoff_date) is not date:
            raise ValueError("evidence_cutoff_date must be a date or None")

    @property
    def effective_cutoff(self):
        """The last date any evidence may be visible: the earlier of the evaluation and evidence cutoffs."""
        if self.evidence_cutoff_date is None:
            return self.evaluation_date
        return min(self.evaluation_date, self.evidence_cutoff_date)

    @property
    def reference_date(self):
        """The date policy comparisons use for 'as observed': the snapshot date, never later than the effective cutoff."""
        return min(self.observation_date, self.effective_cutoff)

    def course_status(self, code):
        return dict(self.course_statuses).get(code, CourseStatus.UNKNOWN)

    @staticmethod
    def from_json(data):
        fields = ("case_id", "scope", "subject", "modality", "question", "term_kind", "target_term", "question_as_of",
                  "evaluation_date", "observation_date", "award", "physics_ii_lecture", "physics_ii_lab",
                  "program_access", "unmodeled_facts", "source_snapshot_ids")
        _exact_keys(data, fields, "fact", optional=("evidence_cutoff_date", "course_statuses"))
        statuses = data.get("course_statuses", {})
        if not isinstance(statuses, dict):
            raise ValueError("course_statuses must be an object")
        if not isinstance(data["unmodeled_facts"], dict) or not isinstance(data["source_snapshot_ids"], list):
            raise ValueError("unmodeled_facts must be an object and source_snapshot_ids a list")
        target = data["target_term"]
        return FactRecord(
            case_id=data["case_id"], scope=_enum(Scope, data["scope"]), subject=data["subject"],
            modality=_enum(Modality, data["modality"]), question=_enum(Question, data["question"]),
            term_kind=_enum(TermKind, data["term_kind"]), target_term=parse_term(target) if target is not None else None,
            question_as_of=_enum(AsOf, data["question_as_of"]), evaluation_date=parse_date(data["evaluation_date"]),
            observation_date=parse_date(data["observation_date"]), award=Award.from_json(data["award"]),
            physics_ii_lecture=_enum(CourseStatus, data["physics_ii_lecture"]),
            physics_ii_lab=_enum(CourseStatus, data["physics_ii_lab"]),
            program_access=_enum(ProgramAccess, data["program_access"]),
            unmodeled_facts=tuple(sorted(data["unmodeled_facts"].items())),
            source_snapshot_ids=tuple(data["source_snapshot_ids"]),
            evidence_cutoff_date=parse_date(data["evidence_cutoff_date"]) if "evidence_cutoff_date" in data else None,
            course_statuses={code: _enum(CourseStatus, value) for code, value in statuses.items()})


def load_facts(text):
    data = _strict(text)
    if not isinstance(data, dict) or not isinstance(data.get("facts"), list):
        raise ValueError("Expected an object with a facts list")
    return [FactRecord.from_json(row) for row in data["facts"]]


@dataclass(frozen=True)
class Clause:
    clause_id: str
    source_id: str
    source_url: str
    source_sha256: str
    scope: Scope
    subject: str
    role: str
    event_kind: EventKind
    tense: Tense
    term_kind: TermKind
    from_term: Term
    applies_onward: bool
    publication_date: date
    last_modified_date: date
    source_observed_date: date
    pre_cutoff_artifact_sha256: str
    provenance_status: str
    summary: str

    def __post_init__(self):
        required = {"scope": Scope, "event_kind": EventKind, "tense": Tense, "source_observed_date": date,
                    "applies_onward": bool}
        optional = {"term_kind": TermKind, "from_term": Term, "publication_date": date, "last_modified_date": date}
        for field, kind in required.items():
            if type(getattr(self, field)) is not kind:
                raise ValueError(f"Clause {field} must be {kind.__name__}")
        for field, kind in optional.items():
            value = getattr(self, field)
            if value is not None and type(value) is not kind:
                raise ValueError(f"Clause {field} must be {kind.__name__} or None")
        for field in ("clause_id", "source_id", "source_url", "subject", "role", "provenance_status", "summary"):
            if type(getattr(self, field)) is not str:
                raise ValueError(f"Clause {field} must be a string")
        if self.role not in CONTEXT_ONLY_ROLES and not self.source_id.strip():
            raise ValueError("Clause source_id is required for controlling evidence")
        if self.source_sha256 is not None and not _is_sha256(self.source_sha256):
            raise ValueError("Clause source_sha256 must be null or 64 lowercase hex characters")

    @staticmethod
    def from_json(row):
        _exact_keys(row, CLAUSE_KEYS, "clause")
        artifact = row["pre_cutoff_artifact_sha256"]
        if artifact is not None and not _is_sha256(artifact):
            raise ValueError("pre_cutoff_artifact_sha256 must be null or 64 lowercase hex characters")

        def optional(parser, key):
            return parser(row[key]) if row[key] is not None else None
        return Clause(
            row["clause_id"], row["source_id"], row["source_url"], row["source_sha256"], _enum(Scope, row["scope"]),
            row["subject"], row["role"], _enum(EventKind, row["event_kind"]), _enum(Tense, row["tense"]),
            optional(lambda v: _enum(TermKind, v), "term_kind"), optional(parse_term, "from_term"),
            row["applies_onward"], optional(parse_date, "publication_date"), optional(parse_date, "last_modified_date"),
            parse_date(row["source_observed_date"]), artifact, row["provenance_status"], row["summary"])


@dataclass(frozen=True)
class Checklist:
    """An explicit required-course list. Each requirement lists its acceptable alternatives; an alternative is a
    tuple of course codes that must all be complete. Nothing is paired across alternatives.

    list_only_requirements names requirements that the course-list clause settles without the term clause. It is
    empty unless registered, and an empty set cites both clauses (fail closed). incomplete_alternatives names
    requirements whose listed alternatives are not known to be all of them; such a requirement can never be
    ruled out by missing courses, because an unlisted alternative could still satisfy it."""
    checklist_id: str
    scope: Scope
    subject: str
    course_list_clause_id: str
    term_clause_id: str
    list_complete: bool
    requirements: tuple
    source_span: str
    list_only_requirements: tuple = ()
    incomplete_alternatives: tuple = ()

    def __post_init__(self):
        # Directly constructed checklists get the same checks as JSON ones. An empty requirement or alternative
        # would otherwise read as vacuously ruled out (all([]) is true) or vacuously complete.
        if not isinstance(self.list_complete, bool):
            raise ValueError("list_complete must be true or false")
        if not isinstance(self.scope, Scope) or any(not isinstance(v, str) or not v for v in (
                self.checklist_id, self.subject, self.course_list_clause_id, self.term_clause_id)) or not isinstance(self.source_span, str):
            raise ValueError("checklist identity fields must be a Scope and non-empty strings")
        if not isinstance(self.requirements, tuple) or not self.requirements:
            raise ValueError("checklist needs a tuple of at least one requirement")
        names = []
        for item in self.requirements:
            if not isinstance(item, tuple) or len(item) != 2 or not isinstance(item[0], str) or not item[0]:
                raise ValueError("requirement must be a (requirement_id, alternatives) pair")
            name, alternatives = item
            if not isinstance(alternatives, tuple) or not alternatives or any(not isinstance(alt, tuple) or not alt for alt in alternatives):
                raise ValueError(f"{name}: requirement needs at least one non-empty alternative")
            for alt in alternatives:
                for code in alt:
                    _course_code(code)
                if len(set(alt)) != len(alt):
                    raise ValueError(f"{name}: an alternative lists a course twice")
            names.append(name)
        if len(set(names)) != len(names):
            raise ValueError("Duplicate requirement_id in checklist")
        for field_name in ("list_only_requirements", "incomplete_alternatives"):
            value = getattr(self, field_name)
            if not isinstance(value, tuple) or any(item not in names for item in value) or len(set(value)) != len(value):
                raise ValueError(f"{field_name} must name each known requirement at most once")

    @staticmethod
    def from_json(row):
        _exact_keys(row, ("checklist_id", "scope", "subject", "course_list_clause_id", "term_clause_id", "list_complete",
                          "requirements", "source_span"), "checklist", optional=("list_only_requirements", "incomplete_alternatives"))
        if not isinstance(row["requirements"], list):
            raise ValueError("checklist requirements must be a list")
        requirements = []
        for item in row["requirements"]:
            _exact_keys(item, ("requirement_id", "alternatives"), "requirement")
            if not isinstance(item["alternatives"], list) or any(not isinstance(alt, list) for alt in item["alternatives"]):
                raise ValueError("alternatives must be a list of lists of course codes")
            requirements.append((item["requirement_id"], tuple(map(tuple, item["alternatives"]))))
        extra = {}
        for key in ("list_only_requirements", "incomplete_alternatives"):
            if key in row and (not isinstance(row[key], list) or any(not isinstance(i, str) for i in row[key])):
                raise ValueError(f"{key} must be a list of requirement ids")
            extra[key] = tuple(row.get(key, ()))
        return Checklist(row["checklist_id"], _enum(Scope, row["scope"]), row["subject"], row["course_list_clause_id"],
                         row["term_clause_id"], row["list_complete"], tuple(requirements), row["source_span"], **extra)


@dataclass(frozen=True)
class Artifact:
    """Bytes of a pre-cutoff capture and the date they were captured. The evaluator recomputes the digest from
    the bytes; a bare digest on a clause is never accepted. The capture date is an assertion of whoever builds
    the Artifact: an explicit historical-artifact path must authenticate date and bytes (for example from an
    archive with its own provenance) before constructing one. Nothing in this repository does so today."""
    content: bytes
    captured_date: date

    def __post_init__(self):
        if not isinstance(self.content, bytes) or not self.content or type(self.captured_date) is not date:
            raise ValueError("Artifact needs non-empty bytes and a date")

    @property
    def sha256(self):
        import hashlib  # deferred: only authenticating real artifact bytes needs it, and no production row carries one
        return hashlib.sha256(self.content).hexdigest()


class Registry:
    def __init__(self, clauses, checklists=(), artifacts=(), *, unresolved_controls=(),
                 archive_only=(), reviewed_archive_ids=None):
        self.clauses = tuple(clauses)
        self.checklists = tuple(checklists)
        self._unresolved_controls = tuple(unresolved_controls)
        self._archive_only = frozenset(archive_only)
        self._reviewed_archive_ids = None if reviewed_archive_ids is None else frozenset(reviewed_archive_ids)
        by_hash = {}
        for artifact in artifacts:
            if not isinstance(artifact, Artifact):
                raise ValueError("artifacts must be Artifact instances")
            if by_hash.setdefault(artifact.sha256, artifact).captured_date != artifact.captured_date:
                raise ValueError("The same artifact bytes carry two capture dates")
        self._artifacts = MappingProxyType(by_hash)
        ids = [clause.clause_id for clause in self.clauses]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate clause_id in registry")
        for clause in self.clauses:
            if ROLE_KINDS.get(clause.role) != clause.event_kind:
                raise ValueError(f"{clause.clause_id}: role {clause.role} cannot carry authority {clause.event_kind.name}")

    def find(self, scope, subject, role):
        return [c for c in self.clauses if (c.scope, c.subject, c.role) == (scope, subject, role)]

    def visible(self, fact, role):
        visible, exclusions, _ = self._evidence(fact, role)
        return visible, exclusions

    @staticmethod
    def _term_limit(clause, fact):
        # Application and entry terms are comparable only within their own kind.
        if fact.term_kind is TermKind.UNKNOWN or clause.term_kind in (None, TermKind.UNKNOWN):
            return None
        if fact.term_kind is not clause.term_kind:
            return Reason.TERM_KIND_MISMATCH
        # The stated launch term can answer questions about entry before launch.
        if clause.role == "PARTNER_TERM" or clause.from_term is None or fact.target_term is None:
            return None
        if fact.target_term < clause.from_term:
            return Reason.UNKNOWN_VERSION
        if not clause.applies_onward and fact.target_term > clause.from_term:
            return Reason.TEMPORAL_LIMIT
        return None

    def _potentially_applies(self, clause, fact):
        if clause.role in ("AS_NONE", "GUARANTEE_AND_PROGRAM_SCOPE") and clause.source_observed_date != fact.observation_date:
            return False
        return self._term_limit(clause, fact) is None

    def _evidence(self, fact, role, *, require_exact=False, rescission_gate=False):
        """Keep unavailable controlling wording distinct from a source outside the cutoff."""
        visible, exclusions, missing = [], [], []
        cutoff = fact.effective_cutoff
        clauses = self.find(fact.scope, fact.subject, role)
        unresolved = set()
        if require_exact or rescission_gate:
            for clause in self._unresolved_controls:
                if (clause.scope, clause.subject, clause.role) == (fact.scope, fact.subject, role):
                    clauses.append(clause)
                    unresolved.add(clause.clause_id)
        for clause in clauses:
            applicable = self._potentially_applies(clause, fact)
            unverified = clause.clause_id in unresolved
            if (rescission_gate or unverified) and not applicable:
                continue
            usable, note = self._visibility(clause, cutoff)
            if applicable and (require_exact or rescission_gate):
                unavailable = (note in ("SOURCE_MODIFIED_AFTER_CUTOFF", "ARCHIVE_NOT_AVAILABLE_AT_CUTOFF")
                               or (require_exact and note == "SOURCE_NOT_YET_OBSERVED"))
                # An undated reviewed source can be unresolved without proving availability.
                missing_capture = unverified and note != "SOURCE_NOT_YET_PUBLISHED"
                later_capture = (require_exact and usable and clause.source_observed_date > cutoff
                                 and self.verified_artifact(clause, cutoff) is None)
                if unavailable or missing_capture or later_capture:
                    if unavailable:
                        missing.append(note)
                    missing.append(f"EXACT_CUTOFF_WORDING_UNAVAILABLE:{clause.clause_id}")
                    continue
            if usable:
                visible.append(clause)
            elif note not in exclusions:
                exclusions.append(note)
        return visible, tuple(exclusions), tuple(dict.fromkeys(missing))

    def _visibility(self, clause, cutoff):
        """(usable, note). Published or observed by the cutoff, and not modified after it unless the registry holds an
        authenticated pre-cutoff artifact for the clause (see verified_artifact; a digest alone is not one).
        A modification date after the cutoff means the wording at the cutoff is unknown.
        The cutoff is always the fact's effective cutoff. A verified artifact can establish availability without an
        issuer publication date. A known later publication still excludes the clause."""
        if clause.publication_date is not None and clause.publication_date > cutoff:
            return False, "SOURCE_NOT_YET_PUBLISHED"
        if clause.publication_date is None and clause.source_observed_date > cutoff \
                and self.verified_artifact(clause, cutoff) is None:
            return False, "SOURCE_NOT_YET_OBSERVED"
        if clause.clause_id in self._archive_only and self.verified_artifact(clause, cutoff) is None:
            return False, "ARCHIVE_NOT_AVAILABLE_AT_CUTOFF"
        if clause.last_modified_date and clause.last_modified_date > cutoff \
                and self.verified_artifact(clause, cutoff) is None:
            return False, "SOURCE_MODIFIED_AFTER_CUTOFF"
        return True, None


    def checklist(self, scope, subject):
        found = [c for c in self.checklists if (c.scope, c.subject) == (scope, subject)]
        return found[0] if len(found) == 1 else None

    def knows(self, scope, subject):
        return any((c.scope, c.subject) == (scope, subject) for c in (*self.clauses, *self._unresolved_controls))

    def verified_artifact(self, clause, cutoff):
        """The authenticated pre-cutoff capture for this clause, or None. The digest must be recomputed from held
        bytes, the capture must not precede the clause's publication, and it must not follow the cutoff."""
        digest = clause.pre_cutoff_artifact_sha256
        if self._reviewed_archive_ids is not None and clause.clause_id not in self._reviewed_archive_ids:
            return None
        artifact = self._artifacts.get(digest) if isinstance(digest, str) else None
        if artifact is None or artifact.captured_date > cutoff:
            return None
        if clause.publication_date is not None and artifact.captured_date < clause.publication_date:
            return None
        return artifact


# Parsed registries are kept by exact file bytes, so a changed file can never be served stale, whatever its size or
# timestamp. Only validated registries are stored. A cache hit builds a fresh Registry around the shared tuples of
# frozen dataclasses, so a caller who rebinds an attribute on its copy cannot change what the next call sees.
_CACHE_SIZE = 8
_cache: OrderedDict[bytes, tuple[tuple[Clause, ...], tuple[Checklist, ...]]] = OrderedDict()
_cache_lock = _thread.allocate_lock()  # same acquire/release semantics as threading.Lock without importing threading


def _parse_registry(raw):
    data = _strict(raw.decode("utf-8"))
    return (tuple(Clause.from_json(row) for row in data["clauses"]),
            tuple(Checklist.from_json(row) for row in data.get("checklists", ())))


def _read_bytes(path):
    """The whole file, read to EOF. Plain os calls: the per-call file read is the only cost left on a cache hit."""
    fd = os.open(path, os.O_RDONLY)
    try:
        chunks = []
        while chunk := os.read(fd, 1 << 16):
            chunks.append(chunk)
    finally:
        os.close(fd)
    return b"".join(chunks)


def default_registry():
    raw = _read_bytes(REGISTRY_PATH)
    with _cache_lock:
        parsed = _cache.get(raw)
        if parsed is not None:
            _cache.move_to_end(raw)
    if parsed is None:
        registry = Registry(*_parse_registry(raw))  # raises before anything is stored
        parsed = (registry.clauses, registry.checklists)
        with _cache_lock:
            # Another thread may have stored the same bytes while this one parsed. Keep that entry, refresh it as most recent.
            parsed = _cache.setdefault(raw, parsed)
            _cache.move_to_end(raw)
            while len(_cache) > _CACHE_SIZE:
                _cache.popitem(last=False)
    return Registry(*parsed)


@dataclass(frozen=True)
class Output:
    case_id: str
    status: Status
    reason: Reason | None = None
    cited_clause_ids: tuple = ()
    context_clause_ids: tuple = ()
    context_authority: tuple = ()
    temporal_scope: str = "none"
    qualifiers: tuple = ()
    unsupported_fields: tuple = ()
    unevaluated_fields: tuple = ()
    explanation: str = ""
    observation_sensitivity: dict | None = None

    @property
    def polarity(self):
        return "POSITIVE" if self.status in POSITIVE else "NEGATIVE" if self.status in NEGATIVE else "ABSTAIN"

    def to_json(self):
        return {
            "case_id": self.case_id, "status": self.status.name, "polarity": self.polarity,
            "reason": self.reason.name if self.reason else None, "cited_clause_ids": list(self.cited_clause_ids),
            "context_clause_ids": list(self.context_clause_ids), "context_authority": dict(self.context_authority),
            "temporal_scope": self.temporal_scope, "qualifiers": list(self.qualifiers),
            "unsupported_fields": list(self.unsupported_fields), "unevaluated_fields": list(self.unevaluated_fields),
            "explanation": self.explanation, "observation_sensitivity": self.observation_sensitivity,
        }


def _after_date(term, when):
    """True only when the whole term is certainly later than the date; terms carry no calendar dates here."""
    return term.year > when.year


def _stamp(clause, fact):
    notes = []
    if clause.publication_date is None:
        notes.append("PUBLICATION_DATE_UNKNOWN")
    if clause.tense is Tense.PRESENT_TENSE:
        notes.append("PRESENT_TENSE_SOURCE")
    return notes


class _ControlUnavailable(Exception):
    def __init__(self, qualifiers, reason=Reason.INSUFFICIENT_EVIDENCE, text=""):
        self.qualifiers, self.reason, self.text = qualifiers, reason, text


class _Conflict(Exception):
    def __init__(self, role, clauses):
        self.role, self.clauses = role, clauses


class _Run:
    def __init__(self, fact, registry, *, exact_evidence=False):
        self.fact, self.registry = fact, registry
        self.exact_evidence = exact_evidence
        self.authority_established = False
        self.unevaluated = tuple(sorted(name for name, _ in fact.unmodeled_facts))

    def out(self, status, reason=None, cited=(), context=(), temporal="none", qualifiers=(), unsupported=(), text=""):
        # One entry per clause, never a controlling clause, whatever the caller assembled.
        context = list({c.clause_id: c for c in context if c.clause_id not in cited}.values())
        qualifiers = tuple(qualifiers)
        by_id = {c.clause_id: c for c in self.registry.clauses}
        cutoff = self.fact.effective_cutoff
        # The clause's own snapshot date, not the fact's, decides. Controlling and context clauses are labeled apart.
        qualifiers += tuple(f"CONTROLLING_SNAPSHOT_AFTER_CUTOFF:{i}" for i in sorted(cited)
                            if i in by_id and by_id[i].source_observed_date > cutoff
                            and self.registry.verified_artifact(by_id[i], cutoff) is None)
        qualifiers += tuple(f"CONTEXT_SNAPSHOT_AFTER_CUTOFF:{c.clause_id}" for c in sorted(context, key=lambda c: c.clause_id)
                            if c.source_observed_date > cutoff)
        if self.fact.effective_cutoff < self.fact.evaluation_date:
            qualifiers += ("EVIDENCE_CUTOFF_BEFORE_EVALUATION_DATE",)
        return Output(
            self.fact.case_id, status, reason, tuple(sorted(cited)), tuple(sorted(c.clause_id for c in context)),
            tuple(sorted((c.clause_id, c.event_kind.name) for c in context)), temporal, tuple(dict.fromkeys(qualifiers)),
            tuple(unsupported), self.unevaluated, text)

    def abstain(self, reason, qualifiers=(), unsupported=(), context=(), text=""):
        return self.out(Status.ABSTAIN, reason, qualifiers=qualifiers, unsupported=unsupported, context=context, text=text)

    def applicability_failure(self, reason, qualifiers=(), **details):
        self.authority_established = False
        if self.exact_evidence:
            qualifiers += ("EXACT_REQUIRED_CONTROL_UNAVAILABLE:CASE_APPLICABILITY",)
        return self.abstain(reason, qualifiers, **details)

    def clause(self, role):
        return self.controls(role)[0]

    def controls(self, *roles):
        """Check every required role before choosing a clause or reporting a conflict."""
        checks = []
        for role in roles:
            visible, exclusions, missing = self.registry._evidence(self.fact, role, require_exact=self.exact_evidence)
            applicable = [clause for clause in visible if self.registry._potentially_applies(clause, self.fact)]
            checks.append((role, visible, applicable, exclusions or ("SOURCE_MISSING:" + role,), missing))
        incomplete = [(role, visible, exclusions, missing)
                      for role, visible, applicable, exclusions, missing in checks if missing or not applicable]
        if self.exact_evidence and incomplete:
            notes = []
            for role, visible, exclusions, missing in incomplete:
                if missing:
                    notes.extend(missing)
                else:
                    notes.append(f"EXACT_REQUIRED_CONTROL_UNAVAILABLE:{role}")
                    if not visible:
                        notes.extend(exclusions)
            if len(incomplete) == 1:
                _, visible, _, missing = incomplete[0]
                if len(visible) == 1 and not missing:
                    raise self._inapplicable(visible[0], tuple(notes))
            raise _ControlUnavailable(notes, text="Required controlling wording is unavailable at the evidence cutoff.")
        candidates = {role: applicable for role, _, applicable, _, _ in checks}
        self._require_term_scope(candidates)
        if not incomplete:
            problem = self._checklist_problem(candidates)
            if problem is None:
                self.authority_established = True
            elif self.exact_evidence:
                raise problem

        selected = []
        for role, visible, applicable, exclusions, _ in checks:
            if len(applicable) > 1:
                raise _Conflict(role, applicable)
            if applicable:
                selected.append((applicable[0], ()))
            elif len(visible) == 1:
                raise self._inapplicable(visible[0])
            else:
                selected.append((None, ("NO_APPLICABLE_CONTROL:" + role,) if visible else exclusions))
        return selected

    def _require_term_scope(self, candidates):
        for role, clauses in candidates.items():
            for clause in clauses:
                problem = self._unproven_term(clause)
                if problem is None:
                    continue
                if self.exact_evidence:
                    qualifiers = (f"EXACT_REQUIRED_CONTROL_UNAVAILABLE:{role}",
                                  f"TERM_SCOPE_NOT_ESTABLISHED:{clause.clause_id}")
                    raise _ControlUnavailable(qualifiers + problem.qualifiers, problem.reason, problem.text)
                raise problem

    def _checklist_problem(self, candidates):
        proven = {role: {clause.clause_id for clause in clauses} for role, clauses in candidates.items()}
        if self.fact.question is Question.REQUIRED_COURSE_CHECKLIST and "UF_COURSE_LIST" in proven:
            checklist = self.registry.checklist(self.fact.scope, self.fact.subject)
            if (checklist is None or checklist.course_list_clause_id not in proven["UF_COURSE_LIST"]
                    or checklist.term_clause_id not in proven["UF_PHY2_TERM_RULE"]):
                return _ControlUnavailable(("EXACT_REQUIRED_CONTROL_UNAVAILABLE:CHECKLIST", "CHECKLIST_NOT_REGISTERED"),
                                           text="No reviewed checklist is bound to the applicable controlling clauses.")
        return None

    def _unproven_term(self, clause):
        required_kind = {"UF_PHY2_TERM_RULE": TermKind.APPLICATION, "PARTNER_TERM": TermKind.ENTRY}.get(clause.role)
        if required_kind is not None and (clause.term_kind is not required_kind or clause.from_term is None):
            return _ControlUnavailable(("RULE_TERM_NOT_ESTABLISHED",))
        if clause.term_kind is TermKind.UNKNOWN or (clause.from_term is not None and clause.term_kind is None):
            return _ControlUnavailable(("RULE_TERM_NOT_ESTABLISHED",))
        if clause.term_kind is not None and self.fact.term_kind is TermKind.UNKNOWN:
            if clause.role == "UF_COURSE_LIST":
                return _ControlUnavailable(("COURSE_LIST_TERM_KIND_MISMATCH",), Reason.TERM_KIND_MISMATCH)
            return _ControlUnavailable((f"RULE_KEYED_TO_{clause.term_kind.name}_TERM",), Reason.TERM_KIND_MISMATCH,
                                       "The rule is keyed to a different kind of term; the kind is not inferred.")
        if clause.from_term is not None and self.fact.target_term is None:
            return _ControlUnavailable(("TARGET_TERM_MISSING",))
        return None

    def _inapplicable(self, clause, qualifiers=()):
        role = clause.role
        reason = self.registry._term_limit(clause, self.fact)
        if reason is None:
            return _ControlUnavailable(qualifiers + ("OBSERVATION_DATE_MISMATCH",),
                                       text="A present-tense page supports only the date it was observed.")
        if role == "PARTNER_TERM" or (role == "UF_PHY2_TERM_RULE" and clause.term_kind is not TermKind.APPLICATION):
            return _ControlUnavailable(qualifiers + ("RULE_TERM_NOT_ESTABLISHED",))
        if reason is Reason.TERM_KIND_MISMATCH:
            if role == "UF_COURSE_LIST":
                return _ControlUnavailable(qualifiers + ("COURSE_LIST_TERM_KIND_MISMATCH",), reason)
            return _ControlUnavailable(qualifiers + (f"RULE_KEYED_TO_{clause.term_kind.name}_TERM",), reason,
                                       "The rule is keyed to a different kind of term; the kind is not inferred.")
        if reason is Reason.UNKNOWN_VERSION:
            if role == "UF_COURSE_LIST":
                return _ControlUnavailable(qualifiers + ("BEFORE_COURSE_LIST_FIRST_TERM",), reason)
            return _ControlUnavailable(qualifiers + (f"BEFORE_{clause.from_term.label().replace(' ', '_').upper()}",),
                                       reason, "The modeled rule starts at a later term; earlier terms are outside this slice.")
        if role == "UF_COURSE_LIST":
            return _ControlUnavailable(qualifiers + ("COURSE_LIST_NOT_STATED_ONWARD",), reason)
        text = "The rule is not stated to continue past its first term."
        if _after_date(self.fact.target_term, self.fact.reference_date):
            text = "The rule is not stated to continue past its first term and the target term follows the observation."
        return _ControlUnavailable(qualifiers + ("RULE_NOT_STATED_ONWARD",), reason, text)

    def context(self):
        return [c for role in CONTEXT_ROLES for c in self.registry.visible(self.fact, role)[0]]

    def unsupported_question(self):
        names = (f"question:{self.fact.question.name}",) + self.unevaluated
        return self.applicability_failure(Reason.UNSUPPORTED_INPUT, unsupported=names,
                                          text="The question or its required facts are outside this evaluator's modeled input.")


def course_completion(statuses):
    """Combine required components using complete, missing and indeterminate evidence."""
    evidence = {CourseStatus.COMPLETE: True, CourseStatus.MISSING: False}
    return evidence_all([evidence.get(status) for status in statuses])


def _restricted_major(run):
    fact = run.fact
    if fact.modality is Modality.ONLINE:
        redirect, notes = run.clause("MODALITY_REDIRECT")
        if redirect is None:
            return run.abstain(Reason.INSUFFICIENT_EVIDENCE, notes, text="Online modality is stated but its redirect clause is not visible.")
        return run.out(Status.ABSTAIN, Reason.OUT_OF_SCOPE, cited=(redirect.clause_id,), temporal="term_rule",
                       qualifiers=_stamp(redirect, fact), text="The residential rule does not establish online criteria.")
    if fact.modality is not Modality.RESIDENTIAL:
        return run.applicability_failure(Reason.INSUFFICIENT_EVIDENCE, ("MODALITY_NOT_ESTABLISHED",),
                                         text="Residential modality is not established.")
    (courses, notes_a), (rule, notes_b) = run.controls("UF_COURSE_LIST", "UF_PHY2_TERM_RULE")
    if courses is None or rule is None:
        return run.abstain(Reason.INSUFFICIENT_EVIDENCE, notes_a + notes_b, text="The controlling clauses are not visible at the evaluation date.")
    if fact.target_term is None:
        return run.abstain(Reason.INSUFFICIENT_EVIDENCE, ("TARGET_TERM_MISSING",))
    cited = (courses.clause_id, rule.clause_id)
    notes = tuple(dict.fromkeys(_stamp(courses, fact) + _stamp(rule, fact)))
    if _after_date(fact.target_term, fact.reference_date):
        notes += ("FUTURE_TERM_ONWARD_RULE_AS_OBSERVED",)
    if fact.question is Question.REQUIRED_COURSE_CHECKLIST:
        return _checklist(run, courses, rule, cited, notes)
    completed = course_completion((fact.physics_ii_lecture, fact.physics_ii_lab))
    if completed is False:
        return run.out(Status.NOT_MET, cited=cited, temporal="application_term_rule", qualifiers=("APPLICATION_TERM_RULE",) + notes,
                       text="A required Physics II lecture or lab is missing; this is decisive without the unmodeled criteria.")
    if completed is None:
        return run.abstain(Reason.INSUFFICIENT_EVIDENCE, ("COMPLETION_NOT_ESTABLISHED",),
                           text="Physics II lecture and lab completion is not established.")
    if fact.question is Question.SELECTED_PHYSICS_II_LAB:
        return run.out(Status.MET, cited=cited, temporal="application_term_rule", qualifiers=("SELECTED_CHECK_ONLY", "APPLICATION_TERM_RULE") + notes,
                       text="Only the selected Physics II lecture and lab check is met.")
    return run.unsupported_question()


def _checklist(run, courses, rule, cited, notes):
    """Selected check only: the explicit required-course list. It never answers MINIMUM_CRITERIA and never reads GPA,
    credit, grade or admission facts. A requirement is met by one wholly complete alternative, ruled out when every
    listed alternative has a missing component, and open otherwise."""
    fact = run.fact
    checklist = run.registry.checklist(fact.scope, fact.subject)
    if checklist is None or (checklist.course_list_clause_id, checklist.term_clause_id) != (courses.clause_id, rule.clause_id):
        return run.abstain(Reason.INSUFFICIENT_EVIDENCE, ("CHECKLIST_NOT_REGISTERED",),
                           text="No registered checklist is bound to the visible course-list and term clauses.")
    states = {name: evidence_any([course_completion(fact.course_status(code) for code in alt) for alt in alternatives])
              for name, alternatives in checklist.requirements}
    ruled_out = [name for name, completed in states.items() if completed is False]
    # Ruled out is only decisive when the listed alternatives are known to be all of them.
    unmet = [name for name in ruled_out if name not in checklist.incomplete_alternatives]
    base = ("SELECTED_CHECK_ONLY", "COURSE_CHECKLIST_ONLY", "APPLICATION_TERM_RULE")
    if unmet:
        # Least controlling set. A shortfall in a requirement the course list settles alone needs only that clause,
        # and it is sufficient even when a term-dependent requirement is also short. Otherwise, or when the
        # checklist does not say which requirements are list-only, both clauses control.
        alone = [name for name in unmet if name in checklist.list_only_requirements]
        if alone:
            # Only the course list is controlling, so only its own notes are unprefixed. The term clause's notes and the
            # application-term gate it enforced are reported as that context clause's, never as controlling.
            rule_notes = _stamp(rule, fact) + (["FUTURE_TERM_ONWARD_RULE_AS_OBSERVED"] if "FUTURE_TERM_ONWARD_RULE_AS_OBSERVED" in notes else [])
            return run.out(Status.NOT_MET, cited=(courses.clause_id,), context=(rule,), temporal="application_term_rule",
                           qualifiers=base[:2] + tuple(f"UNMET:{name}" for name in unmet) + tuple(_stamp(courses, fact))
                           + (f"CONTEXT:{rule.clause_id}:APPLICATION_TERM_RULE",) + tuple(f"CONTEXT:{rule.clause_id}:{n}" for n in rule_notes),
                           text="Every listed alternative for at least one required course has a missing component; the course list alone settles this "
                                "negative, and the term clause is context. This is decisive for the course list only.")
        return run.out(Status.NOT_MET, cited=cited, temporal="application_term_rule",
                       qualifiers=base + tuple(f"UNMET:{name}" for name in unmet) + notes,
                       text="Every listed alternative for at least one required course has a missing component; this is decisive for the course list only.")
    if ruled_out:
        return run.abstain(Reason.INSUFFICIENT_EVIDENCE, ("ALTERNATIVES_NOT_KNOWN_COMPLETE",) + tuple(f"OPEN:{name}" for name in ruled_out),
                           text="Every listed alternative is ruled out, but the alternatives are not known to be all of them, so this is not a negative.")
    if None in states.values():
        return run.abstain(Reason.INSUFFICIENT_EVIDENCE, ("COMPLETION_NOT_ESTABLISHED",),
                           text="At least one required course has no wholly complete listed alternative and none is ruled out.")
    if not checklist.list_complete:
        return run.abstain(Reason.INSUFFICIENT_EVIDENCE, ("COURSE_LIST_NOT_KNOWN_COMPLETE",),
                           text="The registered course list is not known to be the whole list, so completing it is not a positive.")
    return run.out(Status.MET, cited=cited, temporal="application_term_rule", qualifiers=base + notes,
                   text="Every course on the explicit required-course list is complete. No GPA, grade, credit or admission result is determined.")


def _present_tense(run, role):
    clause, notes = run.clause(role)
    if clause is None:
        return None, run.abstain(Reason.INSUFFICIENT_EVIDENCE, notes, context=run.context())
    return clause, None


def _sensitivity(run):
    """What the same facts would give if asked as of the observation date. Informational only, never scored."""
    # Same guarded entry point as a direct observation-date question, so the cutoff guard cannot be bypassed.
    alt = _evaluate(replace(run.fact, question_as_of=AsOf.OBSERVATION_DATE), run.registry,
                    exact_evidence=run.exact_evidence)
    return {"scored": False, "status": alt.status.name, "reason": alt.reason.name if alt.reason else None,
            "cited_clause_ids": list(alt.cited_clause_ids), "qualifiers": list(alt.qualifiers),
            "note": "Observation-date reading of the same facts. It is not the question asked and is not scored."}


def _later_term_limit(run, sensitivity=False):
    run.authority_established = False
    fact = run.fact
    after = fact.target_term is not None and _after_date(fact.target_term, fact.reference_date)
    reason = Reason.TEMPORAL_LIMIT if after else Reason.INSUFFICIENT_EVIDENCE
    out = run.abstain(reason, ("NO_SCOPED_CLAIM_FOR_TARGET_TERM",), context=run.context(),
                      text="No documented, scoped claim validates eligibility for this term.")
    if sensitivity and fact.target_term is not None:
        out = replace(out, qualifiers=out.qualifiers + ("OBSERVATION_DATE_SCOPE_ONLY",), observation_sensitivity=_sensitivity(run))
    return out


def _award_state(fact):
    """AWARDED_BY_OBSERVATION, FUTURE or UNKNOWN, without inventing term calendar dates."""
    award = fact.award
    if award.status is AwardStatus.PLANNED:
        return "FUTURE"
    if award.status is not AwardStatus.AWARDED:
        return "UNKNOWN"
    reference = fact.reference_date
    if award.award_term is not None:
        if _after_date(award.award_term, reference):
            return "FUTURE"
        if award.award_term.year == reference.year:
            # The registry has no academic calendar to place this term relative to the cutoff.
            return "UNKNOWN"
    month = parse_month(award.award_month)
    if month is not None and month < (reference.year, reference.month):
        return "AWARDED_BY_OBSERVATION"
    return "UNKNOWN"


def _institution_partner(run):
    fact = run.fact
    limited = fact.program_access is ProgramAccess.LIMITED_ACCESS
    if fact.question is Question.LIMITED_ACCESS_ADMISSION or (fact.question is Question.CREDENTIAL_QUALIFIES and limited):
        if not limited:
            return run.applicability_failure(Reason.INSUFFICIENT_EVIDENCE, ("PROGRAM_ACCESS_NOT_ESTABLISHED",),
                                             context=run.context())
        if fact.question_as_of is AsOf.TARGET_TERM:
            return _later_term_limit(run, sensitivity=True)
        clause, blocked = _present_tense(run, "GUARANTEE_AND_PROGRAM_SCOPE")
        if blocked:
            return blocked
        return run.out(Status.NOT_IN_SCOPE_OF_ROUTE, cited=(clause.clause_id,), context=run.context(), temporal="observation_date_only",
                       qualifiers=("LIMITED_ACCESS_BOUNDARY", "PROGRAM_OUTCOME_UNKNOWN") + tuple(_stamp(clause, fact)),
                       text="The route guarantee does not establish admission to a limited-access program; the program outcome is unknown.")
    if fact.question is Question.CREDENTIAL_QUALIFIES:
        return _credential(run)
    return _partner_route(run)


def _credential(run):
    fact = run.fact
    kind = fact.award.kind
    if fact.question_as_of is not AsOf.OBSERVATION_DATE:
        return _later_term_limit(run, sensitivity=True)
    if kind in (AwardKind.AS_ARTICULATED, AwardKind.AS_OTHER):
        clause, blocked = _present_tense(run, "AS_NONE")
        if blocked:
            return blocked
        notes = ["FUTURE_AWARD_CLAIM"] if _award_state(fact) == "FUTURE" or (
            fact.award.award_term is not None and _after_date(fact.award.award_term, fact.reference_date)) else []
        return run.out(Status.CREDENTIAL_OUTSIDE_ROUTE, cited=(clause.clause_id,), context=run.context(), temporal="observation_date_only",
                       qualifiers=tuple(notes) + tuple(_stamp(clause, fact)),
                       text="As of the observation date no IRSC A.S. program qualifies. Nothing is said about a later award or application.")
    if kind is AwardKind.AA:
        state = _award_state(fact)
        if state == "FUTURE":
            return run.abstain(Reason.TEMPORAL_LIMIT, ("FUTURE_AWARD_CLAIM",), context=run.context(),
                               text="A credential not yet awarded cannot qualify at the observation date.")
        if state != "AWARDED_BY_OBSERVATION":
            return run.abstain(Reason.INSUFFICIENT_EVIDENCE, ("AWARD_NOT_ESTABLISHED",), context=run.context())
        clause, blocked = _present_tense(run, "GUARANTEE_AND_PROGRAM_SCOPE")
        if blocked:
            return blocked
        return run.out(Status.ROUTE_DOCUMENTED, cited=(clause.clause_id,), context=run.context(), temporal="observation_date_only",
                       qualifiers=("LIMITED_ACCESS_BOUNDARY", "CONSISTENT_WITH_UNIVERSITY_POLICY") + tuple(_stamp(clause, fact)),
                       text="The A.A. falls within the stated route scope as of the observation date. This is not admission.")
    return run.applicability_failure(Reason.INSUFFICIENT_EVIDENCE, ("CREDENTIAL_NOT_ESTABLISHED",), context=run.context())


def _partner_route(run):
    fact = run.fact
    if fact.term_kind is not TermKind.ENTRY:
        return run.applicability_failure(Reason.TERM_KIND_MISMATCH, ("RULE_KEYED_TO_ENTRY_TERM",),
                                         context=run.context(), text="The partner term is an entry term; the kind of the supplied term is not inferred.")
    if fact.target_term is None:
        return run.applicability_failure(Reason.INSUFFICIENT_EVIDENCE, ("TARGET_TERM_MISSING",), context=run.context())
    partner, notes = run.clause("PARTNER_TERM")
    if partner is None:
        return run.abstain(Reason.INSUFFICIENT_EVIDENCE, notes, context=run.context(),
                           text="No visible partner-term statement; proposals and recommendations do not establish one.")
    if fact.target_term < partner.from_term:
        return run.out(Status.PRELAUNCH_NOT_AVAILABLE, cited=(partner.clause_id,), context=run.context(),
                       temporal="entry_term_before_partner_term",
                       qualifiers=("RETROSPECTIVE_PARTNER_STATEMENT", "NO_EXACT_EFFECTIVE_DATE") + tuple(_stamp(partner, fact)),
                       text="The issuer states the partner term; earlier entry terms were not partner terms. No effective date is asserted.")
    if fact.target_term == partner.from_term:
        return run.abstain(Reason.INSUFFICIENT_EVIDENCE, ("ACTIVATION_DATE_UNKNOWN",), context=run.context(),
                           text="Activation inside the partner term is not documented.")
    return _later_term_limit(run)


def evaluate(fact, registry=None):
    """Evaluate typed facts with historical compatibility and label later controlling snapshots."""
    return _evaluate(fact, default_registry() if registry is None else registry, exact_evidence=False)


def evaluate_exact(fact, registry):
    """Evaluate typed facts using only controlling wording authenticated by the cutoff."""
    return _evaluate(fact, registry, exact_evidence=True)


def _evaluate(fact, registry, *, exact_evidence):
    run = _Run(fact, registry, exact_evidence=exact_evidence)
    if fact.scope not in SUPPORTED_QUESTIONS or not run.registry.knows(fact.scope, fact.subject):
        return run.abstain(Reason.OUT_OF_SCOPE, ("SCOPE_OR_SUBJECT_NOT_MODELED",), text="No modeled rule covers this scope and subject.")
    if fact.question_as_of is AsOf.OBSERVATION_DATE and fact.observation_date > fact.effective_cutoff:
        return run.abstain(Reason.TEMPORAL_LIMIT, ("OBSERVATION_AFTER_EVIDENCE_CUTOFF",),
                           text="The snapshot was recorded after the effective evidence cutoff, so it cannot answer an observation-date question.")
    if fact.question not in SUPPORTED_QUESTIONS[fact.scope]:
        return run.unsupported_question()
    try:
        result = _restricted_major(run) if fact.scope is Scope.RESTRICTED_MAJOR else _institution_partner(run)
    except _ControlUnavailable as unavailable:
        context = run.context() if fact.scope is Scope.INSTITUTION_PARTNER else ()
        return run.abstain(unavailable.reason, unavailable.qualifiers, context=context, text=unavailable.text)
    except _Conflict as conflict:
        result = run.abstain(Reason.SOURCE_CONFLICT, (f"DUPLICATE_VISIBLE_CLAUSES:{conflict.role}",),
                             context=run.context() + conflict.clauses,
                             text="More than one visible clause carries the same role; none is chosen silently.")
    return _apply_rescission(run, result) if run.authority_established else result


def _apply_rescission(run, result):
    rescissions, _, missing = run.registry._evidence(run.fact, "RESCISSION", require_exact=run.exact_evidence,
                                                   rescission_gate=True)
    if missing:
        return run.abstain(Reason.INSUFFICIENT_EVIDENCE, missing, context=run.context() + rescissions,
                           text="An applicable rescission lacks verified wording at the evidence cutoff.")
    if not rescissions:
        return result
    unproven = tuple(f"TERM_SCOPE_NOT_ESTABLISHED:{clause.clause_id}"
                     for clause in rescissions if run._unproven_term(clause) is not None)
    if unproven:
        return run.applicability_failure(Reason.INSUFFICIENT_EVIDENCE, ("RESCISSION_TERM_SCOPE_NOT_ESTABLISHED",) + unproven,
                                         context=run.context(), text="The rescission's term scope cannot be established.")
    return run.abstain(Reason.SOURCE_CONFLICT, ("VISIBLE_RESCISSION",), context=run.context() + rescissions,
                       text="A visible rescission conflicts with the claims; none is inferred when absent.")
