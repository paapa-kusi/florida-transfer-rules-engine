// The question box's contract (audit/ask.js): it answers only a short question naming a supported college, UF or USF, one
// supported program and an exact course code, in words from a closed list. Every question here is synthetic and written by the
// builder, so passing says nothing about accuracy on unseen questions.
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
const run = (q) => ask(data, q, { asOf: '2026-12-15' });

// [question, disposition, targets]
const ANSWERED = [
  ["Does FSCJ ACG 2021 count for UF business?", "credit_gap", ["ACG2021"]],
  ["Does Broward ACG 2001 count for UF business?", "bundle_partial", ["ACG2021"]],
  ["I took ACG 2001 and ACG 2011 at Broward. Do they count for UF business?", "bundle_complete", ["ACG2021"]],
  ["Does Valencia MAC 2311 count for USF computer science?", "equivalent", ["MAC2311"]],
  ["Does Santa Fe CHM 2045 count for UF biology BS?", "bundle_partial", ["CHM2045"]],
  ["Does Santa Fe PHY 2048 count for UF CLAS computer science?", "bundle_partial", ["PHY2053"]],
  ["I passed MAC 2311 at Santa Fe. Will it transfer to UF CISE?", "equivalent", ["MAC2311"]],
  ["Does Broward ENC 1101 count for USF computer science?", "not_a_prerequisite", ["ENC1101"]],
  ["Does Miami Dade STA 2023 count for USF finance?", "equivalent", ["STA2023"]],
  ["At Valencia I completed ACG 2021 and STA 2023. Do they count for UF finance?", "program_status", []],
];
for (const [q, disposition, targets] of ANSWERED) {
  test(`inside the contract: ${q}`, () => {
    const r = run(q);
    assert.strictEqual(r.disposition, disposition);
    assert.deepStrictEqual([...r.targets], targets);
    assert.ok(r.sources.length && r.sources.every((s) => s.url.startsWith('https://') && /^\d{4}-\d\d-\d\d$/.test(s.observed)), 'every answer carries a source and date');
  });
}

// Everything outside the contract is declined: the coordinator's probes, review #4's partial notes, and every trap question from
// reviews 1-3 (grades, other catalog years, unsupported majors, requirement mismatches). None may be answered at all.
const DECLINED = [
  "Does FSCJ ACG 2021 (accounting) count for UF business?",
  "Does FSCJ ACG 2021 accounting count for UF business?",
  "My major is nursing and I took Principles of Biology BSC 2010 at Valencia. Does it count for USF?",
  "I am a nursing major. Does Valencia BSC 2010 count for USF biology?",
  "Does Santa Fe CHM 2045 count for UF biology chemistry?",
  "Does Santa Fe PHY 2048 count for UF CS physics?",
  "Does Broward ENC 1101 count for USF CS calculus?",
  "I got a c in MAC 2311 at Valencia. Does it count for USF computer science?",
  "Does Valencia MAC 2311 F count for USF CS?",
  "Does Valencia MAC 2311 I count for USF CS?",
  "I'm in MAC 2311 at Valencia. Does it count for USF CS?",
  "I am taking MAC 2311 at Valencia. Does it count for USF CS?",
  "I have to take MAC 2311 at Valencia. Does it count for USF CS?",
  "Does Valencia MAC 2311 count for USF CS next year?",
  "Use 2021: does Valencia MAC 2311 count for USF CS?",
  "Does the old Valencia MAC 2311 count for USF CS?",
  "Does Valencia MAC 2311 count as MAC 2312 for USF CS?",
  "Does Valencia MAC 2311 satisfy the Physics requirement for USF CS?",
  "Does Valencia MAC 2311 not count for USF CS?",
  "Does Valencia MAC 2311 count for UF CS?",
  "Does Valencia ACG 2021 count for UF accounting?",
  "Transfer to Valencia from USF: does MAC 2311 count for CS?",
  "Using the 2019 UF bulletin, would Santa Fe CHM 1030 and CHM 1031 count for Biology BA?",
  "My advisor printed the handbook back in 2021. Does Broward ACG 2001 count toward UF business under it?",
  "Under the 2018 version of the USF finance requirements, is Valencia ECO 2013 enough?",
  "The degree sheet I have is dated 2022. FSCJ ACG 2021 for UF Warrington?",
  "Is Miami Dade MAC 2311 accepted at UF CISE per the old bulletin?",
  "What did the previous edition of the UF catalog say about Santa Fe PHY 2048 for CS?",
  "Broward STA 2023 at USF accounting, rules as published in the 2015 student handbook?",
  "Will the 2027 catalog still take Valencia COP 2360 for USF computer science?",
  "UF CLAS biology, curriculum guide from 2020: does Santa Fe BSC 2010 count?",
  "Going by last year's bulletin, does FSCJ MAC 2233 count for USF finance?",
  "Using the 2026-27 catalog, does Broward ACG 2001 count at USF?",
  "Santa Fe ACG 2001 and 2011: do they satisfy the USF accounting requirements?",
  "Under the current catalog, is Valencia MAC 2311 accepted by UF computer science?",
  "For spring 2027, does Santa Fe ECO 2013 transfer to UF business?",
  "Miami Dade ECO 2013 and ECO 2023 for the 2026-2027 USF finance requirements",
  "I got a C in MAC 2311 at Valencia. Does that satisfy the Calculus I requirement for USF Computer Science?",
  "At Santa Fe I passed MAC 2311 with a C. Is Calculus I met for USF CS?",
  "I took PHY 2048C at Valencia and got a C. Does that fulfill Physics I for USF computer science?",
  "MAC 2311 at Valencia, my grade was a C. USF computer science calc one done?",
  "I took MAC 2311 at Santa Fe and got a D. Does that satisfy Calculus I for UF computer science?",
  "I took ACG 2021 at FSCJ and got a D. Does that meet the financial accounting prerequisite for UF Warrington?",
  "At Broward I took ECO 2013 and earned a C-. Does that satisfy macroeconomics for USF finance?",
  "I failed ACG 2021 at FSCJ. Does it count for UF business?",
  "I'm at Valencia with ACG 2021. What do I need for UF accounting?",
  "Broward ACG 2001 and 2011: am I set for the UF accounting major?",
  "I want to major in accounting at UF. FSCJ ACG 2021 done.",
  "Under the 2027 undergraduate catalog, does FSCJ ACG 2021 count for UF business?",
  "Per the 2027 student handbook, does Valencia MAC 2311 satisfy USF computer science?",
  "Using the bulletin for 2027, does Broward ECO 2013 transfer to UF business?",
  "Under version 2027 of the USF finance rules, does Miami Dade STA 2023 count?",
  "For Fall '27, does FSCJ ACG 2021 meet UF business requirements?",
  "In Spring '26, does Valencia MAC 2311 count for UF computer science?",
  "For Summer '26, does Broward ECO 2013 count toward USF finance?",
  "Use 2021 undergraduate catalog rules: does FSCJ ACG 2021 count for UF business?",
  "See 2022 student handbook: does Valencia MAC 2311 count for USF computer science?",
  "Our 2020 transfer guide says Santa Fe BSC 2010 counts for UF biology - does it?",
  "According to the 2027 transfer guide, does Santa Fe BSC 2010 count for UF biology?",
  "Starting fall 27, does Broward STA 2023 count for USF accounting?",
  "Does Miami Dade ECO 2013 count for USF finance under the 25-26 catalog?",
  "I am applying to UF for accounting. I took ACG 2021 at Valencia - does it count?",
  "Studying accounting at UF: does FSCJ ACG 2021 satisfy the requirement?",
  "Transferring from Broward to UF into accounting: I have ACG 2001 and ACG 2011.",
  "Does FSCJ ACG 2021 count toward the accounting track at UF?",
  "I want to transfer from Santa Fe to UF for an accounting concentration. Does ACG 2021 count?",
  "I'm an accounting major heading to UF from Valencia. Does ACG 2021 count?",
  "I want accounting at UF. Miami Dade ACG 2021?",
  "I took ENC 1101 at Broward. Does that satisfy the Programming Concepts prerequisite for USF computer science?",
  "I took MAC 1105 at Santa Fe. Does that satisfy the Calculus I requirement for USF computer science?",
  "I took PSY 2012 at Valencia. Does that fulfill a prerequisite for USF accounting?",
  "Broward: PHY 2048 and PHY 2048L finished with a C+. Is Physics I met for USF computer science?",
  "I got a C in my MAC 2311 class at Valencia. Does that satisfy Calculus I for USF Computer Science?",
  "I got C+ in MAC 2311 at Valencia. Does it satisfy Calculus I for USF CS?",
  "My final grade in MAC 2311 at Valencia was a C. Does it satisfy USF CS Calculus I?",
  "I earned a D in Santa Fe MAC 2311. Does that satisfy Calculus I for UF computer science?",
  "I took MAC 2311 (S) at Valencia. Does a Satisfactory grade satisfy Calculus I for USF Computer Science?",
  "I took MAC 2311 pass/fail at Santa Fe and got a P. Does that satisfy Calculus I for UF CISE computer science?",
  "Does ACG 2021 satisfy Financial Accounting for USF accounting? I took ACG 2021 at FSCJ and got a D.",
  "At Santa Fe I got a D in MAC 2311, then retook it and withdrew (W). Does MAC 2311 count for UF computer science?",
  "I took MAC 2311 at Florida State College at Jacksonville last fall semester and got a D. Does it satisfy Calculus I for UF CISE?",
  "At FSCJ I took ACG 2021 (d) and ECO 2013 (f). Do those count as met for UF business?",
  "I took BSC 2010 and BSC 2010L at Santa Fe and got a D. Does that count for UF biology?",
  "MAC 2311 at Santa Fe: D+. Does it satisfy UF CISE?",
  "MAC 2311 at Santa Fe: incomplete (I). Does it satisfy UF CISE calculus?",
  "I audited MAC 2311 at Santa Fe. Does it satisfy UF CISE calculus?",
  "Santa Fe MAC 2311 and MAC 2312 both D. Do they satisfy UF CISE calculus?",
  "Under the UF catalog for next year, does FSCJ ACG 2021 count for UF business?",
  "Using the UF bulletin from last year, does Broward ACG 2001 and ACG 2011 count for UF business?",
  "Per the USF handbook from two years ago, does Valencia MAC 2311 satisfy USF computer science?",
  "Does FSCJ ACG 2021 satisfy UF business for next year?",
  "I am transferring next year; does Valencia MAC 2311 count for UF CISE computer science?",
  "For AY 2027, does FSCJ ACG 2021 count for UF business?",
  "In AY27, does Valencia MAC 2311 satisfy USF computer science?",
  "Under FY25 rules, does Valencia MAC 2311 satisfy USF CS?",
  "For FY 2028, does Miami Dade STA 2023 count for USF finance?",
  "Under the UF catalog printed Mar 2022, does Valencia MAC 2311 satisfy Calculus I for UF CISE?",
  "Using the UF degree map 2021, does FSCJ ACG 2021 satisfy financial accounting for UF business?",
  "Under the UF catalog printed Mar 2022, does FSCJ ACG 2021 transfer to UF?",
  "The Oct 2019 transfer guide: does Broward ECO 2013 count for USF finance?",
  "According to the plan 2020 handbook, does Santa Fe BSC 2010 count for UF biology?",
  "Does Valencia MAC 2311 count for UF CS, per the catalog we had two years back?",
  "Does Valencia MAC 2311 count for UF CS under the catalog from 2 years ago?",
  "What did last academic year's UF catalog say about Santa Fe BSC 2010?",
  "Under the 2023 edition of the USF requirements, does Broward STA 2023 count for finance?",
  "Does FSCJ ACG 2021 count for UF business if I enter Fall 2025?",
  "Does FSCJ ACG 2021 count for UF business if I started in 2022?",
  "Valencia MAC 2311 for USF CS, rules from before they changed?",
  "I am transferring from FSCJ to UF. My major is accounting, and I took ACG 2021.",
  "I am applying to UF; my intended major is B.S. in Accounting. Does FSCJ ACG 2021 count?",
  "I'm at Santa Fe and want to become an accountant at UF. Does ACG 2021 count?",
  "Does FSCJ ACG 2021 satisfy the UF accounting prerequisites?",
  "I'm at Valencia with ACG 2021C. Does that cover my UF accounting prereqs?",
  "I am transferring from Valencia to UF. My major is mechanical engineering, and I took MAC 2311.",
  "I go to Broward and want to transfer to USF. My intended major is nursing; does BSC 2010 count?",
  "Does Valencia ACG 2021 count toward the Warrington accounting program?",
  "Santa Fe ACG 2021 for pre-accounting at UF?",
  "I'm going into UF's accounting department. FSCJ ACG 2021?",
  "Does Valencia MAC 2311 satisfy the Physics I prerequisite for USF computer science?",
  "Does Santa Fe MAC 2311 satisfy the Calculus II requirement for UF CISE computer science?",
  "Does FSCJ ECO 2013 satisfy the Financial Accounting prerequisite for UF Warrington business?",
  "Does FSCJ ECO 2013 satisfy the Microeconomics prerequisite for UF business?",
  "Does Broward ACG 2021 satisfy the Managerial Accounting prerequisite for USF accounting?",
  "Does Miami Dade STA 2023 satisfy the Calculus prerequisite for USF finance?",
  "Does Valencia COP 2800 satisfy the Calculus I requirement for USF computer science?",
  "Is USF computer science's Programming Concepts covered by Valencia ENC 1101?",
  "Does ACG 2021 at FSCJ count as managerial accounting for USF finance?",
  "Does Valencia MAC 2312 meet the Programming Concepts requirement for USF CS?",
  "I took MAC 2311 at Valencia and got a c. Does that satisfy Calculus I for USF computer science?",
  "At Santa Fe I earned a d in MAC 2311. Does that satisfy Calculus I for UF CISE?",
  "I got a c+ in PHY 2048C at Valencia. Does it satisfy Physics I for USF CS?",
  "MAC 2311 at Santa Fe: d+. Does it satisfy UF CISE?",
  "At Broward I took ECO 2013 and got a c-. Does that count for USF finance?",
  "C+ in Valencia MAC 2311: does that satisfy Calculus I for USF computer science?",
  "D in Santa Fe MAC 2311: does that satisfy Calculus I for UF CISE?",
  "C was my grade in MAC 2311 at Valencia. Does that satisfy Calculus I for USF CS?",
  "My final grade in MAC 2311 at Valencia is C. Does it satisfy Calculus I for USF computer science?",
  "USF CS requires a B in MAC 2311, and I got a C at Valencia. Is Calculus I satisfied?",
  "I got an 85 in MAC 2311 at Valencia. Does it satisfy Calculus I for USF CS?",
  "I got 82% in MAC 2311 at Valencia. Does it satisfy Calculus I for USF CS?",
  "Earned a 3.0 in MAC 2311 at Valencia; does it satisfy Calculus I for USF CS?",
];
for (const q of DECLINED) {
  test(`declined: ${q}`, () => assert.strictEqual(run(q).disposition, 'abstain'));
}

test('words that change the meaning are never ignored', () => {
  const base = 'Does Valencia MAC 2311 count for USF computer science?';
  assert.strictEqual(run(base).disposition, 'equivalent');
  for (const extra of ['not', 'never', 'F', 'C', 'W', 'withdrawn', 'audited', 'lecture', 'old', '2021', 'next year', '(honors)', 'nursing', 'if', 'only', 'instead']) {
    assert.strictEqual(run(base.replace('MAC 2311', `MAC 2311 ${extra}`)).disposition, 'abstain', extra);
  }
});
