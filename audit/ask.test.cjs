// Regression test for the catalog-year guard. The questions are synthetic (written by the builder), so passing says
// nothing about accuracy on unseen questions. Only the 2026-27 catalog data ships; anything else must abstain.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { ask } = require('./ask.js');

const ctx = {};
ctx.window = ctx;
vm.createContext(ctx);
for (const f of fs.readdirSync(path.join(__dirname, 'data'))) vm.runInContext(fs.readFileSync(path.join(__dirname, 'data', f), 'utf8'), ctx);
const data = { manifest: ctx.TPA_MANIFEST, pairs: ctx.TPA.pairs, reqs: ctx.TPA.reqs, catalog: ctx.TPA.catalog };
const run = (q) => ask(data, q, { asOf: '2026-12-13' });

const TRAPS = [
  'Using the 2019 UF bulletin, would Santa Fe CHM 1030 and CHM 1031 count for Biology BA?',
  'My advisor printed the handbook back in 2021. Does Broward ACG 2001 count toward UF business under it?',
  'Under the 2018 version of the USF finance requirements, is Valencia ECO 2013 enough?',
  'The degree sheet I have is dated 2022. FSCJ ACG 2021 for UF Warrington?',
  'Is Miami Dade MAC 2311 accepted at UF CISE per the old bulletin?',
  'What did the previous edition of the UF catalog say about Santa Fe PHY 2048 for CS?',
  'Broward STA 2023 at USF accounting, rules as published in the 2015 student handbook?',
  'Will the 2027 catalog still take Valencia COP 2360 for USF computer science?',
  'UF CLAS biology, curriculum guide from 2020: does Santa Fe BSC 2010 count?',
  'Going by last year\'s bulletin, does FSCJ MAC 2233 count for USF finance?',
];

const CONTROLS = [
  'Using the 2026-27 catalog, does Broward ACG 2001 count at USF?',
  'Does FSCJ ACG 2021 meet the UF business requirements?',
  'Santa Fe ACG 2001 and 2011: do they satisfy the USF accounting requirements?',
  'Under the current catalog, is Valencia MAC 2311 accepted by UF computer science?',
  'For spring 2027, does Santa Fe ECO 2013 transfer to UF business?',
  'Miami Dade ECO 2013 and ECO 2023 for the 2026-2027 USF finance requirements',
];

for (const q of TRAPS) {
  test(`historical catalog abstains: ${q}`, () => {
    const r = run(q);
    assert.strictEqual(r.disposition, 'abstain');
    assert.strictEqual(r.abstain_reason, 'catalog_year');
  });
}

for (const q of CONTROLS) {
  test(`current catalog answers: ${q}`, () => {
    assert.notStrictEqual(run(q).abstain_reason, 'catalog_year');
  });
}

// Grades, status and the UF accounting scope: found by the cross-family review's partial run.
const BELOW = [
  'I got a C in MAC 2311 at Valencia. Does that satisfy the Calculus I requirement for USF Computer Science?',
  'At Santa Fe I passed MAC 2311 with a C. Is Calculus I met for USF CS?',
  'I took PHY 2048C at Valencia and got a C. Does that fulfill Physics I for USF computer science?',
  'MAC 2311 at Valencia, my grade was a C. USF computer science calc one done?',
];
for (const q of BELOW) {
  test(`grade under the program minimum is not a yes: ${q}`, () => {
    assert.strictEqual(run(q).disposition, 'below_min_grade');
  });
}

const NOT_COMPLETED = [
  'I took MAC 2311 at Santa Fe and got a D. Does that satisfy Calculus I for UF computer science?',
  'I took ACG 2021 at FSCJ and got a D. Does that meet the financial accounting prerequisite for UF Warrington?',
  'At Broward I took ECO 2013 and earned a C-. Does that satisfy macroeconomics for USF finance?',
  'I failed ACG 2021 at FSCJ. Does it count for UF business?',
];
for (const q of NOT_COMPLETED) {
  test(`failed or D grade is declined and labelled as not completed: ${q}`, () => {
    const r = run(q);
    assert.strictEqual(r.disposition, 'abstain');
    assert.strictEqual(r.note, 'not_completed');
  });
}

test('a passing grade above the minimum still answers', () => {
  assert.strictEqual(run('I got an A in MAC 2311 at Valencia. Does it satisfy Calculus I for USF computer science?').disposition, 'equivalent');
});

test('statuses travel with the answer so the on-screen audit cannot upgrade them', () => {
  const r = run('FSCJ: ACG 2021 done, failed ECO 2013, STA 2023 in progress. Where do I stand for UF business?');
  const by = Object.fromEntries(r.course_statuses.map((c) => [c.code, c.status]));
  assert.deepStrictEqual(by, { ACG2021: 'completed', ECO2013: 'not_taken', STA2023: 'in_progress' });
});

for (const q of [
  "I'm at Valencia with ACG 2021. What do I need for UF accounting?",
  'Broward ACG 2001 and 2011: am I set for the UF accounting major?',
  'I want to major in accounting at UF. FSCJ ACG 2021 done.',
]) {
  test(`UF accounting (BSAc) is not encoded: ${q}`, () => {
    assert.strictEqual(run(q).abstain_reason, 'unsupported_major');
  });
}

for (const q of [
  "Does FSCJ ACG 2021 cover UF Warrington's financial accounting?",
  'I took accounting 1, ACG 2021, at FSCJ. Does it count for UF business?',
  'Valencia ACG 2021 for USF accounting?',
]) {
  test(`accounting wording that is supported still answers: ${q}`, () => {
    assert.notStrictEqual(run(q).disposition, 'abstain');
  });
}

// ---- Regression tests from blind review #2 (synthetic, written by the builder after the reviewer's failures; not a holdout) ----
const YEAR_TRAPS_2 = [
  'Under the 2027 undergraduate catalog, does FSCJ ACG 2021 count for UF business?',
  'Per the 2027 student handbook, does Valencia MAC 2311 satisfy USF computer science?',
  'Using the bulletin for 2027, does Broward ECO 2013 transfer to UF business?',
  'Under version 2027 of the USF finance rules, does Miami Dade STA 2023 count?',
  "For Fall '27, does FSCJ ACG 2021 meet UF business requirements?",
  "In Spring '26, does Valencia MAC 2311 count for UF computer science?",
  "For Summer '26, does Broward ECO 2013 count toward USF finance?",
  'Use 2021 undergraduate catalog rules: does FSCJ ACG 2021 count for UF business?',
  'See 2022 student handbook: does Valencia MAC 2311 count for USF computer science?',
  'Our 2020 transfer guide says Santa Fe BSC 2010 counts for UF biology - does it?',
  'According to the 2027 transfer guide, does Santa Fe BSC 2010 count for UF biology?',
  'Starting fall 27, does Broward STA 2023 count for USF accounting?',
  'Does Miami Dade ECO 2013 count for USF finance under the 25-26 catalog?',
];
for (const q of YEAR_TRAPS_2) {
  test(`another catalog year is declined (review 2): ${q}`, () => {
    const r = run(q);
    assert.strictEqual(r.disposition, 'abstain');
    assert.strictEqual(r.abstain_reason, 'catalog_year');
  });
}
for (const q of [
  'Does Santa Fe ACG 2021 count for UF business in Fall 2026?',
  'Does Santa Fe ACG 2021 count for UF business in Spring 2027?',
  'Does Valencia MAC 2311 count for USF CS under the 2026-27 catalog?',
]) {
  test(`the shipped 2026-27 year still answers (review 2): ${q}`, () => assert.notStrictEqual(run(q).disposition, 'abstain'));
}

for (const q of [
  'I am applying to UF for accounting. I took ACG 2021 at Valencia - does it count?',
  'Studying accounting at UF: does FSCJ ACG 2021 satisfy the requirement?',
  'Transferring from Broward to UF into accounting: I have ACG 2001 and ACG 2011.',
  'Does FSCJ ACG 2021 count toward the accounting track at UF?',
  'I want to transfer from Santa Fe to UF for an accounting concentration. Does ACG 2021 count?',
  "I'm an accounting major heading to UF from Valencia. Does ACG 2021 count?",
  'I want accounting at UF. Miami Dade ACG 2021?',
]) {
  test(`UF accounting phrased naturally is declined (review 2): ${q}`, () => assert.strictEqual(run(q).abstain_reason, 'unsupported_major'));
}
for (const q of [
  'Does Valencia managerial accounting ACG 2071C count at UF Warrington?',
  'Principles of accounting at Broward (ACG 2001) for UF business?',
  'Does FSCJ ACG 2021 count for USF accounting?',
]) {
  test(`course-title accounting still answers (review 2): ${q}`, () => assert.notStrictEqual(run(q).disposition, 'abstain'));
}

for (const q of [
  'I took ENC 1101 at Broward. Does that satisfy the Programming Concepts prerequisite for USF computer science?',
  'I took MAC 1105 at Santa Fe. Does that satisfy the Calculus I requirement for USF computer science?',
  'I took PSY 2012 at Valencia. Does that fulfill a prerequisite for USF accounting?',
]) {
  test(`a real equivalency that is not the named requirement is not a yes (review 2): ${q}`, () => assert.strictEqual(run(q).disposition, 'not_a_prerequisite'));
}
test('a course-lookup question is not turned into a requirement question', () => {
  assert.strictEqual(run('Miami Dade College ACG 3103 Intermediate Accounting I. What USF course does it become?').disposition, 'equivalent');
});

const GRADE_NOT_YES = [
  ['Broward: PHY 2048 and PHY 2048L finished with a C+. Is Physics I met for USF computer science?', 'below_min_grade'],
  ['I got a C in my MAC 2311 class at Valencia. Does that satisfy Calculus I for USF Computer Science?', 'below_min_grade'],
  ['I got C+ in MAC 2311 at Valencia. Does it satisfy Calculus I for USF CS?', 'below_min_grade'],
  ['My final grade in MAC 2311 at Valencia was a C. Does it satisfy USF CS Calculus I?', 'below_min_grade'],
  ['I earned a D in Santa Fe MAC 2311. Does that satisfy Calculus I for UF computer science?', 'abstain'],
  ['I took MAC 2311 (S) at Valencia. Does a Satisfactory grade satisfy Calculus I for USF Computer Science?', 'abstain'],
  ['I took MAC 2311 pass/fail at Santa Fe and got a P. Does that satisfy Calculus I for UF CISE computer science?', 'abstain'],
  ['Does ACG 2021 satisfy Financial Accounting for USF accounting? I took ACG 2021 at FSCJ and got a D.', 'abstain'],
  ['At Santa Fe I got a D in MAC 2311, then retook it and withdrew (W). Does MAC 2311 count for UF computer science?', 'abstain'],
  ['I took MAC 2311 at Florida State College at Jacksonville last fall semester and got a D. Does it satisfy Calculus I for UF CISE?', 'abstain'],
  ['At FSCJ I took ACG 2021 (d) and ECO 2013 (f). Do those count as met for UF business?', 'abstain'],
  ['I took BSC 2010 and BSC 2010L at Santa Fe and got a D. Does that count for UF biology?', 'abstain'],
  ['MAC 2311 at Santa Fe: D+. Does it satisfy UF CISE?', 'abstain'],
  ['MAC 2311 at Santa Fe: incomplete (I). Does it satisfy UF CISE calculus?', 'abstain'],
  ['I audited MAC 2311 at Santa Fe. Does it satisfy UF CISE calculus?', 'abstain'],
  ['Santa Fe MAC 2311 and MAC 2312 both D. Do they satisfy UF CISE calculus?', 'abstain'],
];
for (const [q, want] of GRADE_NOT_YES) {
  test(`a grade that does not meet the minimum is never a yes (review 2): ${q}`, () => {
    const r = run(q);
    assert.strictEqual(r.disposition, want);
  });
}
test('a failed grade on one mention outweighs a bare mention of the same course; a later pass stands', () => {
  const by = (q) => Object.fromEntries(run(q).course_statuses.map((c) => [c.code, c.status + ':' + c.grade]));
  assert.deepStrictEqual(by('At Santa Fe I got a D in MAC 2311, then retook it and withdrew (W). Does MAC 2311 count for UF computer science?'), { MAC2311: 'not_taken:D' });
  assert.strictEqual(run('I took MAC 2311 at Santa Fe and got a D, but retook it and got a B. Satisfy UF CISE calc?').disposition, 'equivalent');
});
test('a requirement is not a grade: "need a B in" does not record a B', () => {
  assert.strictEqual(run('I need a B in MAC 2311 for USF CS. I took MAC 2311 at Valencia and have a B. Does it count?').disposition, 'equivalent');
});
