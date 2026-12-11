(() => {
  'use strict';

  const list = (value) => Array.isArray(value) ? value : [];
  const key = (value) => typeof value === 'string' ? value.trim().toLowerCase() : '';
  const uniqueSorted = (values) => [...new Set(values)].sort();

  function courseCode(value) {
    const code = key(value).replace(/\s+/g, '').toUpperCase();
    return /^[A-Z]{2,5}\d{3,5}[A-Z]?$/.test(code) ? code : '';
  }

  function isoDate(value) {
    if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
    const date = new Date(value);
    return Number.isFinite(date.getTime()) && date.toISOString().startsWith(value);
  }

  function validCitation(record) {
    const url = record?.source_url;
    if (typeof url !== 'string' || !url.startsWith('https://') || /[\s\\]/.test(url)) return false;
    try {
      const parsed = new URL(url);
      return !parsed.username && !parsed.password && isoDate(record.observed_on);
    } catch {
      return false;
    }
  }

  function validDateBounds(record) {
    const from = record.effective_from;
    const to = record.effective_to;
    return (from == null || isoDate(from)) && (to == null || isoDate(to))
      && (from == null || to == null || from <= to);
  }

  function inScope(record, query) {
    const origin = key(query.origin);
    const destination = key(query.destination);
    return origin && destination && key(record?.origin) === origin && key(record?.destination) === destination
      && (record.program == null || key(record.program) === key(query.program));
  }

  function mapping(record) {
    const codes = list(record?.courses).map(courseCode);
    const target = courseCode(record?.target);
    if (!codes.length || codes.includes('') || !validCitation(record) || !validDateBounds(record)) return null;
    if (record.status === 'equivalent' && target) return { record, codes: uniqueSorted(codes), target };
    if (record.status === 'no_equivalent' && record.target === null) return { record, codes: uniqueSorted(codes), target: null };
    return null;
  }

  function mappings(data) {
    return data?.schema === 1 ? list(data.mappings) : [];
  }

  function policies(data) {
    const records = data?.schema === 1 ? list(data.requirements) : [];
    return records.filter((record) => validCitation(record) && validDateBounds(record) && key(record.program));
  }

  function policyCoversOrigin(policy, origin) {
    return policy.origin == null || key(policy.origin) === key(origin);
  }

  function supportedRoutes(data) {
    const routes = new Map();
    const requirements = policies(data);
    for (const record of mappings(data)) {
      const origin = key(record?.origin);
      const destination = key(record?.destination);
      if (!origin || !destination) continue;
      const id = JSON.stringify([origin, destination]);
      const plan = key(record.program) ? record.program.trim() : '';
      const route = routes.get(id);
      if (route?.programs.has(plan) || !mapping(record)) continue;
      if (route) {
        route.programs.add(plan);
        continue;
      }
      const programs = requirements.filter((policy) => key(policy.destination) === destination && policyCoversOrigin(policy, origin))
        .map((policy) => policy.program);
      routes.set(id, { origin: record.origin, destination: record.destination, programs: new Set([plan, ...programs]) });
    }
    return [...routes.keys()].sort().map((id) => {
      const route = routes.get(id);
      return { ...route, programs: [...route.programs].filter(Boolean).sort() };
    });
  }

  function suggestCourses(data, query = {}) {
    const prefix = key(query.prefix).replace(/\s+/g, '').toUpperCase();
    const options = mappings(data).filter((record) => inScope(record, query)
      && list(record.courses).some((code) => courseCode(code).startsWith(prefix)));
    return uniqueSorted(options.map(mapping).flatMap((record) => record?.codes || []))
      .filter((code) => code.startsWith(prefix));
  }

  function selectedCourses(entries) {
    const selected = new Map();
    for (const entry of list(entries)) {
      const code = courseCode(entry?.code);
      if (!code || !['completed', 'in_progress'].includes(entry?.status)) continue;
      if (selected.get(code) !== 'in_progress') selected.set(code, entry.status);
    }
    return selected;
  }

  function coversTerm(record, term) {
    if (typeof term === 'string') {
      return list(record.terms).some((label) => key(label) === key(term));
    }
    return isoDate(term?.start) && isoDate(term?.end) && term.start <= term.end
      && record.effective_from != null && record.effective_to != null
      && record.effective_from <= term.start && record.effective_to >= term.end;
  }

  function scopeReason(record, term, asOf) {
    if (!asOf || record.observed_on > asOf) return 'not_observed_at_cutoff';
    if (term) return coversTerm(record, term) ? null : 'unsupported_term';
    if ((record.effective_from != null && record.effective_from > asOf)
      || (record.effective_to != null && record.effective_to < asOf)) {
      return 'outside_effective_dates';
    }
    return null;
  }

  function evidenceFor(records) {
    return [...new Map(records.map((record) => {
      const { source_url, observed_on, effective_from = null, effective_to = null } = record;
      const receipt = { source_url, observed_on, effective_from, effective_to };
      if (record.source_record != null) receipt.source_record = record.source_record;
      if (record.source_receipt != null) receipt.source_receipt = record.source_receipt;
      if (record.evidence_kind === 'scns') receipt.evidence_kind = 'scns';
      return [JSON.stringify(receipt), receipt];
    })).values()];
  }

  function catalogHours(entries, asOf) {
    const sourced = entries.filter(({ record }) => list(record.credit_sources).length);
    const credits = uniqueSorted(sourced.map(({ record }) => JSON.stringify([record.source_credits, record.target_credits])));
    if (credits.length !== 1) return null;
    const [source, target] = JSON.parse(credits[0]);
    if (!Number.isFinite(source) || !Number.isFinite(target) || source < 0 || target < 0) return null;

    const sources = sourced.flatMap(({ record }) => record.credit_sources);
    if (!sources.every((source) => validCitation(source) && source.observed_on <= asOf)) return null;
    const evidence = evidenceFor(sources).map(({ source_url, observed_on }) => ({ source_url, observed_on }));
    return { source, target, difference: target - source, evidence };
  }

  function rowFor(entries, selected, term, asOf) {
    const { codes } = entries[0];
    const missing = codes.filter((code) => !selected.has(code));
    const inProgress = codes.filter((code) => selected.get(code) === 'in_progress');
    const active = entries.filter(({ record }) => !scopeReason(record, term, asOf));
    const observed = entries.filter(({ record }) => asOf && record.observed_on <= asOf);
    const evidence = evidenceFor((active.length ? active : observed).map(({ record }) => record));
    const row = { codes, missing, inProgress, target: null, evidence, timeScope: null, hours: null };
    if (!active.length) {
      const reasons = new Set(entries.map(({ record }) => scopeReason(record, term, asOf)));
      const reason = reasons.has('unsupported_term') ? 'unsupported_term' : [...reasons].sort()[0];
      return { ...row, kind: 'no_evidence', reason };
    }
    row.timeScope = term ? 'term' : 'observed';
    if (new Set(active.map(({ target }) => target)).size > 1) return { ...row, kind: 'conflicting_evidence' };
    row.target = active[0].target;
    if (codes.length > 1 && (missing.length || inProgress.length)) return { ...row, kind: 'partial_bundle' };
    if (row.target === null) return { ...row, kind: 'no_equivalent' };
    return { ...row, kind: 'equivalent', hours: catalogHours(active, asOf) };
  }

  function mappingRows(data, query, selected, asOf) {
    const groups = new Map();
    const covered = new Set();
    const matching = mappings(data).filter((record) => inScope(record, query)
      && list(record.courses).some((code) => selected.has(courseCode(code))));
    for (const entry of matching.map(mapping)) {
      if (!entry) continue;
      const overlap = entry.codes.filter((code) => selected.has(code));
      const id = entry.codes.join(',');
      if (!groups.has(id)) groups.set(id, []);
      groups.get(id).push(entry);
      overlap.forEach((code) => covered.add(code));
    }
    const rows = [...groups.keys()].sort().map((id) => rowFor(groups.get(id), selected, query.term, asOf));
    for (const code of [...selected.keys()].sort().filter((code) => !covered.has(code))) {
      const inProgress = selected.get(code) === 'in_progress' ? [code] : [];
      rows.push({ kind: 'no_evidence', reason: 'no_route_evidence', codes: [code], target: null, missing: [],
        inProgress, evidence: [], timeScope: null, hours: null });
    }
    return rows;
  }

  function requirementStatus(codes, rows, selected) {
    const matches = rows.filter((row) => codes.includes(row.target));
    if (matches.some((row) => row.kind === 'equivalent' && !row.inProgress.length)) return 'completed';
    if (matches.some((row) => row.inProgress.length && !row.missing.length)) return 'in_progress';
    return codes.some((code) => selected.has(code)) ? 'no_evidence' : 'missing';
  }

  function matchingPolicies(data, query, asOf) {
    return policies(data).filter((record) => asOf && record.observed_on <= asOf
      && key(record.destination) === key(query.destination) && key(record.program) === key(query.program)
      && policyCoversOrigin(record, query.origin));
  }

  function requirementRows(matching, query, rows, selected, asOf) {
    const requirements = new Map();
    for (const policy of matching) {
      const reason = scopeReason(policy, query.term, asOf);
      const courses = list(policy.courses).filter((course) => validCitation(course) && course.observed_on <= asOf);
      for (const course of courses) {
        const code = courseCode(course.code);
        if (!code) continue;
        const alternatives = uniqueSorted(list(course.alternatives).map(courseCode)).filter(Boolean);
        const status = reason ? 'no_evidence' : requirementStatus([code, ...alternatives], rows, selected);
        if (status === 'no_evidence' && requirements.has(code)) continue;
        requirements.set(code, { code, alternatives, status, evidence: evidenceFor([course]) });
      }
    }
    return [...requirements.keys()].sort().map((code) => requirements.get(code));
  }

  function audit(data, query = {}) {
    const requestedCutoff = query.asOf ?? new Date().toISOString().slice(0, 10);
    const asOf = isoDate(requestedCutoff) ? requestedCutoff : null;
    const selected = selectedCourses(query.courses);
    const rows = mappingRows(data, query, selected, asOf);
    const matching = matchingPolicies(data, query, asOf);
    const activePolicy = matching.find((policy) => !scopeReason(policy, query.term, asOf));
    return {
      courses: [...selected].map(([code, status]) => ({ code, status })),
      rows,
      requirements: requirementRows(matching, query, rows, selected, asOf),
      requirementScopeNote: activePolicy?.scope_note ?? '',
      reasons: uniqueSorted(rows.flatMap((row) => row.reason ? [row.reason] : [])),
    };
  }

  globalThis.transferAudit = Object.freeze({ audit, supportedRoutes, suggestCourses });
})();
