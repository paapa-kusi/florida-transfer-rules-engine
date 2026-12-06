"use strict";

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
  if (renderMode(mode, {retrieval: showRetrieval, pair: showPair, versions: showVersions, florida: showFlorida})) return;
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
  if (historical) return showHistoricalEvidence(record);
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

function showHistoricalEvidence(record) {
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
}

function showVersions() {
  const record = data.versions.cases[$("version-case").value];
  $("version-selection").textContent = record?.label || "";
  if (!record) return unavailable();
  const inputs = versionInputs(record);
  const main = record.inputs.lane === "uf-clas-cs" ? "screen" : "route";
  const current = record.outputs.qualified[main];
  announce(current);
  timeline([record.inputs.term.replaceAll("-", " "), "Selected term or policy snapshot"],
    ...current.sources.map((id) => [data.versions.sources[id].date, id + " · source date in export"]));
  const panels = versionPanels(record, main);
  $("verdict").replaceChildren(...panels, inputs, el("p", "Actual admission: Not determined. " + data.versions.scope, "fine"));
  showVersionEvidence(record.outputs.qualified[main].sources);
}

function showPair() {
  const pairData = data.clas_pair;
  const terms = pairTerms(pairData);
  timeline(...Object.values(pairData.term_bases).map(({label, scope}) => [label, scope]),
    ...[...new Set(Object.values(pairData.sources).map(({date}) => date))].map((date) =>
      [date, "Public advising source observed · publication date unknown"]),
    [pairData.retrospective_observation.observed_on, "Retrospective observation"]);
  announce(...terms.map(([heading, {screen}]) => ({heading, ...screen})));
  renderPair(pairData, terms);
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
  renderRetrieval(bench, selected, status);
}
// Keep native options short. The selected case's full exported wording is shown below it.
const shortLabels = {
  "fall-complete": "Fall 2026 · Physics II lab done",
  "spring-complete": "Spring 2027 · Physics II lab done",
  "irsc-limited": "IRSC → UCF · limited access",
  "valencia-limited": "Valencia → UCF · limited access",
  "rollout-unknown": "IRSC Fall 2025 · start unknown",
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

function showFlorida() {
  const record = data.florida.cases[$("florida-case").value];
  $("florida-selection").textContent = record?.label || "";
  if (!record) return unavailable();
  const unresolvedChecks = record.screen.checks.filter(({status}) => status === "Unknown");
  announce(record.statewide, {
    status: record.screen.status,
    reason: [...unresolvedChecks.map(({label}) => label + " is unknown."), record.screen.reason].join(" "),
  }, record.admission);
  const {inputs, sections} = floridaVerdict(record);
  $("verdict").replaceChildren(...sections, inputs, el("p", data.florida.scope, "fine"));
  const unique = floridaSourceIds(record);
  const observations = [...new Set([...unique].map((id) => data.florida.sources[id].observed_on))];
  timeline([record.as_of, "Requested evaluation date"],
    ...observations.map((date) => [date, "Sources verified for the exported snapshot"]),
    ...(!observations.length ? [["December 3, 2026", "Only supported policy snapshot"]] : []));
  $("evidence").replaceChildren(...floridaEvidence(record, unique, true));
}
if (data) {
  floridaContext(shortLabels);
  versionContext(shortLabels);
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
