const assert = require('node:assert/strict');
const { test } = require('node:test');

require('../showcase/copilot/audit-engine.js');
const { audit, supportedRoutes, suggestCourses } = globalThis.transferAudit;

// Small synthetic rows exercise the engine's evidence boundaries.
const decision = {
  origin: 'Sending College',
  destination: 'Receiving University',
  courses: ['ABC 1234'],
  target: 'ABC 4567',
  status: 'equivalent',
  source_url: 'https://receiving.example.edu/lookup?course=ABC1234',
  observed_on: '2026-12-10',
  effective_from: null,
  effective_to: null,
  source_credits: null,
  target_credits: null,
};
const query = {
  origin: decision.origin,
  destination: decision.destination,
  asOf: '2026-12-11',
  courses: [{ code: 'abc 1234', status: 'completed' }],
};
const packet = (mappings, requirements = []) => ({ schema: 1, mappings, requirements });

test('requires official evidence for the requested scope and preserves its exact URL', () => {
  const data = packet([decision]);
  assert.deepEqual(supportedRoutes(data), [{ origin: query.origin, destination: query.destination, programs: [] }]);
  assert.deepEqual(suggestCourses(data, { ...query, prefix: 'abc 1' }), ['ABC1234']);

  const [matched] = audit(data, query).rows;
  assert.equal(matched.kind, 'equivalent');
  assert.equal(matched.timeScope, 'observed');
  assert.equal(matched.evidence[0].source_url, decision.source_url);
  assert.equal(audit(data, { ...query, destination: 'Other University' }).rows[0].kind, 'no_evidence');

  const [unversioned] = audit(data, { ...query, term: 'Spring 2027' }).rows;
  assert.equal(unversioned.kind, 'no_evidence');
  assert.equal(unversioned.reason, 'unsupported_term');
  const [unobserved] = audit(data, { ...query, asOf: '2026-12-09' }).rows;
  assert.equal(unobserved.reason, 'not_observed_at_cutoff');
  assert.deepEqual(unobserved.evidence, []);

  const explicitTerm = packet([{ ...decision, terms: ['Spring 2027'] }]);
  assert.equal(audit(explicitTerm, { ...query, term: 'Spring 2027' }).rows[0].timeScope, 'term');
  assert.equal(audit(explicitTerm, { ...query, term: 'Fall 2027' }).rows[0].kind, 'no_evidence');
});

test('checks the full declared term interval and the source observation cutoff', () => {
  const record = { ...decision, effective_from: '2027-01-10', effective_to: '2027-05-20' };
  const data = packet([record]);
  const term = { start: '2027-01-10', end: '2027-05-20' };
  assert.equal(audit(data, query).rows[0].reason, 'outside_effective_dates');
  const [matched] = audit(data, { ...query, term }).rows;
  assert.equal(matched.kind, 'equivalent');
  assert.equal(matched.evidence[0].effective_to, term.end);
  const overrun = { ...term, end: '2027-05-21' };
  assert.equal(audit(data, { ...query, term: overrun }).rows[0].reason, 'unsupported_term');
  assert.equal(audit(data, { ...query, term, asOf: '2026-12-09' }).rows[0].reason, 'not_observed_at_cutoff');
});

test('distinguishes explicit negatives, conflicting published decisions, and invalid receipts', () => {
  const negative = { ...decision, target: null, status: 'no_equivalent' };
  assert.equal(audit(packet([negative]), query).rows[0].kind, 'no_equivalent');
  assert.equal(audit(packet([negative, decision]), query).rows[0].kind, 'conflicting_evidence');
  const invalid = { ...decision, source_url: 'https://fake.edu@receiving.example.edu/lookup' };
  assert.equal(audit(packet([invalid]), query).rows[0].kind, 'no_evidence');
  assert.equal(audit(packet([{ ...negative, status: 'unlisted' }]), query).rows[0].kind, 'no_evidence');
});

test('keeps catalog hours and documented program progress tied to their own evidence', () => {
  const program = 'Business';
  const source = { source_url: 'https://receiving.example.edu/catalog', observed_on: decision.observed_on };
  const policy = {
    ...source,
    destination: decision.destination,
    program,
    courses: [{ ...source, code: 'ABC4566', alternatives: [decision.target] }, { ...source, code: 'ABC5678' }],
  };
  const data = packet([{
    ...decision,
    program,
    source_credits: 3,
    target_credits: 4,
    credit_sources: [source],
  }], [policy]);
  const inProgress = { ...query, program, courses: [{ code: 'ABC1234', status: 'in_progress' }] };
  const result = audit(data, inProgress);
  assert.deepEqual(result.rows[0].hours, { source: 3, target: 4, difference: 1, evidence: [source] });
  const lookupOnly = packet([{ ...decision, source_credits: 3, target_credits: 4 }]);
  assert.equal(audit(lookupOnly, query).rows[0].hours, null);
  assert.deepEqual(result.requirements.map(({ status }) => status), ['in_progress', 'missing']);
  assert.deepEqual(result.requirements[0].alternatives, ['ABC4567']);
  assert.equal(audit(data, { ...query, program }).requirements[0].status, 'completed');
  assert.equal(audit(data, { ...query, program: 'Chemistry' }).rows[0].kind, 'no_evidence');
  assert.deepEqual(supportedRoutes(data)[0].programs, [program]);
});

const warrington = 'https://warrington.ufl.edu/current-students/undergraduate/advising/course-equivalencies/#equivalent-universal-tracking-courses';
const ufBusiness = {
  destination: 'University of Florida',
  program: 'Business prerequisites',
  asOf: '2026-12-11',
};
const completed = (code) => ({ code, status: 'completed' });
const realData = () => {
  require('../showcase/copilot/audit-data.js');
  return globalThis.transferAuditData;
};

test('applies the published Broward pair only when both accounting courses are complete', () => {
  const data = realData();
  const broward = { ...ufBusiness, origin: 'Broward College' };
  const one = [completed('ACG 2001')];
  const pair = [...one, completed('ACG 2011')];
  const getRow = (courses, term) => audit(data, { ...broward, courses, term }).rows
    .find((candidate) => candidate.codes.join(',') === 'ACG2001,ACG2011');
  const incomplete = getRow(one);
  assert.equal(incomplete.kind, 'partial_bundle');
  assert.deepEqual(incomplete.missing, ['ACG2011']);
  const courseworkUnderway = getRow([...one, { code: 'ACG2011', status: 'in_progress' }]);
  assert.equal(courseworkUnderway.kind, 'partial_bundle');
  assert.deepEqual(courseworkUnderway.inProgress, ['ACG2011']);
  const match = getRow(pair);
  assert.equal(match.kind, 'equivalent');
  assert.equal(match.target, 'ACG2021');
  assert.equal(match.timeScope, 'observed');
  assert.equal(match.evidence[0].source_url, warrington);
  assert.equal(getRow(pair, 'Spring 2027').reason, 'unsupported_term');
});

test('reports the FSCJ and UF course credit hours as a sourced catalog comparison', () => {
  const result = audit(realData(), {
    ...ufBusiness,
    origin: 'Florida State College at Jacksonville',
    courses: [completed('ACG 2021')],
  });
  const [match] = result.rows;
  assert.equal(match.target, 'ACG2021');
  assert.equal(match.kind, 'equivalent');
  assert.equal(match.evidence[0].source_url, warrington);
  assert.deepEqual([match.hours.source, match.hours.target, match.hours.difference], [3, 4, 1]);
  assert.deepEqual(new Set(match.hours.evidence.map(({ source_url }) => source_url)), new Set([
    'https://catalog.fscj.edu/courses/1000961',
    'https://catalog.ufl.edu/UGRD/courses/accounting/',
  ]));
  assert.equal(result.requirements.find(({ code }) => code === 'ACG2021').status, 'completed');
  assert.equal(result.requirements.find(({ code }) => code === 'ECO2013').status, 'missing');
  assert.deepEqual(result.requirements.find(({ code }) => code === 'MAC2233').alternatives, ['MAC2311']);
});

test('distinguishes a published USF negative from an unlisted course', () => {
  const data = realData();
  const result = audit(data, {
    origin: 'Miami Dade College',
    destination: 'University of South Florida',
    asOf: '2026-12-11',
    courses: [completed('ACG1003'), completed('ZZZ9999')],
  });
  const published = result.rows.find((row) => row.codes.includes('ACG1003'));
  assert.equal(published.kind, 'no_equivalent');
  assert.equal(published.evidence[0].source_url, 'https://main.d15lv3xo04q0ui.amplifyapp.com/search');
  assert.equal(String(published.evidence[0].source_record), '1235730');
  const unlisted = result.rows.find((row) => row.codes.includes('ZZZ9999'));
  assert.equal(unlisted.kind, 'no_evidence');
  assert.deepEqual(unlisted.evidence, []);
});

test('retains the existing official UF Physics II application-term and lab rule', () => {
  require('../showcase/copilot/data.js');
  const rows = globalThis.transferPilot.physics_check;
  const lookup = (lab) => rows.find((row) => row.lecture === 'COMPLETE' && row.lab === lab);
  assert.equal(lookup('COMPLETE').decision, 'MET');
  assert.equal(lookup('MISSING').decision, 'NOT_MET');
  assert.equal(lookup('UNKNOWN').reason, 'INSUFFICIENT_EVIDENCE');
  assert.deepEqual(lookup('MISSING').citations.map((citation) => citation.clause_id), [
    'UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE',
    'UF-CLAS-CS-PREREQ-AND-LAB',
  ]);
  assert.ok(lookup('MISSING').citations.every((citation) => (
    citation.source_url === 'https://www.advising.ufl.edu/clas-transfer-center/prospective-students/'
  )));
});

test('shows uncertainty when a listed Broward calculus alternative has no verified mapping', () => {
  const result = audit(realData(), {
    ...ufBusiness,
    origin: 'Broward College',
    courses: [completed('MAC 2311')],
  });
  assert.equal(result.rows[0].kind, 'no_evidence');
  const calculus = result.requirements.find(({ code }) => code === 'MAC2233');
  assert.deepEqual(calculus.alternatives, ['MAC2311']);
  assert.equal(calculus.status, 'no_evidence');
});
