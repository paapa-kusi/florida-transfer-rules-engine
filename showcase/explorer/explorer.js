"use strict";

const $ = (id) => document.getElementById(id);
const data = globalThis.transferDemo;
function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

function pair(key, value) {
  const row = el("div", undefined, "detail-row");
  row.append(el("dt", key), el("dd", value));
  return row;
}

function badge(status) {
  const tone = {
    "Satisfied": "positive",
    "Contributes": "positive",
    "Not satisfied": "negative",
    "Does not establish area": "negative",
    "Applies": "positive",
    "Selected check met": "positive",
    "Selected check not met": "negative",
  }[status] || "caution";
  return el("span", status, "badge " + tone);
}

function timeline(...events) {
  $("timeline").replaceChildren(...events.map(([date, description]) => {
    const item = el("li");
    item.append(el("strong", date), el("p", description));
    return item;
  }));
}

function announce(...outcomes) {
  $("announcement").textContent = outcomes.map(({heading, status, reason}) =>
    (heading ? heading + ". " : "") + status + ". " + reason).join(" ");
}

function unavailable() {
  const reason = "No result is available for these inputs.";
  $("verdict").replaceChildren(el("p", reason, "reason"));
  $("evidence").replaceChildren(el("p", "No evidence is available for this selection.", "fine"));
  timeline(["No case selected", "Choose a case to see its policy dates."]);
  announce({status: "Result unavailable", reason});
}

function update() {
  const mode = $("mode").value;
  const historical = mode === "historical";
  $("evidence-panels").hidden = false;
  $("audit-controls").hidden = mode !== "audit";
  $("historical-controls").hidden = !historical;
  $("florida-controls").hidden = mode !== "florida";
  $("version-controls").hidden = mode !== "versions";
  $("pair-controls").hidden = mode !== "pair";
  $("retrieval-controls").hidden = mode !== "retrieval";
  if (mode === "retrieval") {
    showRetrieval();
    return;
  }
  if (mode === "pair") {
    showPair();
    return;
  }
  if (mode === "versions") {
    showVersions();
    return;
  }
  if (mode === "florida") {
    showFlorida();
    return;
  }
  const key = [$("audit-date").value, $("college").value, $("continuity").value].join("|");
  const record = historical ? data.historical.cases[$("historical-case").value] : data.audits[key];
  if (!record) {
    unavailable();
    return;
  }
  announce(record);
  const inputs = el("dl");
  if (historical) {
    inputs.append(pair("Course", record.course.id), pair("Completed", record.course.term),
      pair("Current listing", record.course.currently_active_in_assist ? "Active" : "Inactive (fixture)"),
      pair("Target", "Area " + record.target_area));
  } else {
    inputs.append(pair("Policy date", record.date),
      pair("College", record.college.replaceAll("-", " ")),
      pair("Certification", "Legacy (fixture)"),
      pair("Continuity", {yes: "Continuous", no: "Not continuous", unknown: "Unknown"}[record.continuity]));
  }
  $("verdict").replaceChildren(badge(record.status), el("p", record.reason, "reason"), inputs,
    el("p", historical ? data.historical.scope : "Fictional rules; outcome applies to this one breadth route.", "fine"));
  if (historical) {
    const p = record.policy;
    timeline([record.course.term, "Fictional course completion"], ["Before Fall 2025", "Completion window in the cited exception"]);
    const source = el("a", p.publisher + " · " + p.section);
    source.href = p.url;
    const approval = record.approval.approved_areas;
    $("evidence").replaceChildren(
      el("p", "Official rule · v" + p.version, "rule-label"),
      source, el("p", p.summary, "rule-summary"),
      pairList("Synthetic IGETC approval", approval ? approval.map((area) => "Area " + area).join(", ") : "Missing"),
      el("p", p.id, "fine")
    );
    return;
  }
  timeline(...record.evidence.map((edge) => [
    edge.effective_from + " → " + (edge.effective_until || "open-ended"),
    edge.id + " · fictional effective interval",
  ]), [record.date, "Selected policy date"]);
  const matches = record.evidence.map((edge) => {
    const rule = el("div", undefined, "rule");
    rule.append(el("p", edge.id, "rule-label"),
      el("p", edge.subject.join(" / ") + " · v" + edge.version),
      el("p", edge.effective_from + " → " + (edge.effective_until || "open-ended"), "fine"));
    return rule;
  });
  $("evidence").replaceChildren(...(matches.length ? matches : [el("p", "No applicable evidence is available for this college and date.", "reason")]));
}

function linkedSource(source) {
  const link = el("a", source.label);
  link.href = source.url;
  return link;
}

function showVersions() {
  const record = data.versions.cases[$("version-case").value];
  $("version-selection").textContent = record?.label || "";
  if (!record) return unavailable();
  const inputLabels = {term:"Term or snapshot", origin:"Origin college", credential:"Awarded credential",
    physics_ii:"Physics II + lab", other_prereqs:"Other prerequisites"};
  const inputs = el("dl");
  for (const [key, value] of Object.entries(record.inputs)) {
    if (key !== "lane") inputs.append(pair(inputLabels[key], {irsc:"Indian River State College",
      valencia:"Valencia College", aa:"A.A.", "as-articulated":"Statewide-articulated A.S.",
      "as-other":"Other A.S."}[value] || value.replaceAll("-", " ")));
  }
  const main = record.inputs.lane === "uf-clas-cs" ? "screen" : "route";
  const current = record.outputs.qualified[main];
  announce(current);
  timeline([record.inputs.term.replaceAll("-", " "), "Selected term or policy snapshot"],
    ...current.sources.map((id) => [data.versions.sources[id].date, id + " · source date in export"]));
  const panels = Object.entries(record.outputs).reverse().map(([method, output]) => {
    const panel = el("section", undefined, "florida-level");
    const title = method === "qualified" ? "Term and institution matched" : "Latest-only comparator · not guidance";
    const decision = output[main];
    panel.append(el("h3", title), badge(decision.status), el("p", decision.reason, "fine"));
    return panel;
  });
  $("verdict").replaceChildren(...panels, inputs, el("p", "Actual admission: Not determined. " + data.versions.scope, "fine"));
  const sourceNodes = [];
  for (const id of record.outputs.qualified[main].sources) {
    const source = data.versions.sources[id];
    const rule = el("div", undefined, "rule");
    rule.append(linkedSource({label: source.section, url: source.url}),
      el("p", id + " · " + source.date, "fine"), el("p", source.summary, "rule-summary"));
    sourceNodes.push(rule);
  }
  if (!sourceNodes.length) sourceNodes.push(el("p", "No verified operative rule for this term.", "reason"));
  for (const [method, scores] of Object.entries(data.versions.evaluation)) {
    const label = method === "qualified" ? "Term-qualified" : "Latest-only";
    sourceNodes.push(el("p", label + ": " + scores.exact + "/" + Object.keys(data.versions.cases).length +
      " exact status and citation matches; " + scores.wrong_route_claims + " unsupported institution-route claims; " +
      scores.version_leaks + " wrong-version applications.", "fine"));
  }
  sourceNodes.push(el("p", "Curated regression cases, not independently labeled or actual admissions.", "fine"));
  $("evidence").replaceChildren(...sourceNodes);
}

function showPair() {
  const pairData = data.clas_pair;
  const inputs = el("dl");
  inputs.append(pair("Origin", "Santa Fe College (hypothetical)"), pair("Destination", "UF CLAS Computer Science"),
    pair("Physics II + lab", pairData.facts.physics_ii), pair("Other prerequisites", pairData.facts.other_prereqs));
  const terms = Object.entries(pairData.terms).map(([term, output]) =>
    [term === "fall-2026" ? "Fall 2026" : "Spring 2027", output]);
  const panels = terms.map(([heading, output]) => {
    const panel = el("section", undefined, "florida-level");
    panel.append(el("h3", heading));
    for (const [title, part] of [["Selected major prerequisite", output.screen], ["Credit / equivalence", output.credit],
      ["Applicant eligibility", output.eligibility], ["Actual admission", output.admission]]) {
      panel.append(el("h4", title), badge(part.status), el("p", part.reason, "fine"));
    }
    return panel;
  });
  timeline(...Object.values(pairData.term_bases).map(({label, scope}) => [label, scope]),
    ...[...new Set(Object.values(pairData.sources).map(({date}) => date))].map((date) =>
      [date, "Public advising source observed · publication date unknown"]),
    [pairData.retrospective_observation.observed_on, "Retrospective observation"]);
  announce(...terms.map(([heading, {screen}]) => ({heading, ...screen})));
  const scope = pairData.structured_scope;
  const before = el("section", undefined, "florida-level");
  const frame = el("dl");
  frame.append(pair("Institution", scope.institution), pair("College", scope.college), pair("Program", scope.program),
    pair("Check", scope.check), pair("Fall basis", pairData.term_bases["fall-2026"].label),
    pair("Spring basis", pairData.term_bases["spring-2027"].label),
    pair("Publication date", "unknown"), pair("Credit", pairData.decision_limits.credit),
    pair("Pathway", pairData.decision_limits.pathway), pair("Admission", pairData.decision_limits.admission));
  before.append(el("h3", "Before results"), frame, el("p", "Publication date: " + pairData.publication_date.status + ". " +
    pairData.publication_date.note, "fine"), el("p", pairData.advisor_question, "fine"));
  const observation = pairData.retrospective_observation;
  const retro = el("section", undefined, "florida-level");
  const retroRows = el("dl");
  for (const [term, row] of Object.entries(observation.cases)) {
    retroRows.append(pair(row.case_id + " · " + pairData.term_bases[term].label, row.reconciled_label + " · " + row.term_scope));
  }
  retro.append(el("h3", "Retrospective observation · " + observation.observed_on), el("p", observation.note, "fine"), retroRows);
  $("verdict").replaceChildren(inputs, before, ...panels, retro, el("p", pairData.scope, "fine"));
  const nodes = Object.entries(pairData.sources).map(([id, source]) => {
    const rule = el("div", undefined, "rule");
    rule.append(linkedSource({label: source.section, url: source.url}), el("p", id + " · observed " + source.date, "fine"),
      el("p", source.summary, "rule-summary"), el("p", "Limit: " + source.limit, "fine"));
    return rule;
  });
  const limits = el("div", undefined, "rule");
  limits.append(el("h3", "Limits"), ...pairData.limits.map((text) => el("p", text, "fine")));
  const events = el("div", undefined, "rule");
  events.append(el("h3", "Synthetic policy-stage fixtures · not real evidence"));
  for (const event of pairData.synthetic_policy_events) {
    events.append(el("p", event.label + " · " + event.observed_on + " · " + event.status, "fine"));
  }
  const provenance = el("div", undefined, "rule");
  provenance.append(el("h3", "Retrospective observation provenance"),
    el("p", "Artifact SHA-256 " + observation.artifact_sha256.slice(0, 12) + " · frozen manifest " +
      observation.manifest_sha256.slice(0, 12) + " · reconciliation " + observation.reconciliation_sha256.slice(0, 12), "fine"),
    ...Object.values(observation.cases).map((row) => el("p", row.evidence_ref + " · " +
      row.controlling_sources.join(", "), "fine")));
  $("evidence").replaceChildren(...nodes, provenance, limits, events);
}

function showRetrieval() {
  const bench = data.retrieval;
  const selected = bench.cases.find(({id}) => id === $("retrieval-case").value);
  $("retrieval-selection").textContent = selected?.query || "";
  if (!selected) return unavailable();
  const ids = [...new Set([...selected.scoped.applicable, ...selected.scoped.context_only])];
  timeline(...(ids.length
    ? ids.map((id) => [bench.sources[id].date, id + " · source date in export"])
    : [["No matched source", "No source date is available for this question."]]));
  const status = selected.scoped.applicable.length ? "Matched scope" : "No applicable rule";
  announce({status, reason: selected.scoped.explanation});
  const left = el("section", undefined, "florida-level");
  left.append(el("h3", "Scope-aware evidence"), badge(status),
    el("p", selected.scoped.explanation, "fine"));
  const readout = el("dl");
  for (const [title, method] of [["Scope and stage", "scoped"], ["BM25 search-only", "bm25"]]) {
    const score = bench.scores[method];
    readout.append(pair(title, score.exact + "/" + bench.cases.length + " exact; " +
      score.nonauthoritative_promotions + " noncontrolling clauses surfaced"));
  }
  $("verdict").replaceChildren(left, readout, el("p", bench.scope, "fine"));
  const proof = [];
  for (const [title, list] of [["Controlling scope or explicit boundary", selected.scoped.applicable],
    ["Context only", selected.scoped.context_only], ["Top search result · not an authority determination", selected.bm25_top1]]) {
    const group = el("div", undefined, "rule");
    group.append(el("h3", title));
    if (!list.length) group.append(el("p", "None", "fine"));
    for (const id of list) {
      const source = bench.sources[id];
      group.append(linkedSource({label: source.section, url:source.url}),
        el("p", id + " · " + source.date, "fine"), el("p", source.summary, "rule-summary"));
    }
    proof.push(group);
  }
  $("evidence").replaceChildren(...proof);
}

// Keep native options short. The selected case's full exported wording is shown below it.
const shortLabels = {
  "fall-complete": "CLAS CS Fall 2026 · Phys II lab present",
  "spring-complete": "CLAS CS Spring 2027 · Phys II lab present",
  "irsc-limited": "IRSC → UCF · limited access",
  "valencia-limited": "Valencia → UCF · limited access",
  "rollout-unknown": "IRSC→UCF Fall 2025 · start date unknown",
  "engineering-mismatch": "Engineering CS · Physics II",
  "clas-fall": "CLAS Fall · missing Physics II",
  "clas-fall-incomplete": "CLAS Fall · other courses missing",
  "clas-fall-unknown": "CLAS Fall · other courses unknown",
  "clas-spring": "CLAS Spring · missing Physics II",
  "clas-spring-ok": "CLAS Spring · Physics II present",
  "clas-term-unknown": "CLAS · term unknown",
  "irsc-before": "IRSC · Spring 2025 A.A.",
  "irsc-current-aa": "IRSC · Dec 2026 A.A.",
  "irsc-current-as": "IRSC · Dec 2026 A.S.",
  "irsc-rollout": "IRSC · Fall 2025 rollout",
  "valencia-current-aa": "Valencia · A.A.",
  "valencia-current-as": "Valencia · articulated A.S.",
  "valencia-unknown": "Valencia · credential unknown",
  "cps-aa-not-awarded": "Engineering CS · no A.A. yet",
  "cps-check-met": "Engineering CS · check met",
  "cps-lab-failed": "Engineering CS · lab below C",
  "cps-lab-unknown": "Engineering CS · lab unknown",
  "cps-too-few": "Engineering CS · tracking gap",
  "econ-calculus-alternate": "Economics · alternate calculus",
  "econ-stats-missing": "Economics · statistics missing",
  "econ-stats-unknown": "Economics · statistics unknown",
};

function versionContext() {
  for (const item of data.retrieval.cases) {
    const option = el("option", shortLabels[item.id] || item.query);
    option.value = item.id;
    $("retrieval-case").append(option);
  }
  $("retrieval-case").value = "irsc-limited";
  for (const [id, record] of Object.entries(data.versions.cases)) {
    const item = el("option", shortLabels[id] || record.label);
    item.value = id;
    $("version-case").append(item);
  }
  $("version-case").value = "clas-fall";
}

function showFlorida() {
  const record = data.florida.cases[$("florida-case").value];
  $("florida-selection").textContent = record?.label || "";
  if (!record) return unavailable();
  const unresolvedChecks = record.screen.checks.filter(({status}) => status === "Unknown");
  announce(record.statewide, {
    status: record.screen.status,
    reason: [...unresolvedChecks.map(({label}) => label + " is unknown."), record.screen.reason].join(" "),
  }, record.admission);
  const levels = [["Statewide A.A. route", record.statewide],
    ["Selected UF program check", record.screen], ["Actual admission", record.admission]];
  const inputs = el("dl");
  inputs.append(pair("Origin", record.origin), pair("Destination", record.destination),
    pair("Policy date", record.as_of));
  const sections = levels.map(([title, outcome]) => {
    const block = el("section", undefined, "florida-level");
    block.append(el("h3", title), badge(outcome.status), el("p", outcome.reason, "fine"));
    if (outcome.checks?.length) {
      const checklist = el("dl");
      for (const check of outcome.checks) {
        checklist.append(pair(check.label, check.status + (check.detail ? " · " + check.detail : "")));
      }
      block.append(checklist);
    }
    return block;
  });
  $("verdict").replaceChildren(...sections, inputs, el("p", data.florida.scope, "fine"));
  const sourceNodes = [];
  const unique = new Set([...record.statewide.sources, ...record.screen.sources]);
  const observations = [...new Set([...unique].map((id) => data.florida.sources[id].observed_on))];
  timeline([record.as_of, "Requested evaluation date"],
    ...observations.map((date) => [date, "Sources verified for the exported snapshot"]),
    ...(!observations.length ? [["December 3, 2026", "Only supported policy snapshot"]] : []));
  for (const id of unique) {
    const source = data.florida.sources[id];
    const rule = el("div", undefined, "rule florida-sources");
    rule.append(linkedSource(source), el("p", id + " · " + source.version + " · verified " + source.observed_on, "fine"),
      el("p", source.summary, "rule-summary"));
    sourceNodes.push(rule);
  }
  const fixture = el("details", undefined, "rule");
  fixture.append(el("summary", "Open hypothetical evidence"));
  const facts = el("dl");
  const aa = record.input.aa_awarded;
  facts.append(pair("Santa Fe A.A.", aa === true ? "Awarded" : (aa === false ? "Not awarded" : "Unknown")));
  for (const [course, grade] of Object.entries(record.input.courses)) {
    facts.append(pair(course, grade === "not-completed" ? "Not completed" : (grade || "Unknown")));
  }
  fixture.append(facts);
  $("evidence").replaceChildren(...sourceNodes, fixture);
}

function floridaContext() {
  const options = $("florida-case");
  for (const [id, record] of Object.entries(data.florida.cases)) {
    const item = el("option", shortLabels[id] || record.label);
    item.value = id;
    options.append(item);
  }
  options.value = "econ-complete";
  const report = data.florida.public_outcomes;
  for (const [name, count] of [["Applied", report.applicants], ["Admitted", report.admitted], ["Enrolled", report.enrolled]]) {
    const card = el("article", undefined, "score");
    card.append(el("p", name, "eyebrow"), el("strong", count.toLocaleString("en-US")),
      el("p", report.term + " · UF Main Campus", "fine"));
    $("uf-outcome-metrics").append(card);
  }
  $("uf-outcome-source").append(linkedSource(report.source), el("p", report.limit, "fine"));
  const evalResult = data.florida.evaluation;
  for (const [label, matches] of [["Scope-separated checks", evalResult.scope_separated_matches], ["A.A.-only baseline", evalResult.aa_only_matches]]) {
    const card = el("article", undefined, "score");
    card.append(el("p", label, "eyebrow"), el("strong", matches + " / " + evalResult.cases),
      el("p", "exact paired matches", "fine"));
    $("florida-scores").append(card);
  }
  $("florida-metric").textContent = evalResult.metric + " These are not admissions outcomes. " + evalResult.baseline;
}

function pairList(k, v) {
  const list = el("dl");
  list.append(pair(k, v));
  return list;
}

function compare() {
  const metrics = data.comparison.exact_matches;
  const entries = Object.entries(data.comparison.questions);
  for (const [label, metric] of [["Temporal graph", metrics.graph], ["Keyword baseline", metrics.keyword]]) {
    const card = el("article", undefined, "score");
    card.append(el("p", label, "eyebrow"), el("strong", metric + " / " + entries.length), el("p", "exact evidence-set matches", "fine"));
    $("scores").append(card);
  }
  for (const [question, result] of entries) {
    const item = el("article", undefined, "question");
    const detail = el("dl");
    for (const [label, ids] of [["Expected", result.expected], ["Temporal graph", result.graph], ["Keywords", result.keyword]]) {
      detail.append(pair(label, ids.join(", ") || "No evidence"));
    }
    item.append(el("h3", question), detail);
    $("questions").append(item);
  }
}

if (data) {
  floridaContext();
  versionContext();
  $("controls").addEventListener("change", update);
  $("controls").addEventListener("submit", (event) => event.preventDefault());
  update();
  compare();
  for (const id of ["controls", "public-outcomes", "florida-check", "comparison"]) $(id).hidden = false;
} else {
  const reason = "Local data could not load. Keep data.js in the parent showcase folder or regenerate it with python3 showcase/export.py.";
  $("verdict").replaceChildren(el("p", reason, "reason"));
  announce({status: "Data unavailable", reason});
}
