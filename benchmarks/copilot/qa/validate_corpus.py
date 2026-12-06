"""Validate the frozen public QA inputs without reading scoring labels."""

from datetime import date
import hashlib
import json
from pathlib import Path
from posixpath import normpath
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
LINEAGE = {
    'published_faq_paraphrase',
    'official_policy_derived',
    'official_evidence_boundary_probe',
}
CORPUS_FILES = {'questions.jsonl', 'sources.jsonl', 'evidence.jsonl'}
TERM = re.compile(r'(fall|spring|summer)-[1-9][0-9]{3}')
PUBLISHERS = {'UF': 'ufl', 'UCF': 'ucf', 'FSU': 'fsu', 'USF': 'usf'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decode_records(raw, name, *, decoder=json.loads):
    rows = [decoder(line) for line in raw.splitlines()]
    indexed = {row['id']: row for row in rows}
    require(rows and len(rows) == len(indexed), f'Duplicate or missing IDs in {name}')
    require(all(isinstance(key, str) and key for key in indexed), f'Invalid ID in {name}')
    return indexed


def records(path):
    return decode_records(path.read_bytes(), path.name)


def validate_manifest(root, manifest):
    frozen_on = manifest['frozen_on']
    require(date.fromisoformat(frozen_on).isoformat() == frozen_on, 'Invalid frozen observation date')
    require(set(manifest['sha256']) == CORPUS_FILES, 'Unexpected corpus files in manifest')
    for name, expected in manifest['sha256'].items():
        actual = hashlib.sha256((root / name).read_bytes()).hexdigest()
        require(actual == expected, f'Frozen file changed: {name}')


def source_artifact(source):
    url = urlsplit(source['url'])
    host = url.hostname or ''
    institution = PUBLISHERS[source['institution']]
    require(all((url.scheme == 'https', host.endswith(f'.{institution}.edu'),
                 url.username is None, url.password is None, not url.query, url.port in (None, 443))),
            f'Invalid first-party source URL: {source["id"]}')
    # A fragment points to a section within the same publisher artifact.
    return host.removeprefix('www.'), normpath(unquote(url.path or '/'))


def validate_sources(sources, frozen_on):
    artifacts = set()
    for source in sources.values():
        artifact = source_artifact(source)
        require(artifact not in artifacts, f'Duplicate source artifact: {source["id"]}')
        artifacts.add(artifact)
        require(source['observed_on'] == frozen_on, f'Unfrozen source: {source["id"]}')


def valid_term(term):
    return term is None or (isinstance(term, str) and TERM.fullmatch(term) is not None)


def validate_clauses(clauses, sources):
    for clause in clauses.values():
        source = sources[clause['source_id']]
        for field in ('url', 'institution', 'observed_on', 'source_group'):
            require(clause[field] == source[field], f'Evidence provenance mismatch: {clause["id"]} {field}')
        require(clause['id'].startswith(source['id'] + ':'), f'Invalid evidence ID: {clause["id"]}')
        require(clause['locator'] and clause['text'], f'Empty evidence clause: {clause["id"]}')
        require(valid_term(clause['target_term']), f'Invalid evidence target term: {clause["id"]}')
    require({clause['source_id'] for clause in clauses.values()} == set(sources), 'Source without evidence')


def validate_question_lineage(item, source, groups):
    require(item['institution'] == source['institution'], f'Question provenance mismatch: {item["id"]}')
    require(item['observed_on'] == source['observed_on'], f'Question observation mismatch: {item["id"]}')
    require(source['source_group'] in item['source_groups'] and set(item['source_groups']) <= groups,
            f'Invalid question source groups: {item["id"]}')
    require(item['lineage'] in LINEAGE and item['question_locator'] and item['family'],
            f'Missing lineage for question: {item["id"]}')


def validate_questions(questions, sources):
    normalized = set()
    groups = {source['source_group'] for source in sources.values()}
    for item in questions.values():
        validate_question_lineage(item, sources[item['question_source_id']], groups)
        term = item['target_term']
        year = item['target_year']
        require(year is None or type(year) is int, f'Invalid target year: {item["id"]}')
        require(valid_term(term), f'Invalid question target term: {item["id"]}')
        if term is not None:
            require(str(year) == term[-4:], f'Target evidence date mismatch: {item["id"]}')
        key = ' '.join(re.findall(r'\w+', item['question'].casefold()))
        require(key and key not in normalized, f'Empty or repeated question: {item["id"]}')
        normalized.add(key)


def source_groups(rows):
    return {group for row in rows for group in row['source_groups']}


def families(rows):
    return {row['family'] for row in rows}


def validate_partition(split, buckets, questions):
    combined = [item for bucket in buckets for item in split[bucket]]
    require(len(combined) == len(set(combined)), 'Split assigns a question more than once')
    require(set(combined) == set(questions), 'Split must account for every question')
    development = [questions[item] for item in split['development']]
    holdout = [questions[item] for item in split['holdout']]
    require(development and holdout, 'Both development and holdout must be nonempty')
    require(not source_groups(development) & source_groups(holdout), 'Source group leakage across split')
    require(not families(development) & families(holdout), 'Family leakage across split')
    return development, holdout


def validate_embargo(embargoed, holdout, cutoff):
    held_groups = source_groups(holdout)
    held_families = families(holdout)
    for row in embargoed:
        require(row['target_year'] is not None and row['target_year'] < cutoff
                and (set(row['source_groups']) & held_groups or row['family'] in held_families),
                f'Unjustified year embargo: {row["id"]}')


def validate_year_split(year, questions):
    development, holdout = validate_partition(year, ('development', 'holdout', 'embargoed', 'undated'), questions)
    cutoff = year['first_holdout_year']
    require(all(row['target_year'] is not None and row['target_year'] < cutoff for row in development),
            'Invalid development year')
    require(all(row['target_year'] is not None and row['target_year'] >= cutoff for row in holdout),
            'Invalid holdout year')
    require(all(questions[item]['target_year'] is None for item in year['undated']), 'Dated question excluded as undated')
    validate_embargo([questions[item] for item in year['embargoed']], holdout, cutoff)


def validate_indexed(manifest, sources, questions, clauses):
    validate_sources(sources, manifest['frozen_on'])
    validate_clauses(clauses, sources)
    validate_questions(questions, sources)
    validate_partition(manifest['source_family'], ('development', 'holdout'), questions)
    validate_year_split(manifest['year'], questions)


def validate(root):
    manifest = json.loads((root / 'split_manifest.json').read_text(encoding='utf-8'))
    validate_manifest(root, manifest)
    sources = records(root / 'sources.jsonl')
    questions = records(root / 'questions.jsonl')
    clauses = records(root / 'evidence.jsonl')
    validate_indexed(manifest, sources, questions, clauses)
    print(f'Validated {len(questions)} questions, {len(sources)} sources, {len(clauses)} evidence clauses')


if __name__ == '__main__':
    validate(ROOT)
