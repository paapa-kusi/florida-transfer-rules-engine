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
        // forget a failed load, so choosing the selection again retries it
        s.onerror = () => { loaded.delete(src); s.remove(); reject(new Error('Could not load ' + src)); };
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
    if (!pairData()) { msg.textContent = 'The course lookup for this selection did not load, so the course cannot be checked. Choose the selection again or reload the page.'; return; }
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
  const LABEL = { met: 'Met', in_progress: 'In progress', confirm: 'Ask advising', partial: 'Partly met', none: 'Still needed', unmapped: 'No published match' };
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
    const pending = r.bundle.pending ? `, ${r.bundle.pending} in progress` : '';
    const bRow = r.via || (r.parts.find((p) => p.row) || {}).row;
    if (!bRow) return null;
    return el('p', { class: 'bundle', text: `Bundle: ${codes(bRow.src)} count together. ${r.bundle.done} of ${r.bundle.size} complete${pending}.${need}` });
  }
  function partsBlock(r) {
    if (r.parts.length < 2) return null;
    const PART = { met: 'met', in_progress: 'in progress', confirm: 'ask advising', none: 'still needed' };
    const items = r.parts.map((p) => {
      if (p.state === 'partial') return el('li', { text: `${pretty(p.code)}: needs all of ${codes(p.row.src)}` });
      const how = p.row && p.state !== 'none' ? ` via ${codes(p.row.src)}` : p.row ? ` (${school(state.origin)}: ${codes(p.row.src)})` : ' (no published match)';
      return el('li', { text: `${pretty(p.code)}: ${PART[p.state]}${how}` });
    });
    return el('ul', { class: 'parts' }, ...items);
  }
  function basisBlock(r) {
    const open = r.parts.length > 1 ? r.parts.filter((p) => p.state === 'none').map((p) => p.code) : [];
    if (r.state === 'confirm') return el('p', { class: 'need', text: `Not counted as met. ${r.why}${open.length ? ` Also still needed: ${codes(open)}.` : ''}` });
    if ((r.state !== 'met' && r.state !== 'in_progress') || !r.parts.some((p) => p.row && p.row.kind === 'rule' && !p.row.exact)) return null;
    return el('p', { class: 'note', text: 'Matched by statewide course numbering (same prefix and last three digits), not by a course-by-course posting.' });
  }
  const conditionBlock = (list) => list.map((c) => el('p', { class: 'need' }, `${c.text} `, link(c.url, 'College catalog'), ` \u00b7 checked ${c.observed_on} (${c.basis})`));
  function needBlock(r) {
    if (r.state === 'met' || r.state === 'in_progress' || r.state === 'confirm') return null;
    if (r.state === 'unmapped') {
      return el('p', { class: 'need', text: `${school(state.origin)} has no published equivalent for this course in the ${school(state.destination)} source we checked. Ask ${school(state.destination)} advising before you register.` });
    }
    if (r.advise) return el('p', { class: 'need', text: `Ask advising before you register for this. ${r.advise}` });
    const needed = [...new Set((r.candidates || []).map((row) => codes(row.src)))];
    return el('p', { class: 'need', text: `${school(state.origin)} course${needed.length > 1 ? 's' : ''} listed as the match: ${needed.join(' and ')}.` });
  }
  function requirementCard(r, req) {
    const title = r.destination_courses.map(pretty).join(' + ');
    const head = el('h3', {}, el('span', { class: 'badge', 'data-state': r.state, text: r.started ? 'In progress, not complete' : LABEL[r.state] }), ' ', r.label ? `${title} \u00b7 ${r.label}` : title);
    const via = r.via && ['met', 'in_progress', 'confirm'].includes(r.state)
      ? el('p', { text: `${r.state === 'confirm' ? 'Possible match through' : 'Matched by'} your ${codes(r.parts.flatMap((p) => (p.row && p.state !== 'none' ? p.row.src : [])).filter((c, i, a) => a.indexOf(c) === i && state.courses.some((x) => x.code === c)))} (${school(state.destination)} ${title}).` }) : null;
    const grade = r.min_grade ? el('p', { class: 'note', text: `Minimum grade listed: ${r.min_grade}.` }) : null;
    const notes = r.notes ? el('p', { class: 'note', text: r.notes }) : null;
    const src = r.via || (r.candidates || [])[0];
    const cite = src ? el('p', { class: 'cite' }, link(src.url, src.exact ? 'Program page' : src.kind === 'rule' ? 'Statewide numbering rule' : 'Official equivalency source'), ` \u00b7 checked ${src.obs}`, r.url ? ' \u00b7 ' : null, r.url ? link(r.url, 'official requirement') : null)
      : el('p', { class: 'cite' }, link(r.url || req.source_url, 'Official requirement'), ` \u00b7 checked ${req.observed_on}`);
    return el('li', { class: 'req', 'data-state': r.state }, head, via, partsBlock(r), bundleBlock(r), creditBlock(r), basisBlock(r), needBlock(r), r.basis ? el('p', { class: 'note', text: r.basis }) : null, ...conditionBlock(r.conditions), grade, notes, cite);
  }
  function renderResults(result, req) {
    const s = result.summary;
    const box = $('results');
    const top = el('h2', { text: `${s.met} of ${s.total} ${school(state.destination)} requirements met` + (s.in_progress ? `, ${s.in_progress} in progress` : '') + (s.confirm ? `, ${s.confirm} to confirm with advising` : '') });
    const meta = el('p', { class: 'note', text: `${req.label} · ${school(state.origin)} → ${school(state.destination)} · computed in ${result.ms.toFixed(1)} ms from cited records · ` },
      link(req.source_url, 'official requirements'), ` \u00b7 checked ${req.observed_on}`);
    const next = result.next ? nextStepBox(result) : el('p', { class: 'next ok', text: `All listed requirements are met or in progress.${s.in_progress ? ' Courses in progress do not count until completed, and some programs require them completed before you apply.' : ''} Confirm with advising before you apply.` });
    // requirements the student's courses touch come first, in the order the courses were typed
    const rank = (r) => {
      const hits = state.courses.map((c, i) => (r.parts.some((p) => p.row && p.state !== 'none' && p.row.src.includes(c.code)) ? i : MAX)).filter((i) => i < MAX);
      return hits.length ? Math.min(...hits) : MAX;
    };
    const list = el('ol', { class: 'reqs' }, ...[...result.requirements].sort((a, b) => rank(a) - rank(b)).map((r) => requirementCard(r, req)));
    // the condition that most changes what a student needs stays visible; the rest fold so the audit stays on screen
    const [first, ...rest] = req.apply;
    const sources = (req.apply_sources || []).map((x) => el('p', { class: 'cite' }, link(x.url, x.label), ` \u00b7 checked ${x.observed_on}`));
    const apply = el('div', { class: 'apply' },
      el('p', {}, el('strong', { text: 'Before you apply: ' }), `${first} `, link(req.source_url, 'Program page'), ` \u00b7 checked ${req.apply_observed_on}`),
      rest.length ? el('details', {}, el('summary', { text: `${rest.length} more condition${rest.length === 1 ? '' : 's'} this audit does not check` }), el('ul', {}, ...rest.map((t) => el('li', { text: t }))), ...sources) : null);
    box.replaceChildren(top, meta, apply, next, list, courseTable(result));
  }
  function nextStepBox(result) {
    const n = result.next;
    const r = result.requirements.find((x) => x.id === n.requirement);
    const what = n.advise ? `Next: ask advising about ${r.destination_courses.map(pretty).join(' + ')} before you register.`
      : n.state === 'confirm' ? `Next: ask advising to confirm ${r.destination_courses.map(pretty).join(' + ')}.`
      : n.state === 'partial' && n.pending.length ? `Next: finish ${codes(n.missing)}, and complete ${codes(n.pending)} (in progress), to complete ${r.destination_courses.map(pretty).join(' + ')}.`
      : n.state === 'partial' ? `Next: finish ${codes(n.missing)} to complete ${r.destination_courses.map(pretty).join(' + ')}.`
      : n.state === 'none' ? `Next: ${r.destination_courses.map(pretty).join(' + ')} — ${r.label || 'requirement'} is still needed.`
        : `Next: ${r.destination_courses.map(pretty).join(' + ')} has no published match from ${school(state.origin)}; ask advising.`;
    return el('div', { class: 'next' }, el('p', { text: what }), ...conditionBlock(n.conditions));
  }
  function courseTable(result) {
    if (!result.courses.length) return el('p', { class: 'note', text: 'Add a course above to see how it transfers.' });
    const OUT = { equivalent: 'Direct equivalent', together: 'Joint equivalency', named: 'Named on the program page', rule: 'Same course by statewide numbering', elective: 'Elective credit only', bundle: 'Only with another course', confirm: 'Ask advising', no_equivalent: 'No equivalent published', not_listed: `Not in ${school(state.destination)}'s published list for this audit` };
    const countsAs = (c) => {
      const row = c.rows[0];
      if (['equivalent', 'rule', 'named'].includes(c.outcome)) return codes(row.tgt);
      if (c.outcome === 'together') return `${codes(row.tgt)}, only together with ${codes(c.partners)}`;
      if (c.outcome === 'elective') return `${codes(row.tgt)} (generic credit)`;
      return c.outcome === 'bundle' ? `${codes(row.tgt)}, with ${codes(c.needs)}` : '';
    };
    const rows = result.courses.map((c) => {
      const cites = (c.searched || c.rows).map((row) => el('span', { class: 'row-cite' }, link(row.url, c.searched ? 'searched' : 'source'), `, checked ${row.obs}`));
      const why = c.why || c.note;
      return el('tr', {}, el('td', { text: pretty(c.code) }), el('td', { text: c.status === 'in_progress' ? 'In progress' : 'Completed' }),
        el('td', {}, OUT[c.outcome], why ? el('p', { class: 'note', text: why }) : null), el('td', { text: countsAs(c) }), el('td', {}, ...cites));
    });
    return el('details', { open: 'open', class: 'courses' }, el('summary', { text: `How each of your ${result.courses.length} course${result.courses.length === 1 ? '' : 's'} transfers` }),
      el('table', {}, el('thead', {}, el('tr', {}, ...['Course', 'Status', 'Disposition', 'Counts as', 'Cite'].map((t) => el('th', { text: t })))), el('tbody', {}, ...rows)));
  }

  const NO_CATALOG = 'This tool only has 2026\u20132027 published data, so it cannot answer for another catalog year. Ask the university advising office for that catalog.';
  let seq = 0;
  function clearEntry() {
    $('add-msg').textContent = '';
    $('course-input').value = '';
    renderSuggest([]);
  }

  async function refresh() {
    const turn = ++seq;
    // verdicts belong to the selection they were computed for: drop them before loading anything else
    $('results').replaceChildren(el('p', { class: 'note', text: 'Loading\u2026' }));
    $('audit-context').textContent = '';
    const failed = await ensureData().then(() => false, () => true);
    if (turn !== seq) return; // a later change is already loading its own data
    renderChips();
    const pair = pairData();
    const req = reqData();
    if (!failed) $('audit-context').textContent = `${school(state.origin)} \u2192 ${school(state.destination)} \u00b7 ${req.label}`;
    // only the 2026-2027 data ships: another term gets no audit, not a current-catalog answer
    const term = $('term').value.trim();
    if (term && !termSupported(term)) {
      $('results').replaceChildren(el('p', { class: 'next', text: NO_CATALOG }));
    } else if (failed) {
      $('results').replaceChildren(el('p', { class: 'next', text: 'Could not load the data for this selection, so no audit is shown. Check your connection, then choose it again or reload the page.' }));
    } else renderResults(E.audit(pair, req, { courses: state.courses }), req);
    $('foot').textContent = `${M.counts.rows.toLocaleString()} published equivalency records ingested across ${Object.keys(M.pairs).length} college→university routes (${M.counts.course} direct course matches, ${M.counts.elective} elective-credit, ${M.counts.no_equivalent} explicit no-equivalent, ${M.counts.tracking} UF tracking-course matches, ${M.counts.rule || 0} statewide-numbering rule rows). Latest record checked ${M.latest_observed_on}.`;
  }

  const termSupported = (t) => /^\s*(?:(?:fall|autumn)\s*2026|(?:spring|summer)\s*2027|2026\s*[-\u2013\/]\s*(?:20)?27)\s*$/i.test(t);

  async function applyPreset(p) {
    Object.assign(state, { origin: p.origin, destination: p.destination, program: p.program, courses: p.courses.map((code) => ({ code, status: 'completed' })) });
    clearEntry();
    syncSelectors();
    await refresh();
  }

  function wire() {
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
        clearEntry(); syncSelectors(); refresh();
      });
    }
    const input = $('course-input');
    input.addEventListener('input', () => renderSuggest(suggest(input.value)));
    input.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); addCourse(input.value); } });
    $('suggest').addEventListener('mousedown', (e) => { const li = e.target.closest('li'); if (li) { e.preventDefault(); addCourse(li.dataset.code); } });
    $('add-btn').addEventListener('click', () => addCourse(input.value));
  }

  wire();
  applyPreset(M.presets[0]);
})();
