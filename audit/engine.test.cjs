'use strict';
// Engine tests run against the SHIPPED data bundle (audit/data/*.js), not fixtures.
const test = require('node:test');
const assert = require('node:assert');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const E = require('./engine.js');

const dataDir = path.join(__dirname, 'data');
const ctx = { window: null };
ctx.window = ctx;
vm.createContext(ctx);
for (const f of fs.readdirSync(dataDir).filter((n) => n.endsWith('.js'))) {
  vm.runInContext(fs.readFileSync(path.join(dataDir, f), 'utf8'), ctx);
}
const { pairs, reqs } = ctx.TPA;
const warr = reqs['uf__warrington-business'];
const done = (...codes) => ({ courses: codes.map((code) => ({ code, status: 'completed' })) });
const byId = (r, id) => r.requirements.find((x) => x.id === id);

test('Broward ACG 2001 + ACG 2011 is a two-course bundle; one course is partial progress', () => {
  const part = E.audit(pairs['broward__uf'], warr, done('ACG 2001'));
  const r = byId(part, 'ACG2021');
  assert.equal(r.state, 'partial');
  assert.deepEqual(r.missing, ['ACG2011']);
  assert.deepEqual(r.bundle, { size: 2, done: 1 });
  const full = E.audit(pairs['broward__uf'], warr, done('ACG 2001', 'ACG 2011'));
  assert.equal(byId(full, 'ACG2021').state, 'met');
});

test('FSCJ ACG 2021 meets the UF prerequisite and reports the credit-hour difference separately', () => {
  const r = byId(E.audit(pairs['fscj__uf'], warr, done('ACG 2021')), 'ACG2021');
  assert.equal(r.state, 'met');
  assert.ok(r.credit && r.credit.source < r.credit.target, 'FSCJ 3 credits vs UF 4 credits');
  assert.equal(r.credit.delta, r.credit.target - r.credit.source);
});

test('in-progress course gives in_progress, never met', () => {
  const r = byId(E.audit(pairs['fscj__uf'], warr, { courses: [{ code: 'ACG2021', status: 'in_progress' }] }), 'ACG2021');
  assert.equal(r.state, 'in_progress');
});

test('a mapping that has ended is not used', () => {
  const pair = JSON.parse(JSON.stringify(pairs['fscj__uf']));
  for (const row of pair.rows) row.to = '2020-01-01';
  const r = byId(E.audit(pair, warr, done('ACG 2021')), 'ACG2021');
  assert.notEqual(r.state, 'met');
});

test('audit takes under 200 ms on the largest shipped route', () => {
  const key = Object.keys(pairs).sort((a, b) => pairs[b].rows.length - pairs[a].rows.length)[0];
  const [origin, destination] = key.split('__');
  const prog = Object.keys(reqs).find((k) => k.startsWith(destination + '__'));
  if (!prog) return;
  const sample = [...new Set(pairs[key].rows.filter((r) => r.st === 'equivalent').slice(0, 8).flatMap((r) => r.src))].slice(0, 8);
  const r = E.audit(pairs[key], reqs[prog], done(...sample));
  assert.ok(r.ms < 200, `${origin}->${destination} took ${r.ms} ms`);
});

test('credit-hour comparison needs catalog-verified sending credits; otherwise none is shown', () => {
  const pair = JSON.parse(JSON.stringify(pairs['fscj__uf']));
  for (const c of Object.values(pair.courses)) delete c.c;
  const r = byId(E.audit(pair, warr, done('ACG 2021')), 'ACG2021');
  assert.equal(r.state, 'met');
  assert.equal(r.credit.verified, false);
  assert.equal(r.credit.delta, null);
});
