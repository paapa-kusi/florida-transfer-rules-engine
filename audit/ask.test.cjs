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
