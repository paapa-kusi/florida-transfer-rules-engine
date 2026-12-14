/* Deterministic transfer-audit engine. Pure functions, no I/O, no model calls.
 * Inputs are the bundled, cited data files; the output is a locked set of facts (status, bundle progress,
 * credit-hour difference, citations) that the UI formats. Works in the browser (window.TPAEngine) and Node.
 *
 * pair  = { origin, destination, rows: [row], courses: { CODE: { n: name, c: credits } } }
 * row   = { id, src: [CODE], tgt: [CODE], sc, tc, st: 'equivalent'|'no_equivalent', kind: 'course'|'elective'|'tracking',
 *           prog: slug|null, from, to, url, obs, note }
 * req   = { destination, program, label, requirements: [{ id, label, options: [{ courses: [CODE] }], credits, min_grade, url }] }
 */
(function (root) {
  'use strict';
  const RANK = { met: 3, in_progress: 2, partial: 1, none: 0 };
  const STATE_OF = ['none', 'partial', 'in_progress', 'met'];

  const norm = (v) => String(v || '').toUpperCase().replace(/[^A-Z0-9]/g, '');
  const sum = (xs) => xs.reduce((a, b) => a + (Number(b) || 0), 0);

  function active(row, asOf) {
    return (!row.from || row.from <= asOf) && (!row.to || row.to >= asOf);
  }

  /** How much of `row.src` the student has: 'met' | 'in_progress' | 'partial' | 'none'. */
  function coverage(row, have) {
    const present = row.src.filter((c) => have.has(c));
    if (!present.length) return { state: 'none', missing: row.src.slice() };
    const missing = row.src.filter((c) => !have.has(c));
    const pending = present.some((c) => have.get(c) === 'in_progress');
    const state = missing.length ? 'partial' : pending ? 'in_progress' : 'met';
    return { state, missing };
  }

  function indexByTarget(rows, program, asOf) {
    const byTarget = new Map();
    for (const row of rows) {
      if (row.st !== 'equivalent' || row.kind === 'elective' || (row.prog && row.prog !== program)) continue;
      if (!active(row, asOf)) continue;
      for (const t of row.tgt) {
        if (!byTarget.has(t)) byTarget.set(t, []);
        byTarget.get(t).push(row);
      }
    }
    return byTarget;
  }

  /** Best way (row) to satisfy one destination course from the student's list. */
  function bestForCourse(code, byTarget, have) {
    let best = null;
    for (const row of byTarget.get(code) || []) {
      const cov = coverage(row, have);
      const score = RANK[cov.state] * 100 - cov.missing.length;
      if (!best || score > best.score) best = { row, cov, score };
    }
    return best;
  }

  function evaluateOption(option, byTarget, have) {
    const parts = option.courses.map((code) => ({ code, best: bestForCourse(code, byTarget, have) }));
    const ranks = parts.map((p) => (p.best ? RANK[p.best.cov.state] : 0));
    const all = (min) => ranks.every((r) => r >= min);
    const state = all(RANK.met) ? 'met' : all(RANK.in_progress) ? 'in_progress' : ranks.some((r) => r > 0) ? 'partial' : 'none';
    return { parts, state, available: parts.every((p) => p.best), score: sum(ranks) };
  }

  function creditNote(rows, requiredCredits, courses) {
    const srcCodes = [...new Set(rows.flatMap((r) => r.src))];
    const known = srcCodes.map((c) => (courses[c] && courses[c].c != null ? courses[c].c : null));
    const target = requiredCredits != null ? requiredCredits : (rows.every((r) => r.tc != null) ? sum(rows.map((r) => r.tc)) : null);
    if (target == null) return null;
    // Sending credit hours count only when verified against the college catalog (see build_audit_data.py).
    if (known.some((c) => c == null)) return { source: null, target, delta: null, courses: srcCodes, verified: false };
    const source = sum(known);
    return { source, target, delta: target - source, courses: srcCodes, verified: true };
  }

  function evaluateRequirement(req, byTarget, have, pair) {
    const options = req.options.map((o) => evaluateOption(o, byTarget, have));
    const best = options.reduce((a, b) => (b.score > a.score ? b : a), options[0]);
    const state = options.some((o) => o.available) ? best.state : 'unmapped';
    const parts = best.parts.map((p) => ({
      code: p.code, state: p.best ? p.best.cov.state : 'none', row: p.best ? p.best.row : null,
      missing: p.best ? p.best.cov.missing : [],
    }));
    const first = parts.find((p) => p.state !== 'none') || parts[0];
    const rows = [...new Map(parts.filter((p) => p.row).map((p) => [p.row.id, p.row])).values()];
    const complete = parts.every((p) => p.state === 'met' || p.state === 'in_progress');
    return {
      id: req.id, label: req.label, state, min_grade: req.min_grade || null, url: req.url || null, notes: req.notes || null,
      destination_courses: best.parts.map((p) => p.code), parts,
      via: first && first.state !== 'none' ? first.row : null,
      // every part still short (a lecture done but its lab missing), not only the first part touched
      missing: [...new Set(parts.filter((p) => p.state !== 'met' && p.state !== 'in_progress').flatMap((p) => p.missing).concat(first ? first.missing : []))],
      candidates: rows,
      credit: complete && state === 'met' ? creditNote(rows, req.credits, pair.courses) : null,
      bundle: first && first.row && first.row.src.length > 1 ? { size: first.row.src.length, done: first.row.src.length - first.missing.length } : null,
    };
  }

  /** Disposition of each course the student typed, against the destination (any program). */
  function courseOutcomes(entries, rows, programs, asOf) {
    return entries.map(({ code, status }) => {
      const hits = rows.filter((r) => r.src.includes(code) && active(r, asOf) && (!r.prog || programs.includes(r.prog)));
      const eq = hits.filter((r) => r.st === 'equivalent' && r.kind !== 'elective');
      const el = hits.filter((r) => r.kind === 'elective');
      const no = hits.filter((r) => r.st === 'no_equivalent');
      const outcome = eq.length ? 'equivalent' : el.length ? 'elective' : no.length ? 'no_equivalent' : 'not_listed';
      return { code, status, outcome, rows: (eq.length ? eq : el.length ? el : no).slice(0, 3) };
    });
  }

  function audit(pair, req, input) {
    const t0 = typeof performance !== 'undefined' ? performance.now() : Date.now();
    const asOf = input.asOf || new Date().toISOString().slice(0, 10);
    const have = new Map();
    // UF's Warrington matrix lists some colleges' courses without the combined-section "C" the college catalog carries (FSCJ CGS 1100C, Valencia ACG 2071C): same course
    const trackSrc = new Set(pair.rows.filter((r) => r.kind === 'tracking').flatMap((r) => r.src));
    const anySrc = new Set(pair.rows.flatMap((r) => r.src));
    const same = (code) => {
      if (anySrc.has(code) || !/^[A-Z]{3}\d{4}C?$/.test(code)) return code;
      const alt = /C$/.test(code) ? code.slice(0, -1) : code + 'C';
      return trackSrc.has(alt) ? alt : code;
    };
    for (const c of input.courses || []) {
      const code = same(norm(c.code));
      if (code && have.get(code) !== 'completed') have.set(code, c.status === 'in_progress' ? 'in_progress' : 'completed');
    }
    // a typed grade below a requirement's minimum grade means that course does not count toward that requirement
    const GR = { A: 4, B: 3, C: 2, D: 1 };
    // a pass/fail or satisfactory mark (S, P, U ...) has no letter value: it cannot show a minimum letter grade was earned
    const gv = (g) => (g ? (GR[String(g)[0]] == null ? -1 : GR[g[0]] + (g[1] === '+' ? 0.3 : g[1] === '-' ? -0.3 : 0)) : null);
    const gradeOf = new Map();
    for (const c of input.courses || []) if (c.grade && gv(c.grade) != null) gradeOf.set(same(norm(c.code)), gv(c.grade));
    const haveFor = (r) => {
      const need = r.min_grade ? gv(r.min_grade) : null;
      if (need == null || !gradeOf.size) return have;
      const h = new Map(have);
      for (const [code, g] of gradeOf) if (g < need - 1e-9) h.delete(code);
      return h;
    };
    const entries = [...have].map(([code, status]) => ({ code, status }));
    const byTarget = indexByTarget(pair.rows, req.program, asOf);
    const requirements = req.requirements.map((r) => evaluateRequirement(r, byTarget, haveFor(r), pair));
    const tally = (s) => requirements.filter((r) => r.state === s).length;
    const result = {
      asOf, origin: pair.origin, destination: pair.destination, program: req.program,
      requirements, courses: courseOutcomes(entries, pair.rows, [req.program], asOf),
      summary: { total: requirements.length, met: tally('met'), in_progress: tally('in_progress'), partial: tally('partial'), not_started: tally('none'), unmapped: tally('unmapped') },
    };
    result.next = nextStep(result);
    result.ms = (typeof performance !== 'undefined' ? performance.now() : Date.now()) - t0;
    return result;
  }

  function nextStep(result) {
    const todo = result.requirements.find((r) => r.state === 'partial')
      || result.requirements.find((r) => r.state === 'none')
      || result.requirements.find((r) => r.state === 'unmapped');
    if (!todo) return null;
    return { requirement: todo.id, state: todo.state, missing: todo.missing, candidates: todo.candidates };
  }

  const api = { audit, norm, coverage, active };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.TPAEngine = api;
})(typeof window !== 'undefined' ? window : globalThis);
