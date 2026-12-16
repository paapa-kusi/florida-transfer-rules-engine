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

const run = (route, program, ...codes) => E.audit(pairs[route], reqs[program], done(...codes));
const course = (result, code) => result.courses.find((c) => c.code === code);

test('a course that is only half of a published pair is not shown as a direct equivalent', () => {
  const r = run('broward__uf', 'uf__warrington-business', 'ACG2001');
  assert.equal(course(r, 'ACG2001').outcome, 'bundle');
  assert.deepEqual([...course(r, 'ACG2001').needs], ['ACG2011']);
});

test('a bundle half in progress is not counted as complete', () => {
  const r = E.audit(pairs['broward__uf'], warr, { courses: [{ code: 'ACG2001', status: 'completed' }, { code: 'ACG2011', status: 'in_progress' }] });
  assert.equal(byId(r, 'ACG2021').state, 'in_progress');
  assert.deepEqual({ ...byId(r, 'ACG2021').bundle }, { size: 2, done: 1, pending: 1 });
});

test('the lookup posting stays elective even where the program list counts the course', () => {
  const alone = run('broward__usf', 'usf__accounting', 'ACG2001');
  assert.equal(course(alone, 'ACG2001').outcome, 'elective');
  assert.equal(byId(alone, 'ACG2021').state, 'partial');
  assert.equal(course(run('broward__usf', 'usf__accounting', 'ACG2001', 'ACG2011'), 'ACG2001').outcome, 'elective');
});

test('an assumed "C" course match asks for confirmation instead of saying met', () => {
  const r = run('valencia__usf', 'usf__accounting', 'ACG2021C');
  assert.equal(byId(r, 'ACG2021').state, 'confirm');
  assert.match(byId(r, 'ACG2021').why, /assum/i);
});

test('USF courses listed by exact code are not widened by the numbering rule', () => {
  const r = run('fscj__usf', 'usf__computer-science', 'COP2220C');
  assert.notEqual(byId(r, 'COP2510').state, 'met');
  assert.notEqual(course(r, 'COP2220C').outcome, 'equivalent');
  assert.notEqual(course(r, 'COP2220C').outcome, 'rule');
});

test('disagreeing published records are surfaced, not resolved', () => {
  const r = run('broward__usf', 'usf__accounting', 'CGS1570');
  assert.equal(byId(r, 'CGS2100').state, 'confirm');
  assert.equal(course(r, 'CGS1570').outcome, 'confirm');
  assert.match(course(r, 'CGS1570').why, /disagree/i);
});

test('a single posting that contradicts the program list of two courses asks for confirmation', () => {
  assert.equal(byId(run('santa-fe__usf', 'usf__accounting', 'ACG2001'), 'ACG2021').state, 'confirm');
  assert.equal(byId(run('santa-fe__usf', 'usf__accounting', 'ACG2001', 'ACG2011'), 'ACG2021').state, 'met');
});

test('the next step names the other half of a bundle', () => {
  const r = run('broward__usf', 'usf__accounting', 'ACG2011');
  assert.deepEqual([...byId(r, 'ACG2021').missing], ['ACG2001']);
});

test('credit hours compare with the courses actually matched', () => {
  const phy = run('santa-fe__uf', 'uf__clas-computer-science', 'PHY2048', 'PHY2048L').requirements.find((x) => x.destination_courses.includes('PHY2048'));
  assert.deepEqual([phy.credit.source, phy.credit.target, phy.credit.delta], [4, 4, 0]);
  const calc = run('valencia__usf', 'usf__biology', 'MAC2311').requirements.find((x) => x.destination_courses.includes('MAC2311'));
  assert.deepEqual([calc.credit.source, calc.credit.target], [4, 4]);
});

test('a course the sources do not list still says what was searched, and when', () => {
  const r = run('fscj__uf', 'uf__warrington-business', 'ENC1101');
  assert.equal(course(r, 'ENC1101').outcome, 'not_listed');
  assert.ok(course(r, 'ENC1101').searched.every((s) => /^https:/.test(s.url) && /^\d{4}-\d\d-\d\d$/.test(s.obs)));
  assert.ok(course(r, 'ENC1101').searched.length > 0);
});

const STATE_RANK = { unmapped: 0, none: 0, partial: 1, confirm: 2, in_progress: 3, met: 4 };
const everyOption = function* () {
  for (const [route, pair] of Object.entries(pairs)) {
    for (const [program, req] of Object.entries(reqs)) {
      if (!program.startsWith(route.split('__')[1] + '__')) continue;
      for (const r of req.requirements) {
        const sources = r.options.map((o) => [...new Set(pair.rows.filter((w) => w.st === 'equivalent' && w.kind !== 'elective'
          && (!w.prog || w.prog === req.program) && w.tgt.some((t) => o.courses.includes(t))).flatMap((w) => w.src))]).filter((s) => s.length);
        yield { route, program, pair, req, r, sources };
      }
    }
  }
};

test('adding courses never downgrades a requirement, on any route', () => {
  const bad = [];
  for (const { route, program, pair, req, r, sources } of everyOption()) {
    for (const a of sources) {
      for (const b of sources) {
        const before = byId(E.audit(pair, req, done(...a)), r.id);
        // all of the other option, and all but one of it
        for (const extra of [b, ...b.map((skip) => b.filter((c) => c !== skip))]) {
          const after = byId(E.audit(pair, req, done(...new Set([...a, ...extra]))), r.id);
          // "ask advising" with a part still uncovered is less than confirmed progress; fully covered, it is more
          const rank = (x) => (x.state === 'confirm' && x.parts.some((p) => ['none', 'partial'].includes(p.state)) ? 0.5 : STATE_RANK[x.state]);
          if (rank(after) < rank(before)) bad.push(`${route} ${program} ${r.id}: ${a}+${extra} ${before.state} -> ${after.state}`);
        }
      }
    }
  }
  assert.deepEqual(bad.slice(0, 5), []);
});

test('nothing is met on an assumed match or on records that disagree, on any route', () => {
  const bad = [];
  for (const { route, program, pair, req, r, sources } of everyOption()) {
    for (const code of new Set(sources.flat())) {
      const result = E.audit(pair, req, done(code));
      const got = byId(result, r.id);
      if (got.state !== 'met') continue;
      if (got.parts.some((p) => p.row && p.row.inf)) bad.push(`${route} ${program} ${r.id} ${code}: inferred`);
      if (course(result, code).outcome === 'confirm') bad.push(`${route} ${program} ${r.id} ${code}: disputed`);
    }
  }
  assert.deepEqual(bad.slice(0, 5), []);
});

test('a course that differs from UF\'s table only by the "C" suffix is not counted as met', () => {
  const r = run('fscj__uf', 'uf__warrington-business', 'CGS1100C');
  const card = r.requirements.find((x) => x.destination_courses.includes('CGS2531'));
  assert.equal(card.state, 'confirm');
  assert.equal(course(r, 'CGS1100C').outcome, 'confirm');
});

test('a numbering-rule row only ever maps a course onto the same statewide number', () => {
  const fam = (c) => c.replace(/^([A-Z]{3})\d(\d{3}).*$/, '$1$2');
  const bad = Object.values(pairs).flatMap((p) => p.rows.filter((r) => r.kind === 'rule' && !r.inf
    && !(r.src.length === 1 && r.tgt.length === 1 && fam(r.src[0]) === fam(r.tgt[0]))).map((r) => `${p.origin}: ${r.src}>${r.tgt}`));
  assert.deepEqual(bad.slice(0, 5), []);
});

test('placeholder zero credit hours are never compared', () => {
  const r = run('fscj__usf', 'usf__biology', 'BSC2010C', 'BSC2011C');
  for (const q of r.requirements) assert.ok(!q.credit || q.credit.target > 0, `${q.id} ${q.credit && q.credit.target}`);
});

test('a course the college no longer lists, or a doubtful match, is never recommended for registration', () => {
  const phy = run('fscj__uf', 'uf__cise-computer-science', 'PHY2048').requirements.find((x) => x.destination_courses.includes('PHY2048'));
  assert.match(phy.advise, /assum|no published|catalog/i);
  const chem = byId(run('miami-dade__usf', 'usf__biology', 'CHM1045'), 'CHM2045');
  assert.equal(chem.state, 'confirm'); // and a 'confirm' card never tells the student to register
  assert.match(chem.why, /disagree/);
});

test('a bundle half posted under an older code counts with its other half', () => {
  const r = byId(run('broward__usf', 'usf__accounting', 'ACG2011U'), 'ACG2021');
  assert.deepEqual([...r.missing], ['ACG2001']);
  assert.equal(byId(run('broward__usf', 'usf__accounting', 'ACG2011U', 'ACG2001'), 'ACG2021').state, 'met');
});

test('following the recommended courses completes the requirement, on any route', () => {
  const bad = [];
  for (const { route, program, pair, req, r, sources } of everyOption()) {
    const codes = [...new Set(sources.flat())];
    const held = [[], ...codes.map((c) => [c]), ...codes.flatMap((a, i) => codes.slice(i + 1).map((b) => [a, b]))];
    for (const have of held) {
      const got = byId(E.audit(pair, req, done(...have)), r.id);
      if (!['partial', 'none'].includes(got.state) || got.advise) continue;
      const next = got.state === 'partial' ? got.missing : [...new Set(got.candidates.flatMap((w) => w.src))];
      const after = byId(E.audit(pair, req, done(...have, ...next)), r.id).state;
      const gone = next.filter((c) => pair.offered && !pair.offered.includes(c));
      if (!next.length || after !== 'met' || gone.length) bad.push(`${route} ${program} ${r.id}: ${have} + ${next} -> ${after}${gone.length ? ` (not offered ${gone})` : ''}`);
    }
  }
  assert.deepEqual(bad.slice(0, 5), []);
});

test('options neither the USF page nor the statewide manual supports are not counted as met', () => {
  const bio = (...c) => byId(run('broward__usf', 'usf__biology', ...c), 'CHM2045');
  assert.equal(bio('CHM1040', 'CHM1041').state, 'confirm');
  assert.match(bio('CHM1040', 'CHM1041').why, /lab/i);
  // a combined course is the same statewide course as its 1000-level number, which the manual does name
  assert.equal(byId(run('fscj__usf', 'usf__biology', 'BSC2010C'), 'BSC2010').state, 'met');
});

test('a current catalog course is matched even when an older code shares its number', () => {
  const chem = run('miami-dade__uf', 'uf__clas-biology-bs', 'CHM1046', 'CHM1046L');
  assert.ok(chem.courses.every((c) => c.outcome !== 'not_listed'));
  assert.notEqual(course(run('valencia__uf', 'uf__clas-biology-bs', 'BSC1011C'), 'BSC1011C').outcome, 'not_listed');
});

test('the course table never promises what the card doubts', () => {
  const phy = course(run('valencia__uf', 'uf__cise-computer-science', 'PHY2048'), 'PHY2048');
  assert.ok(!phy.needs, `promises ${phy.needs}`);
  assert.match(phy.note, /ask advising/i);
});

test('the next step names courses still in progress', () => {
  const r = E.audit(pairs['broward__uf'], warr, { courses: [{ code: 'ACG2001', status: 'in_progress' }] });
  assert.deepEqual([...r.next.missing], ['ACG2011']);
  assert.deepEqual([...r.next.pending], ['ACG2001']);
});

test('a doubted posting is shown as doubted, not replaced by the numbering rule', () => {
  assert.equal(course(run('santa-fe__usf', 'usf__accounting', 'ACG2001'), 'ACG2001').outcome, 'confirm');
});

test('what the table and the next step promise comes true, completed or in progress', () => {
  const bad = [];
  for (const { route, program, pair, req, r, sources } of everyOption()) {
    for (const code of new Set(sources.flat())) {
      for (const status of ['completed', 'in_progress']) {
        const result = E.audit(pair, req, { courses: [{ code, status }] });
        const c = course(result, code);
        if (c.needs && c.toward) {
          const after = byId(E.audit(pair, req, done(code, ...c.needs)), c.toward).state;
          if (after !== 'met') bad.push(`${route} ${program} ${code}: table needs ${c.needs} -> ${after}`);
        }
        const got = byId(result, r.id);
        if (got.state !== 'partial' || got.advise) continue;
        const after = byId(E.audit(pair, req, done(code, ...got.missing, ...got.pending)), r.id).state;
        const named = status === 'completed' || got.pending.includes(code);
        if (after !== 'met' || !named) bad.push(`${route} ${program} ${r.id}: ${code} ${status} + ${got.missing} -> ${after}, pending ${got.pending}`);
      }
    }
  }
  assert.deepEqual(bad.slice(0, 5), []);
});

test('a requirement with a lab is only met outright by courses that include one', () => {
  const bad = Object.values(reqs).flatMap((q) => q.requirements.filter((r) => /\blab/i.test(r.label))
    .flatMap((r) => r.options.filter((o) => !o.doubt && !o.courses.some((c) => /[LC]$/.test(c))).map((o) => `${q.program} ${r.id} ${o.courses}`)));
  assert.deepEqual(bad, []);
});

test('every course code the page offers survives the input normalisation', () => {
  const bad = Object.values(pairs).flatMap((p) => [...Object.keys(p.courses), ...p.rows.flatMap((r) => r.src)].filter((c) => E.norm(c) !== c).map((c) => `${p.origin} ${c}`));
  assert.deepEqual([...new Set(bad)].slice(0, 5), []);
});

test('Broward accounting grade conditions travel with the courses they govern', () => {
  const r = run('broward__uf', 'uf__warrington-business', 'ACG2001');
  for (const id of ['ACG2021', 'ACG2071']) {
    const notes = byId(r, id).conditions;
    assert.ok(notes.length && notes.every((n) => /grade/i.test(n.text) && /^https:\/\/catalog\.broward\.edu/.test(n.url) && /^\d{4}-\d\d-\d\d$/.test(n.observed_on)), id);
  }
  assert.ok(r.next.conditions.length);
  assert.equal(byId(run('fscj__uf', 'uf__warrington-business', 'ACG2021'), 'ACG2021').conditions.length, 0);
});

test('an exact published posting is preferred over an equal numbering-rule match', () => {
  const q = run('valencia__usf', 'usf__biology', 'BSC1010C').requirements.find((x) => x.id === 'BSC2010');
  assert.deepEqual([...q.destination_courses], ['BSC1010C']);
});

test('a two-course equivalency never reads as two direct equivalents', () => {
  const r = run('broward__uf', 'uf__warrington-business', 'ACG2001', 'ACG2011');
  for (const code of ['ACG2001', 'ACG2011']) {
    assert.equal(course(r, code).outcome, 'together');
    assert.equal(course(r, code).partners.length, 1);
  }
});

test('a combined course counted for a lecture-and-lab requirement says how', () => {
  const q = byId(run('fscj__usf', 'usf__biology', 'BSC2010C'), 'BSC2010');
  assert.match(q.basis, /lab/i);
  assert.match(q.basis, /statewide/i);
});

test('every program carries its published application conditions', () => {
  for (const [key, q] of Object.entries(reqs)) assert.ok(q.apply && q.apply.length, key);
  assert.match(reqs['usf__biology'].apply.join(' '), /3 of/);
  assert.match(reqs['usf__computer-science'].apply.join(' '), /in progress/);
  assert.match(reqs['uf__clas-biology-bs'].apply.join(' '), /Spring 2027/);
});

test('a code the program page names is not credited to the numbering rule', () => {
  assert.equal(course(run('miami-dade__usf', 'usf__computer-science', 'COP2224'), 'COP2224').outcome === 'rule', false);
  const fake = run('fscj__usf', 'usf__computer-science', 'COP2800');
  assert.notEqual(course(fake, 'COP2800').outcome, 'rule');
  assert.ok(byId(fake, 'COP2510').parts.every((p) => !p.row || p.row.kind !== 'rule' || p.row.exact));
});

test('a match the audit cannot confirm is never shown as partial progress', () => {
  const a = byId(run('miami-dade__usf', 'usf__biology', 'CHM1045'), 'CHM2045');
  assert.equal(a.state, 'confirm');
  assert.match(a.why, /disagree/);
  assert.ok(a.parts.some((p) => p.code === 'CHM2045L' && p.state === 'none'), 'the part with no course is still named');
  const b = byId(run('fscj__uf', 'uf__clas-biology-ba', 'CHM1030C'), 'CHM-SEQ');
  assert.equal(b.state, 'confirm');
});

test('partial means completed, supported coursework; anything else says so', () => {
  const pending = (route, program, code) => E.audit(pairs[route], reqs[program], { courses: [{ code, status: 'in_progress' }] });
  const r = byId(pending('broward__uf', 'uf__warrington-business', 'ACG2001'), 'ACG2021');
  assert.equal(r.state, 'partial');
  assert.equal(r.started, true);
  assert.equal(byId(run('broward__uf', 'uf__warrington-business', 'ACG2001'), 'ACG2021').started, false);
  // sweep every single course on every route and program
  for (const [route, pair] of Object.entries(pairs)) {
    for (const [key, q] of Object.entries(reqs)) {
      if (!key.startsWith(`${route.split('__')[1]}__`)) continue;
      // only a course that maps to one of the program's courses can move a requirement
      const wanted = new Set(q.requirements.flatMap((x) => x.options.flatMap((o) => o.courses)));
      for (const code of new Set(pair.rows.filter((row) => row.tgt.some((t) => wanted.has(t))).flatMap((row) => row.src))) {
        for (const status of ['completed', 'in_progress']) {
          for (const x of E.audit(pair, q, { courses: [{ code, status }] }).requirements) {
            if (x.state !== 'partial') continue;
            const supported = x.parts.some((p) => p.row && !['none', 'confirm'].includes(p.state));
            assert.ok(supported, `${route} ${key} ${code}: partial on nothing confirmed`);
            assert.equal(x.started, status === 'in_progress', `${route} ${key} ${code} ${status}`);
          }
        }
      }
    }
  }
});

test('application conditions state who each rule applies to', () => {
  const text = (key) => reqs[key].apply.join(' ');
  for (const key of ['usf__computer-science', 'usf__biology', 'usf__accounting', 'usf__finance']) {
    assert.match(text(key), /Florida College System/, key);
    assert.ok(reqs[key].apply_sources.some((s) => /academic-requirements/.test(s.url) && s.observed_on), key);
  }
  for (const key of ['usf__computer-science', 'usf__biology']) assert.match(text(key), /below 60 credits/, key);
  assert.match(text('usf__computer-science'), /SAT math/);
  assert.doesNotMatch(text('usf__computer-science'), /needs at least a 2\.50/);
  for (const key of ['uf__clas-biology-ba', 'uf__clas-biology-bs', 'uf__clas-computer-science']) {
    assert.match(reqs[key].apply[0], /AA degree/, key);
    assert.match(text(key), /half/, key);
    assert.doesNotMatch(text(key), /90 or more/, key); // UF's page does not state that limit for state college applicants
  }
  assert.match(text('uf__cise-computer-science'), /AA degree/);
  assert.match(text('uf__warrington-business'), /other two in progress/);
  assert.match(text('uf__warrington-business'), /dual enrollment/);
});

test('the data check rejects an unofficial source or an impossible date', () => {
  const os = require('node:os');
  const { spawnSync } = require('node:child_process');
  const root = path.join(__dirname, '..');
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'validate-'));
  for (const d of ['data', 'scripts']) fs.cpSync(path.join(root, d), path.join(tmp, d), { recursive: true });
  const file = path.join(tmp, 'data', 'equivalency', 'usf', 'broward.jsonl');
  const original = fs.readFileSync(file, 'utf8');
  const check = (patch) => {
    const [head, ...rest] = original.split('\n');
    fs.writeFileSync(file, [JSON.stringify({ ...JSON.parse(head), ...patch }), ...rest].join('\n'));
    return spawnSync('python3', [path.join(tmp, 'scripts', 'validate_data.py')], { encoding: 'utf8' }).status;
  };
  assert.equal(check({}), 0, 'the unchanged copy passes');
  assert.notEqual(check({ source_url: 'https://example.invalid/synthetic' }), 0);
  assert.notEqual(check({ observed_on: '2099-12-31' }), 0);
  assert.notEqual(check({ observed_on: '2026-99-99' }), 0);
  fs.rmSync(tmp, { recursive: true, force: true });
});
