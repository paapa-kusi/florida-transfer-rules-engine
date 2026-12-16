/* Question box: a strict contract, not a language model.
 * It answers only a short question that names one supported college, UF or USF, one supported program and an exact course code,
 * written with words from a closed list. Any other word, number or punctuation mark (a grade, a year, "not", "taking", an
 * unsupported major, a parenthesis) means it declines and points to the menus. There are no phrasing rules to keep extending.
 *   data = { manifest, pairs, reqs, catalog }  (the shipped bundle)
 */
(function (root) {
  'use strict';
  const E = root.TPAEngine || (typeof require !== 'undefined' ? require('./engine.js') : null);

  const COLLEGES = [
    ['fscj', /\bflorida state college at jacksonville\b|\bflorida state college\b|\bfscj\b/g],
    ['santa-fe', /\bsanta fe college\b|\bsanta fe\b/g],
    ['broward', /\bbroward college\b|\bbroward\b/g],
    ['valencia', /\bvalencia college\b|\bvalencia\b/g],
    ['miami-dade', /\bmiami[ -]dade college\b|\bmiami[ -]dade\b|\bmdc\b/g],
  ];
  const DESTS = [
    ['usf', /\buniversity of south florida\b|\busf\b/g],
    ['uf', /\buniversity of florida\b|\buf\b/g],
  ];
  // Longest phrases first. "UF computer science" and "UF biology" name two programs each, so they are not accepted on their own.
  const PROGRAMS = {
    uf: [
      ['cise-computer-science', /\bcise computer science\b|\bcise cs\b|\bcomputer science cise\b|\bcs cise\b|\bcise\b/g],
      ['clas-computer-science', /\bclas computer science\b|\bclas cs\b|\bcomputer science clas\b|\bcs clas\b/g],
      ['clas-biology-ba', /\b(?:clas )?biology ba\b|\bba (?:in )?biology\b|\bclas ba (?:in )?biology\b/g],
      ['clas-biology-bs', /\b(?:clas )?biology bs\b|\bbs (?:in )?biology\b|\bclas bs (?:in )?biology\b/g],
      ['warrington-business', /\bwarrington business\b|\bbusiness administration\b|\bwarrington\b|\bbusiness\b|\bfinance\b|\bmarketing\b|\bmanagement\b|\binformation systems\b/g],
    ],
    usf: [
      ['accounting', /\baccounting\b|\baccountancy\b/g],
      ['finance', /\bfinance\b/g],
      ['computer-science', /\bcomputer science\b|\bcs\b/g],
      ['biology', /\bbiology bs\b|\bbs (?:in )?biology\b|\bbiology\b/g],
    ],
  };
  const words = (s) => new Set(s.split(' '));
  // Everything a question may say besides the college, university, program and course codes.
  const FILLER = words(
    'i i\'m i\'ve my we it is are do does did can will has have had a an the this that these them they both and plus also '
    + 'took taken completed passed finished count counts counted transfer transfers transferring transferred accept accepts accepted '
    + 'applies applying as for to at from in into of toward towards satisfy satisfies satisfied meet meets met '
    + 'requirement requirements prerequisite prerequisites prereq prereqs college university course courses class classes credit '
    + 'program major degree what');
  const I_NEIGHBORS = words('i\'m i\'ve took taken have had completed passed finished did do can will am transfer');
  const AFFIRMING = ['equivalent', 'credit_gap', 'bundle_complete'];

  const norm = (s) => String(s).toUpperCase().replace(/[^A-Z0-9]/g, '');

  /** Every code the sending college's catalog or its equivalency rows carry. */
  function codesFor(data, origin, pair) {
    const set = new Set((data.catalog && data.catalog[origin] && data.catalog[origin].codes) || []);
    for (const r of pair.rows) for (const c of r.src) set.add(c);
    return set;
  }

  /** The question as a structured query, or null when it is outside the contract. */
  function parse(text) {
    let t = String(text).toLowerCase().replace(/[‘’]/g, '\'').replace(/\s+/g, ' ').trim();
    if (!t || t.length > 300 || /[^a-z0-9 ?.,'!&+\/-]/.test(t)) return null;
    const take = (patterns, mark) => {
      const ids = new Set();
      for (const [id, re] of patterns) t = t.replace(re, () => { ids.add(id); return ` ${mark} `; });
      return [...ids];
    };
    const colleges = take(COLLEGES, '#college');
    const dests = take(DESTS, '#dest');
    // "warrington business" names UF by itself
    if (!dests.length && /\bwarrington\b/.test(t)) dests.push('uf');
    if (colleges.length !== 1 || dests.length !== 1) return null;
    const courses = [];
    t = t.replace(/\b([a-z]{3})[ -]?(\d{4}[a-z]?)\b/g, (m, p, n) => { courses.push(norm(p + n)); return ' #course '; });
    if (!courses.length) return null;
    const programs = take(PROGRAMS[dests[0]], '#program');
    if (programs.length !== 1) return null;
    const tokens = t.replace(/[?.,!&+\/-]/g, ' , ').split(' ').filter(Boolean);
    const said = tokens.filter((w) => w !== ',');
    for (let k = 0; k < said.length; k += 1) {
      const w = said[k]; const before = said[k - 1] || ''; const after = said[k + 1] || '';
      if (w[0] !== '#' && !FILLER.has(w)) return null;
      // "I" is the student only next to a verb: "MAC 2311 I" would be a grade
      if (w === 'i' && !I_NEIGHBORS.has(before) && !I_NEIGHBORS.has(after)) return null;
      // a code used as the goal ("count as CGS 2531", "satisfy ACG 2021") or as a course in progress ("in ACG 2021") is not a course taken
      if (w === '#course' && (['as', 'for', 'to', 'in', 'into', 'toward', 'towards', 'satisfy', 'satisfies', 'meet', 'meets', 'the'].includes(before)
        || /^(?:requirement|requirements|prerequisite|prerequisites|prereq|prereqs)$/.test(after))) return null;
      // direction: "from <college>", "to <university>", never the reverse
      if (w === '#college' && ['to', 'into', 'toward', 'towards'].includes(before)) return null;
      if (w === '#dest' && before === 'from') return null;
      // "I will have taken", "I have to take": not completed yet
      if ((w === 'have' && (before === 'will' || after === 'to')) || (w === 'has' && after === 'to')) return null;
    }
    return { origin: colleges[0], destination: dests[0], program: programs[0], courses: [...new Set(courses)] };
  }

  const blank = { origin: null, destination: null, program: null, courses: [], targets: [], missing: [], credit_delta: null, requirements: null };
  const abstain = (reason, extra) => Object.assign({}, blank, { disposition: 'abstain', abstain_reason: reason, sources: [] }, extra || {});

  /** The requirement whose option is exactly these courses ("CHM-SEQ", "ACG2021"): the thing a student actually needs to complete. */
  function requirementIdFor(req, targets) {
    const r = req.requirements.find((q) => q.options.some((o) => o.courses.length === targets.length && o.courses.every((c) => targets.includes(c))));
    return r ? [r.id] : null;
  }

  function lookupRows(pair, code) {
    const exact = pair.rows.filter((r) => r.src.includes(code));
    if (exact.length) return exact;
    // the college's catalog code carries a combined-section "C" the UF matrix omits (or the other way round): same course
    const alt = /C$/.test(code) ? code.slice(0, -1) : code + 'C';
    return pair.destination === 'uf' ? pair.rows.filter((r) => r.src.includes(alt) && r.kind === 'tracking') : exact;
  }

  /** How the published rows post these courses for this program. */
  function decide(pair, req, program, codes, asOf) {
    const have = new Set(codes);
    const per = codes.map((code) => ({ code, rows: lookupRows(pair, code).filter((r) => (!r.prog || r.prog === program) && E.active(r, asOf)) }));
    for (const p of per) {
      const bundle = p.rows.find((r) => r.st === 'equivalent' && r.src.length > 1);
      if (!bundle) continue;
      const missing = bundle.src.filter((c) => !have.has(c));
      return { disposition: missing.length ? 'bundle_partial' : 'bundle_complete', targets: requirementIdFor(req, bundle.tgt) || bundle.tgt, missing, rows: [bundle] };
    }
    const single = per.flatMap((p) => p.rows.filter((r) => r.src.length === 1 && r.kind !== 'rule'));
    const sig = (r) => (r.st === 'no_equivalent' ? 'NONE' : `${r.kind === 'elective' ? 'E' : 'C'}:${r.tgt.join('+')}`);
    if (per.some((p) => new Set(p.rows.filter((r) => r.src.length === 1 && r.kind !== 'rule').map(sig)).size > 1)) return { disposition: 'conflicting_records' };
    let eqCode = null; let eq = null;
    for (const p of per) {
      const hit = p.rows.find((r) => r.st === 'equivalent' && r.kind !== 'elective');
      if (hit) { eqCode = p.code; eq = hit; break; }
    }
    if (eq) {
      if (per.some((p) => p.rows.some((r) => r.st === 'no_equivalent'))) return { disposition: 'conflicting_records' };
      const sc = (pair.courses[eqCode] || pair.courses[eqCode.replace(/C$/, '')] || pair.courses[eqCode + 'C'] || {}).c;
      const tc = eq.tc != null ? eq.tc : requirementCredits(req, eq.tgt);
      const delta = sc != null && tc != null ? tc - sc : null;
      return { disposition: delta > 0 ? 'credit_gap' : 'equivalent', targets: eq.tgt, missing: [], credit_delta: delta, rows: [eq] };
    }
    const elective = single.find((r) => r.kind === 'elective');
    if (elective) return { disposition: 'elective_only', targets: elective.tgt, missing: [], rows: [elective] };
    const none = single.find((r) => r.st === 'no_equivalent');
    if (none) return { disposition: 'no_equivalent', targets: [], missing: [], rows: [none] };
    return { disposition: 'not_listed', targets: [], missing: [], rows: [] };
  }

  function requirementCredits(req, targets) {
    const r = req.requirements.find((q) => q.options[0].courses.length === targets.length && q.options[0].courses.every((c) => targets.includes(c)));
    return r && r.credits != null ? r.credits : null;
  }

  /** Each answer carries the official pages it rests on and the date they were read. */
  function sourcesFor(rows, req) {
    const list = rows.filter((r) => r && r.url).map((r) => ({ url: r.url, observed: r.obs }));
    if (!list.length) list.push({ url: req.source_url, observed: req.observed_on });
    return [...new Map(list.map((s) => [s.url, s])).values()];
  }

  function ask(data, text, opts = {}) {
    const asOf = opts.asOf || new Date().toISOString().slice(0, 10);
    const q = parse(text);
    if (!q) return abstain('outside_contract');
    const pair = data.pairs[`${q.origin}__${q.destination}`];
    const req = data.reqs[`${q.destination}__${q.program}`];
    if (!pair || !req) return abstain('outside_contract');
    const known = codesFor(data, q.origin, pair);
    const route = { origin: q.origin, destination: q.destination, program: q.program };
    // UF matches a catalog "ACG 2021C" to its matrix "ACG 2021" (see lookupRows), so either spelling is the same course there
    const there = (c) => known.has(c) || (q.destination === 'uf' && known.has(/C$/.test(c) ? c.slice(0, -1) : c + 'C'));
    if (!q.courses.every(there)) return abstain('unknown_course', route);
    const base = Object.assign({}, blank, route, { courses: q.courses, abstain_reason: null, course_statuses: q.courses.map((code) => ({ code, status: 'completed', grade: null })) });
    const audit = E.audit(pair, req, { courses: q.courses.map((code) => ({ code, status: 'completed' })), asOf });

    const oneBundle = pair.rows.some((r) => r.src.length > 1 && (!r.prog || r.prog === q.program) && q.courses.every((c) => r.src.includes(c)));
    if (q.courses.length > 1 && !oneBundle) {
      const rows = audit.requirements.filter((r) => r.state !== 'none' && r.state !== 'unmapped').map((r) => r.via);
      return Object.assign(base, { disposition: 'program_status', requirements: Object.fromEntries(audit.requirements.map((r) => [r.id, r.state])), sources: sourcesFor(rows, req) });
    }

    const d = decide(pair, req, q.program, q.courses, asOf);
    if (d.disposition === 'conflicting_records') return abstain('conflicting_records', Object.assign({ courses: q.courses }, route));
    const sources = sourcesFor(d.rows, req);
    if (AFFIRMING.includes(d.disposition)) {
      // a real equivalency the program never lists is not a "yes" to "does it count"
      const listed = new Set(req.requirements.flatMap((r) => [r.id, ...r.options.flatMap((o) => o.courses)]));
      if (!d.targets.some((x) => listed.has(x))) return Object.assign(base, { disposition: 'not_a_prerequisite', targets: d.targets, sources });
      // one half of a lecture + lab requirement is not the requirement
      const touched = audit.requirements.filter((r) => r.state !== 'none' && r.state !== 'unmapped');
      if (touched.length && touched.every((r) => r.state === 'partial')) {
        return Object.assign(base, { disposition: 'bundle_partial', targets: [touched[0].id], missing: touched[0].missing, sources });
      }
    }
    return Object.assign(base, { targets: d.targets, missing: d.missing, credit_delta: d.credit_delta == null ? null : d.credit_delta, disposition: d.disposition, row: d.rows[0], sources });
  }

  const api = { ask, parse, norm };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.TPAAsk = api;
})(typeof window !== 'undefined' ? window : globalThis);
