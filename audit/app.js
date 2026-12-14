/* Front door: loads straight into a real audit, no clicks. All facts come from TPAEngine over cited data bundles. */
(() => {
  'use strict';
  const M = window.TPA_MANIFEST;
  const E = window.TPAEngine;
  const $ = (id) => document.getElementById(id);
  const MAX = 8;
  const state = { origin: null, destination: null, program: null, courses: [] };
  const loaded = new Map();

  const el = (tag, attrs, ...kids) => {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k === 'text') n.textContent = v; else if (v !== null && v !== undefined) n.setAttribute(k, v);
    }
    n.append(...kids.filter((k) => k != null));
    return n;
  };
  const pretty = (code) => code.replace(/^([A-Z]+)(\d.*)$/, '$1 $2');
  const school = (key) => M.colleges[key] || M.destinations[key] || key;

  function loadScript(src) {
    if (!loaded.has(src)) {
      loaded.set(src, new Promise((resolve, reject) => {
        const s = el('script', { src });
        s.onload = resolve;
        s.onerror = () => reject(new Error('Could not load ' + src));
        document.head.append(s);
      }));
    }
    return loaded.get(src);
  }

  const pairKey = () => `${state.origin}__${state.destination}`;
  const progKey = () => `${state.destination}__${state.program}`;
  const pairData = () => (window.TPA.pairs || {})[pairKey()];
  const reqData = () => (window.TPA.reqs || {})[progKey()];

  async function ensureData() {
    window.TPA = window.TPA || { pairs: {}, reqs: {} };
    await Promise.all([loadScript(`data/pair-${pairKey()}.js`), loadScript(`data/req-${progKey()}.js`)]);
  }

  /* ---- selectors: only combinations with real data behind them ---- */
  function supportedPrograms(origin, destination) {
    const hasPair = M.pairs[`${origin}__${destination}`];
    return Object.values(M.programs).filter((p) => hasPair && p.destination === destination
      && (!p.origins || p.origins.includes(origin)));
  }
  function fillSelect(sel, items, current) {
    sel.replaceChildren(...items.map(([v, t]) => el('option', { value: v, text: t })));
    sel.value = items.some(([v]) => v === current) ? current : (items[0] || [''])[0];
  }
  function syncSelectors() {
    const origins = Object.keys(M.colleges).filter((o) => Object.keys(M.pairs).some((k) => k.startsWith(o + '__')));
    fillSelect($('origin'), origins.map((o) => [o, M.colleges[o]]), state.origin);
    state.origin = $('origin').value;
    const dests = Object.keys(M.destinations).filter((d) => M.pairs[`${state.origin}__${d}`]
      && supportedPrograms(state.origin, d).length);
    fillSelect($('destination'), dests.map((d) => [d, M.destinations[d]]), state.destination);
    state.destination = $('destination').value;
    const progs = supportedPrograms(state.origin, state.destination);
    fillSelect($('program'), progs.map((p) => [p.program, p.label]), state.program);
    state.program = $('program').value;
  }

  /* ---- courses ---- */
  function courseOptions() {
    const d = pairData();
    if (!d) return [];
    const seen = new Map();
    for (const r of d.rows) {
      if (r.kind === 'tracking' && r.prog && r.prog !== state.program) continue;
      for (const c of r.src) if (!seen.has(c)) seen.set(c, (d.courses[c] || {}).n || '');
    }
    for (const [code, c] of Object.entries(d.courses)) if (!seen.has(code)) seen.set(code, c.n);
    return [...seen].map(([code, name]) => ({ code, name }));
  }
  function suggest(query) {
    const q = E.norm(query);
    if (!q) return [];
    return courseOptions().filter((o) => o.code.startsWith(q)).slice(0, 8);
  }
  function renderSuggest(items) {
    const box = $('suggest');
    box.replaceChildren(...items.map((o, i) => el('li', { role: 'option', id: 'sg' + i, 'data-code': o.code, text: `${pretty(o.code)} ${o.name}`.trim() })));
    box.hidden = !items.length;
    $('course-input').setAttribute('aria-expanded', String(!!items.length));
  }
  function addCourse(raw) {
    const code = E.norm(raw);
    const msg = $('add-msg');
    msg.textContent = '';
    if (!code) return;
    if (state.courses.length >= MAX) { msg.textContent = `You can add up to ${MAX} courses.`; return; }
    if (state.courses.some((c) => c.code === code)) { msg.textContent = `${pretty(code)} is already listed.`; return; }
    if (!courseOptions().some((o) => o.code === code)) {
      msg.textContent = `${pretty(code)} is not in ${school(state.origin)}'s published ${school(state.destination)} lookup. Pick a suggestion, or ask ${school(state.destination)} advising.`;
      return;
    }
    state.courses.push({ code, status: 'completed' });
    $('course-input').value = '';
    renderSuggest([]);
    refresh();
  }
  function renderChips() {
    const d = pairData();
    $('chips').replaceChildren(...state.courses.map((c) => {
      const name = d && d.courses[c.code] ? d.courses[c.code].n : '';
      const toggle = el('button', { type: 'button', class: 'chip-status', 'aria-pressed': String(c.status === 'in_progress'), text: c.status === 'in_progress' ? 'In progress' : 'Completed' });
      toggle.addEventListener('click', () => { c.status = c.status === 'completed' ? 'in_progress' : 'completed'; refresh(); });
      const rm = el('button', { type: 'button', class: 'chip-x', 'aria-label': `Remove ${pretty(c.code)}`, text: '×' });
      rm.addEventListener('click', () => { state.courses = state.courses.filter((x) => x !== c); refresh(); });
      return el('li', { class: 'chip' }, el('span', { class: 'chip-code', text: pretty(c.code) }), el('span', { class: 'chip-name', text: name }), toggle, rm);
    }));
  }

  /* ---- results ---- */
  const LABEL = { met: 'Met', in_progress: 'In progress', partial: 'Partly met', none: 'Still needed', unmapped: 'No published match' };
  const link = (url, text) => (url ? el('a', { href: url, rel: 'noopener noreferrer', target: '_blank', text }) : null);
  const codes = (list) => list.map(pretty).join(' + ');

  function creditBlock(r) {
    if (!r.credit) return null;
    const c = r.credit;
    const dest = school(state.destination);
    if (!c.verified) {
      return el('p', { class: 'credit', text: `${dest} lists ${c.target} credit hours for this requirement. Your college\u2019s credit hours for ${c.courses.length > 1 ? 'these courses are' : 'this course is'} not verified against its catalog, so no credit-hour comparison is shown. Check your transcript.` });
    }
    if (c.delta > 0) {
      return el('p', { class: 'credit gap', text: `Credit-hour difference: your course${c.courses.length > 1 ? 's carry' : ' carries'} ${c.source} credit hours; the ${dest} requirement is ${c.target}. That is ${c.delta} credit hour${c.delta === 1 ? '' : 's'} short. The prerequisite is still listed as met; ask advising whether the difference affects your degree-hour total. (Your credit hours come from the college\u2019s own catalog.)` });
    }
    return el('p', { class: 'credit', text: `Credit hours: ${c.source} (yours) vs ${c.target} (${dest}). No shortfall.` });
  }
  function bundleBlock(r) {
    if (!r.bundle) return null;
    const need = r.missing.length ? ` Still need ${codes(r.missing)}.` : '';
    const bRow = r.via || (r.parts.find((p) => p.row) || {}).row;
    if (!bRow) return null;
    return el('p', { class: 'bundle', text: `Bundle: ${codes(bRow.src)} count together. ${r.bundle.done} of ${r.bundle.size} complete.${need}` });
  }
  function partsBlock(r) {
    if (r.parts.length < 2) return null;
    const PART = { met: 'met', in_progress: 'in progress', partial: 'partly', none: 'still needed' };
    const items = r.parts.map((p) => {
      const how = p.row && p.state !== 'none' ? ` via ${codes(p.row.src)}` : p.row ? ` (${school(state.origin)}: ${codes(p.row.src)})` : ' (no published match)';
      return el('li', { text: `${pretty(p.code)}: ${PART[p.state]}${how}` });
    });
    return el('ul', { class: 'parts' }, ...items);
  }
  function inferredBlock(r) {
    const rows = r.parts.map((p) => p.row).filter(Boolean);
    if (r.state === 'none' || !rows.some((row) => row.inf)) return null;
    return el('p', { class: 'note', text: 'A combined lecture-and-lab course is matched to UF\u2019s separate lecture and lab by the statewide numbering rule. Confirm this with advising.' });
  }
  function needBlock(r) {
    if (r.state === 'met' || r.state === 'in_progress') return null;
    if (r.state === 'unmapped') {
      return el('p', { class: 'need', text: `${school(state.origin)} has no published equivalent for this course in the ${school(state.destination)} source we checked. Ask ${school(state.destination)} advising before you register.` });
    }
    const options = (r.candidates || []).slice(0, 4).map((row) => codes(row.src));
    return el('p', { class: 'need', text: `${school(state.origin)} course${options.length > 1 ? 's' : ''} listed as the match: ${options.join(' or ')}.` });
  }
  function requirementCard(r) {
    const title = r.destination_courses.map(pretty).join(' + ');
    const head = el('h3', {}, el('span', { class: 'badge', 'data-state': r.state, text: LABEL[r.state] }), ' ', r.label ? `${title} \u00b7 ${r.label}` : title);
    const via = r.via && (r.state === 'met' || r.state === 'in_progress')
      ? el('p', { text: `Matched by your ${codes(r.parts.flatMap((p) => (p.row && p.state !== 'none' ? p.row.src : [])).filter((c, i, a) => a.indexOf(c) === i))} (${school(state.destination)} ${title}).` }) : null;
    const grade = r.min_grade ? el('p', { class: 'note', text: `Minimum grade listed: ${r.min_grade}.` }) : null;
    const notes = r.notes ? el('p', { class: 'note', text: r.notes }) : null;
    const src = r.via || (r.candidates || [])[0];
    const cite = src ? el('p', { class: 'cite' }, link(src.url, 'Official equivalency source'), ` \u00b7 checked ${src.obs}`, r.url ? ' \u00b7 ' : null, r.url ? link(r.url, 'official requirement') : null)
      : (r.url ? el('p', { class: 'cite' }, link(r.url, 'Official requirement')) : null);
    return el('li', { class: 'req', 'data-state': r.state }, head, via, partsBlock(r), bundleBlock(r), creditBlock(r), inferredBlock(r), needBlock(r), grade, notes, cite);
  }
  function renderResults(result, req) {
    const s = result.summary;
    const box = $('results');
    const top = el('h2', { text: `${s.met} of ${s.total} ${school(state.destination)} requirements met` + (s.in_progress ? `, ${s.in_progress} in progress` : '') });
    const meta = el('p', { class: 'note', text: `${req.label} · ${school(state.origin)} → ${school(state.destination)} · computed in ${result.ms.toFixed(1)} ms from cited records · ` },
      link(req.source_url, 'official requirements'));
    const next = result.next ? nextStepBox(result) : el('p', { class: 'next ok', text: 'All listed requirements are met or in progress. Confirm with advising before you apply.' });
    // requirements the student's courses touch come first, in the order the courses were typed
    const rank = (r) => {
      const hits = state.courses.map((c, i) => (r.parts.some((p) => p.row && p.state !== 'none' && p.row.src.includes(c.code)) ? i : MAX)).filter((i) => i < MAX);
      return hits.length ? Math.min(...hits) : MAX;
    };
    const list = el('ol', { class: 'reqs' }, ...[...result.requirements].sort((a, b) => rank(a) - rank(b)).map(requirementCard));
    box.replaceChildren(top, meta, next, list, courseTable(result));
  }
  function nextStepBox(result) {
    const n = result.next;
    const r = result.requirements.find((x) => x.id === n.requirement);
    const what = n.state === 'partial' ? `Next: finish ${codes(n.missing)} to complete ${r.destination_courses.map(pretty).join(' + ')}.`
      : n.state === 'none' ? `Next: ${r.destination_courses.map(pretty).join(' + ')} — ${r.label || 'requirement'} is still needed.`
        : `Next: ${r.destination_courses.map(pretty).join(' + ')} has no published match from ${school(state.origin)}; ask advising.`;
    return el('p', { class: 'next', text: what });
  }
  function courseTable(result) {
    if (!result.courses.length) return el('p', { class: 'note', text: 'Add a course above to see how it transfers.' });
    const OUT = { equivalent: 'Direct equivalent', elective: 'Elective credit only', no_equivalent: 'No equivalent published', not_listed: `Not in ${school(state.destination)}'s published list for this audit` };
    const rows = result.courses.map((c) => {
      const row = c.rows[0];
      const to = row && c.outcome === 'equivalent' ? row.tgt.map(pretty).join(' + ') : row && c.outcome === 'elective' ? row.tgt.map(pretty).join(' + ') + ' (generic credit)' : '';
      return el('tr', {}, el('td', { text: pretty(c.code) }), el('td', { text: c.status === 'in_progress' ? 'In progress' : 'Completed' }),
        el('td', { text: OUT[c.outcome] }), el('td', { text: to }), el('td', {}, row ? link(row.url, 'source') : null));
    });
    return el('details', { open: 'open', class: 'courses' }, el('summary', { text: `How each of your ${result.courses.length} course${result.courses.length === 1 ? '' : 's'} transfers` }),
      el('table', {}, el('thead', {}, el('tr', {}, ...['Course', 'Status', 'Disposition', 'Counts as', 'Cite'].map((t) => el('th', { text: t })))), el('tbody', {}, ...rows)));
  }

  let seq = 0;
  async function refresh() {
    const turn = ++seq;
    await ensureData();
    if (turn !== seq) return; // a later change is already loading its own data
    renderChips();
    const pair = pairData();
    const req = reqData();
    $('audit-context').textContent = `${school(state.origin)} \u2192 ${school(state.destination)} \u00b7 ${req.label}`;
    // only the 2026-2027 data ships: another term gets no audit, not a current-catalog answer
    const term = $('term').value.trim();
    if (term && !termSupported(term)) {
      $('results').replaceChildren(el('p', { class: 'next', text: REASON.catalog_year }));
    } else renderResults(E.audit(pair, req, { courses: state.courses }), req);
    $('foot').textContent = `${M.counts.rows.toLocaleString()} published equivalency records ingested across ${Object.keys(M.pairs).length} college→university routes (${M.counts.course} direct course matches, ${M.counts.elective} elective-credit, ${M.counts.no_equivalent} explicit no-equivalent, ${M.counts.tracking} UF tracking-course matches, ${M.counts.rule || 0} statewide-numbering rule rows). Data built ${M.built_on}.`;
  }

  const termSupported = (t) => /^\s*(?:(?:fall|autumn)\s*2026|(?:spring|summer)\s*2027|2026\s*[-\u2013\/]\s*(?:20)?27)\s*$/i.test(t);

  async function applyPreset(p) {
    Object.assign(state, { origin: p.origin, destination: p.destination, program: p.program, courses: p.courses.map((code) => ({ code, status: 'completed' })) });
    syncSelectors();
    await refresh();
  }

  const REASON = {
    catalog_year: 'This tool only has 2026\u20132027 published data, so it cannot answer for another catalog year. Ask the university advising office for that catalog.',
    unsupported_college: 'That sending college is not covered yet. Supported: Santa Fe, FSCJ, Broward, Valencia, Miami Dade.',
    unsupported_destination: 'That destination is not covered. This tool covers UF and USF only.',
    unsupported_major: 'That major has no verified requirement list here. Supported majors are listed in the Major menu.',
    admission_decision: 'Admission, scholarships and deadlines are decided by the university; this tool only checks course transfer.',
    unknown_course: 'That course is not in the published table, so I cannot say how it transfers. Ask advising.',
    pass_fail_grade: 'A pass/fail, satisfactory, percentage or grade-point mark does not show the letter grade this program\u2019s minimum asks for. Ask the university whether it accepts it.',
    not_a_transfer_question: 'I can only answer Florida college-to-university course transfer questions.',
  };
  const SAY = {
    equivalent: (r) => `Published as a direct equivalent: ${r.courses.map(pretty).join(' + ')} \u2192 ${r.targets.map(pretty).join(' + ')}.`,
    elective_only: (r) => `${r.courses.map(pretty).join(' + ')} transfers only as generic elective credit (${r.targets.map(pretty).join(' + ')}), not as a specific course.`,
    no_equivalent: (r) => `${r.courses.map(pretty).join(' + ')} is published as having no equivalent.`,
    bundle_partial: (r) => `This is a bundle. You still need ${r.missing.map(pretty).join(' + ')}.`,
    bundle_complete: (r) => `Your courses together count as ${r.targets.map(pretty).join(' + ')}.`,
    not_a_prerequisite: (r) => `${r.courses.map(pretty).join(' + ')} transfers as ${r.targets.map(pretty).join(' + ')}, but that is not ${r.named && r.named.length ? 'what the ' + r.named.join(' / ') + ' requirement asks for' : 'a prerequisite this program lists'}, so it does not meet it.`,
    credit_gap: (r) => `Counts toward ${r.targets.map(pretty).join(' + ')}, with a ${r.credit_delta}-credit-hour shortfall.`,
    in_progress: (r) => `Counts toward ${r.targets.map(pretty).join(' + ')} once you complete it.`,
    program_status: () => 'Your audit for this plan is shown above.',
    below_min_grade: (r) => `Not met: your ${r.grade} in ${pretty(r.course)} is below the minimum ${r.min_grade} this program lists, even though the course itself has a published match.`,
    not_listed: () => REASON.unknown_course,
  };
  async function askQuestion(text) {
    const r = window.TPAAsk.ask({ manifest: M, pairs: window.TPA.pairs, reqs: window.TPA.reqs, catalog: window.TPA.catalog }, text, {});
    const line = $('ask-answer');
    if (r.disposition === 'abstain') {
      line.textContent = r.note === 'not_completed' ? 'A failed, withdrawn or D-grade course is not counted as completed here, so there is nothing to match. Ask advising about retaking it.' : REASON[r.abstain_reason] || 'I cannot answer that from published data.';
      // the question named courses with a status: repaint the audit with them, so a failed course never stays shown as met
      if (r.origin && r.destination && (r.course_statuses || []).length) await applyAsk(r, text);
      return;
    }
    await applyAsk(r, text);
    line.textContent = (SAY[r.disposition] || (() => ''))(r) + (r.note === 'other_not_completed' ? ` Not counted: ${r.not_counted.map(pretty).join(', ')} (failed, withdrawn, incomplete or D-grade), so this answer says nothing about it.` : '');
  }
  async function applyAsk(r) {
    const prog = r.program || (state.destination === r.destination && state.program) || Object.values(M.programs).find((p) => p.destination === r.destination).program;
    const pair = `${r.origin}__${r.destination}`;
    if (!M.pairs[pair]) return;
    // carry status and grade into the audit, so a failed or in-progress course is never shown as completed
    const typed = new Map((r.course_statuses || []).map((c) => [c.code, c]));
    const courses = r.courses.map((code) => typed.get(code) || { code, status: 'completed' }).filter((c) => c.status !== 'not_taken').slice(0, MAX)
      .map((c) => ({ code: c.code, status: c.status, grade: c.grade }));
    Object.assign(state, { origin: r.origin, destination: r.destination, program: prog, courses });
    syncSelectors();
    await refresh();
  }
  async function preloadAll() {
    window.TPA = window.TPA || { pairs: {}, reqs: {} };
    await Promise.all([
      loadScript('data/catalog.js'),
      ...Object.keys(M.pairs).map((k) => loadScript(`data/pair-${k}.js`)),
      ...Object.keys(M.programs).map((k) => loadScript(`data/req-${k}.js`)),
    ]);
  }

  function wire() {
    $('ask-btn').addEventListener('click', async () => { await preloadAll(); askQuestion($('ask-input').value); });
    $('ask-input').addEventListener('keydown', async (e) => { if (e.key === 'Enter') { await preloadAll(); askQuestion($('ask-input').value); } });
    $('presets').replaceChildren(...M.presets.map((p) => {
      const b = el('button', { type: 'button', class: 'preset', text: p.label });
      b.addEventListener('click', () => applyPreset(p));
      return b;
    }));
    $('term').addEventListener('input', () => refresh());
    for (const id of ['origin', 'destination', 'program']) {
      $(id).addEventListener('change', () => {
        // read the control the student just changed into state first; syncSelectors() rebuilds the others from state
        state.origin = $('origin').value;
        if (id !== 'origin') state.destination = $('destination').value;
        if (id === 'program') state.program = $('program').value;
        else { state.courses = []; state.program = null; }
        syncSelectors(); refresh();
      });
    }
    const input = $('course-input');
    input.addEventListener('input', () => renderSuggest(suggest(input.value)));
    input.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); const first = $('suggest').querySelector('li'); addCourse(first && E.norm(input.value) !== first.dataset.code && !courseOptions().some((o) => o.code === E.norm(input.value)) ? first.dataset.code : input.value); } });
    $('suggest').addEventListener('mousedown', (e) => { const li = e.target.closest('li'); if (li) { e.preventDefault(); addCourse(li.dataset.code); } });
    $('add-btn').addEventListener('click', () => addCourse(input.value));
  }

  wire();
  applyPreset(M.presets[0]);
})();
