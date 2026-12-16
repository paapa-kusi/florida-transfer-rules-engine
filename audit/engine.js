/* Deterministic transfer-audit engine. Pure functions, no I/O, no model calls.
 * Inputs are the bundled, cited data files; the output is a locked set of facts (status, bundle progress,
 * credit-hour difference, citations) that the UI formats. Works in the browser (window.TPAEngine) and Node.
 *
 * pair  = { origin, destination, rows: [row], courses: { CODE: { n: name, c: credits } } }
 * row   = { id, src: [CODE], tgt: [CODE], sc, tc, st: 'equivalent'|'no_equivalent', kind: 'course'|'elective'|'tracking'|'rule',
 *           prog: slug|null, inf: true when a "C" course was assumed to match, from, to, url, obs, note }
 * req   = { destination, program, label, requirements: [{ id, label, options: [{ courses: [CODE], credits }], min_grade, url }] }
 */
(function (root) {
  'use strict';
  // 'confirm' = a match exists but rests on an assumption or on records that disagree: never counted as met
  const RANK = { met: 4, in_progress: 3, confirm: 2, partial: 1, none: 0 };

  const norm = (v) => String(v || '').toUpperCase().replace(/[^A-Z0-9]/g, '');
  const sum = (xs) => xs.reduce((a, b) => a + (Number(b) || 0), 0);
  const show = (code) => code.replace(/^([A-Z]+)(\d.*)$/, '$1 $2');
  const list = (codes) => codes.map(show).join(' + ');
  /** Statewide numbering identity: prefix and last three digits (ACG 2001 and ACG 1001 are the same course). */
  const family = (code) => code.replace(/^([A-Z]{3})\d(\d{3}).*$/, '$1$2');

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

  /** UF's matrix sometimes carries a course without the "C" the college catalog has (or the reverse): an assumed match, kept as its own row. */
  function suffixRows(rows) {
    const listed = new Set(rows.flatMap((r) => r.src));
    return rows.filter((r) => r.kind === 'tracking').flatMap((r) => r.src.flatMap((code) => {
      const other = code.endsWith('C') ? code.slice(0, -1) : `${code}C`;
      return listed.has(other) ? [] : [{ ...r, id: `${r.id}~${other}`, src: r.src.map((c) => (c === code ? other : c)), inf: true }];
    }));
  }

  /** Why a row cannot be taken at its word, decided once for the cards, the course table and the totals. */
  function doubts(rows, req) {
    const published = new Map(); // code -> distinct single-course postings by the source itself
    for (const r of rows) {
      if (r.kind === 'rule' || r.src.length !== 1) continue;
      const posting = r.st === 'no_equivalent' ? 'no equivalent course' : `${r.kind === 'elective' ? 'elective credit as ' : ''}${list([...r.tgt].sort())}`;
      published.set(r.src[0], (published.get(r.src[0]) || new Set()).add(posting));
    }
    const counted = new Set(rows.filter((r) => r.kind === 'rule').flatMap((r) => r.src));
    const disagree = new Map();
    for (const [code, postings] of published) {
      if (postings.size > 1) disagree.set(code, `The published records disagree about ${show(code)}: ${[...postings].join('; ')}.`);
      else if (postings.has('no equivalent course') && counted.has(code)) disagree.set(code, `The published records disagree about ${show(code)}: the lookup shows no equivalent course, but the numbering rule would count it.`);
    }
    // the program list names two lecture courses together, yet a single posting maps one of them alone onto another course
    const halves = new Map();
    for (const q of req.requirements) {
      for (const o of q.options) {
        if (o.courses.length < 2 || o.courses.some((c) => c.endsWith('L'))) continue;
        for (const part of o.courses) halves.set(family(part), { pair: o.courses, targets: new Set(q.options.flatMap((x) => x.courses)) });
      }
    }
    const doubt = (row) => {
      for (const c of row.src) if (disagree.has(c)) return disagree.get(c);
      if (row.inf) return `This assumes a "C" (combined or lab section) course is the same statewide-numbered course. No official page says so for ${list(row.src)}.`;
      if (row.kind !== 'rule' && row.kind !== 'elective' && row.src.length === 1) {
        const half = halves.get(family(row.src[0]));
        if (half && row.tgt.some((t) => half.targets.has(t) && family(t) !== family(row.src[0]))) {
          return `The lookup posts ${show(row.src[0])} alone as ${list(row.tgt)}, but the program's prerequisite list names ${list(half.pair)} together.`;
        }
      }
      return null;
    };
    return { doubt, disagree };
  }

  function indexByTarget(rows) {
    const byTarget = new Map();
    for (const row of rows) {
      if (row.st !== 'equivalent' || row.kind === 'elective') continue;
      for (const t of row.tgt) {
        if (!byTarget.has(t)) byTarget.set(t, []);
        byTarget.get(t).push(row);
      }
    }
    return byTarget;
  }

  /** Best way (row) to satisfy one destination course from the student's list. */
  function bestForCourse(code, byTarget, have, doubt, gone) {
    let best = null;
    for (const row of byTarget.get(code) || []) {
      const cov = coverage(row, have);
      const why = doubt(row);
      const state = why && RANK[cov.state] > RANK.confirm ? 'confirm' : cov.state;
      const unlisted = cov.missing.filter(gone);
      // between equal matches, the source's own posting beats the numbering rule
      const score = RANK[state] * 100 - cov.missing.length - (why || unlisted.length ? 10 : 0) - (row.kind === 'rule' ? 0.1 : 0);
      if (!best || score > best.score) best = { row, state, why, unlisted, missing: cov.missing, score };
    }
    return best;
  }

  /** Why taking the listed courses would not finish this part, or null when it would. */
  function problem({ code, best }) {
    if (!best) return `There is no published match for ${show(code)} from your college.`;
    if (RANK[best.state] >= RANK.in_progress) return null;
    if (best.why) return best.why;
    return best.unlisted.length ? `${list(best.unlisted)} is not in your college's current catalog.` : null;
  }

  function evaluateOption(option, byTarget, have, doubt, gone) {
    const parts = option.courses.map((code) => {
      const best = bestForCourse(code, byTarget, have, doubt, gone);
      // an option no cited source supports outright is never more than 'confirm'
      const capped = best && option.doubt ? { ...best, why: best.why || option.doubt, state: RANK[best.state] > RANK.confirm ? 'confirm' : best.state } : best;
      return { code, best: capped };
    });
    const ranks = parts.map((p) => (p.best ? RANK[p.best.state] : 0));
    const state = ['met', 'in_progress', 'confirm'].find((s) => ranks.every((r) => r >= RANK[s])) || (ranks.some((r) => r > 0) ? 'partial' : 'none');
    const problems = [...new Set(parts.map(problem).filter(Boolean))];
    const posted = parts.every((p) => p.best && p.best.row.kind !== 'rule');
    // supported = a course the student has that matches without any doubt, by status
    const supported = (status) => parts.some((p) => p.best && !p.best.why && p.best.state !== 'none' && p.best.row.src.some((c) => have.get(c) === status));
    const solid = supported('completed') ? 2 : supported('in_progress') ? 1 : 0;
    return { parts, state, solid, problems, posted, note: option.note, credits: option.credits, available: parts.every((p) => p.best), share: sum(ranks) / ranks.length };
  }

  /** Furthest state first (among partial ones, confirmed coursework), then one this college can complete, without doubt, then the larger share done. */
  const better = (a, b) => (RANK[a.state] - RANK[b.state] || (a.state === 'partial' && a.solid - b.solid) || a.available - b.available || !a.problems.length - !b.problems.length || a.share - b.share || a.posted - b.posted) > 0;

  function creditNote(rows, requiredCredits, courses) {
    const srcCodes = [...new Set(rows.flatMap((r) => r.src))];
    const known = srcCodes.map((c) => (courses[c] && courses[c].c != null ? courses[c].c : null));
    const target = requiredCredits;
    if (target == null) return null; // the destination's hours are not verified: compare nothing
    // Sending credit hours count only when verified against the college catalog (see build_audit_data.py).
    if (known.some((c) => c == null)) return { source: null, target, delta: null, courses: srcCodes, verified: false };
    const source = sum(known);
    return { source, target, delta: target - source, courses: srcCodes, verified: true };
  }

  function evaluateRequirement(req, byTarget, have, pair, doubt, gone) {
    const options = req.options.map((o) => evaluateOption(o, byTarget, have, doubt, gone));
    const best = options.reduce((a, b) => (better(b, a) ? b : a), options[0]);
    let state = options.some((o) => o.available) ? best.state : 'unmapped';
    // "partly met" means confirmed coursework: a doubted match asks advising, unfinished work says it is unfinished
    const started = state === 'partial' && best.solid === 1;
    if (state === 'partial' && !best.solid) state = 'confirm';
    const doubted = [...new Set(best.parts.filter((p) => p.best && p.best.why && p.best.state !== 'none').map((p) => p.best.why))];
    const parts = best.parts.map((p) => ({
      code: p.code, state: p.best ? p.best.state : 'none', row: p.best ? p.best.row : null,
      why: p.best && p.best.state === 'confirm' ? p.best.why : null, missing: p.best ? p.best.missing : [],
    }));
    const first = parts.find((p) => p.state !== 'none') || parts[0];
    const rows = [...new Map(parts.filter((p) => p.row).map((p) => [p.row.id, p.row])).values()];
    const bundleRow = first.row && first.row.src.length > 1 && first.state !== 'none' ? first.row : null;
    const inState = (s) => bundleRow.src.filter((c) => have.get(c) === s).length;
    return {
      id: req.id, label: req.label, state, started, min_grade: req.min_grade || null, url: req.url || null, notes: req.notes || null,
      destination_courses: best.parts.map((p) => p.code), parts,
      conditions: (pair.conditions || []).filter((c) => rows.some((r) => r.src.some((code) => c.courses.includes(code)))),
      pending: [...new Set(parts.flatMap((p) => (p.row && p.state !== 'none' ? p.row.src.filter((c) => have.get(c) === 'in_progress') : [])))],
      advise: (state === 'partial' || state === 'none') && best.problems.length ? best.problems.join(' ') : null,
      basis: state !== 'none' && state !== 'unmapped' && best.note ? best.note : null,
      why: state === 'confirm' ? doubted.join(' ') : null,
      via: first.state !== 'none' ? first.row : null,
      // every part still short (a lecture done but its lab missing), not only the first part touched
      missing: [...new Set(parts.filter((p) => RANK[p.state] < RANK.confirm).flatMap((p) => p.missing).concat(first.missing))],
      candidates: rows,
      credit: state === 'met' ? creditNote(rows, best.credits, pair.courses) : null,
      bundle: bundleRow ? { size: bundleRow.src.length, done: inState('completed'), ...(inState('in_progress') ? { pending: inState('in_progress') } : {}) } : null,
    };
  }

  /** The pages the course table rests on when a course appears in none of them. */
  function searched(rows, req) {
    const pages = new Map();
    for (const r of rows) if (!pages.has(r.url) || pages.get(r.url) < r.obs) pages.set(r.url, r.obs);
    return pages.size ? [...pages].map(([url, obs]) => ({ url, obs })) : [{ url: req.source_url, obs: req.observed_on }];
  }

  /** Disposition of each course the student typed: how the source posts it, kept apart from what the program list counts. */
  function courseOutcomes(entries, rows, req, have, doubt, disagree, results) {
    return entries.map(({ code, status }) => {
      const hits = rows.filter((r) => r.src.includes(code));
      const posted = hits.filter((r) => r.kind !== 'rule');
      const eq = posted.filter((r) => r.st === 'equivalent' && r.kind !== 'elective');
      const el = posted.filter((r) => r.kind === 'elective');
      const rule = hits.filter((r) => r.kind === 'rule');
      const complete = (r) => r.src.every((c) => have.has(c));
      const clean = (r) => complete(r) && !doubt(r);
      const needs = (r) => r.src.filter((c) => !have.has(c));
      const out = (outcome, found, extra) => ({ code, status, outcome, rows: found.slice(0, 4), ...extra });
      const counts = () => {
        const q = results.find((x) => x.parts.some((p) => p.row && p.state !== 'none' && p.row.src.includes(code)));
        const name = q && (q.label || list(q.destination_courses));
        if (q && (q.state === 'met' || q.state === 'in_progress')) return { note: `The program's prerequisite list counts it toward ${name}.` };
        const doubted = doubtful();
        if (doubted.note) return doubted;
        return q && q.state === 'partial' && q.missing.length ? { note: `Counts toward ${name} only together with ${list(q.missing)}.`, needs: q.missing, toward: q.id } : {};
      };
      // the table carries the same doubt as the card: it never promises what the card will not count
      const doubtful = () => {
        const q = results.find((x) => x.parts.some((p) => p.row && p.state !== 'none' && p.row.src.includes(code)));
        const why = q && (q.state === 'confirm' ? q.why : q.advise);
        return why ? { note: `Ask advising before you count on this for ${q.label || list(q.destination_courses)}. ${why}` } : {};
      };
      const counted = results.some((q) => (q.state === 'met' || q.state === 'in_progress') && q.parts.some((p) => p.row && p.row.src.includes(code)));
      const pending = (r) => (r.src.length > 1 && r.src.some((c) => have.get(c) === 'in_progress') ? { note: `Counts once ${list(r.src)} are all completed.` } : {});
      if (disagree.has(code)) return out('confirm', posted.length ? posted : rule, { why: disagree.get(code) });
      let r = eq.find(clean);
      // a row that needs several courses is one joint equivalency, never a direct one for each of them
      if (r && r.src.length > 1) return out('together', [r], { partners: r.src.filter((c) => c !== code), ...pending(r), ...doubtful() });
      if (r) return out('equivalent', [r], doubtful());
      if (el.length) return out('elective', el, counts());
      r = rule.find(clean);
      if (r) {
        const posting = eq.find((x) => complete(x) && doubt(x));
        return posting && !counted ? out('confirm', [posting, r], { why: doubt(posting) }) : out(r.exact ? 'named' : 'rule', [r], counts());
      }
      r = eq.concat(rule).find(complete);
      if (r) return out('confirm', [r], { why: doubt(r) });
      r = eq.concat(rule).find((x) => !doubt(x));
      if (r && !doubtful().note) return out('bundle', [r], { needs: needs(r) });
      r = eq.concat(rule)[0];
      if (r) return out('confirm', [r], { why: doubtful().note || doubt(r) });
      const none = posted.filter((x) => x.st === 'no_equivalent');
      if (none.length) return out('no_equivalent', none);
      return out('not_listed', [], { searched: searched(rows, req) });
    });
  }

  function audit(pair, req, input) {
    const t0 = typeof performance !== 'undefined' ? performance.now() : Date.now();
    const asOf = input.asOf || new Date().toISOString().slice(0, 10);
    const have = new Map();
    for (const c of input.courses || []) {
      const code = norm(c.code);
      if (code && have.get(code) !== 'completed') have.set(code, c.status === 'in_progress' ? 'in_progress' : 'completed');
    }
    const entries = [...have].map(([code, status]) => ({ code, status }));
    const listed = pair.rows.filter((r) => active(r, asOf) && (!r.prog || r.prog === req.program));
    const rows = listed.concat(suffixRows(listed));
    const { doubt, disagree } = doubts(rows, req);
    const byTarget = indexByTarget(rows);
    const offered = pair.offered ? new Set(pair.offered) : null;
    const gone = (code) => Boolean(offered) && !offered.has(code);
    const requirements = req.requirements.map((r) => evaluateRequirement(r, byTarget, have, pair, doubt, gone));
    const tally = (s) => requirements.filter((r) => r.state === s).length;
    const result = {
      asOf, origin: pair.origin, destination: pair.destination, program: req.program,
      requirements, courses: courseOutcomes(entries, rows, req, have, doubt, disagree, requirements),
      summary: { total: requirements.length, met: tally('met'), in_progress: tally('in_progress'), confirm: tally('confirm'), partial: tally('partial'), not_started: tally('none'), unmapped: tally('unmapped') },
    };
    result.next = nextStep(result);
    result.ms = (typeof performance !== 'undefined' ? performance.now() : Date.now()) - t0;
    return result;
  }

  function nextStep(result) {
    const todo = ['partial', 'none', 'confirm', 'unmapped'].map((s) => result.requirements.find((r) => r.state === s)).find(Boolean);
    if (!todo) return null;
    return { requirement: todo.id, state: todo.state, advise: todo.advise, pending: todo.pending, missing: todo.missing, candidates: todo.candidates, conditions: todo.conditions };
  }

  const api = { audit, norm, coverage, active };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.TPAEngine = api;
})(typeof window !== 'undefined' ? window : globalThis);
