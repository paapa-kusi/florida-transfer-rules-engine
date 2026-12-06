"use strict";

function update() {
  const mode = $("mode").value;
  const historical = mode === "historical";
  if (renderMode(mode, {retrieval: showRetrieval, pair: showPair, versions: showVersions, florida: showFlorida})) return;
  const key = [$("audit-date").value, $("college").value, $("continuity").value].join("|");
  const record = historical ? data.historical.cases[$("historical-case").value] : data.audits[key];
  if (!record) {
    $("verdict").replaceChildren(el("p", "No result is available for these inputs."));
    $("evidence").replaceChildren();
    return;
  }
  renderAuditVerdict(record, historical);
  if (historical) return showHistoricalEvidence(record);
  renderAuditEvidence(record);
}

function showHistoricalEvidence(record) {
  const p = record.policy;
  const source = el("a", p.publisher + " · " + p.section);
  source.href = p.url;
  const approval = record.approval.approved_areas;
  $("evidence").replaceChildren(
    el("p", "Official rule · v" + p.version, "rule-label"),
    source, el("p", p.summary, "rule-summary"),
    pairList("Synthetic IGETC approval", approval ? approval.map((area) => "Area " + area).join(", ") : "Missing")
  );
}

function showVersions() {
  const record = data.versions.cases[$("version-case").value];
  const inputs = versionInputs(record);
  const main = record.inputs.lane === "uf-clas-cs" ? "screen" : "route";
  const panels = versionPanels(record, main);
  $("verdict").replaceChildren(inputs, ...panels, el("p", "Actual admission: Not determined. " + data.versions.scope, "fine"));
  showVersionEvidence(record.outputs.qualified[main].sources);
}

function showPair() {
  const pairData = data.clas_pair;
  renderPair(pairData, pairTerms(pairData));
}
function showRetrieval() {
  const bench = data.retrieval;
  const selected = bench.cases.find(({id}) => id === $("retrieval-case").value);
  const status = selected.scoped.applicable.length ? "Matched scope" : "No applicable rule";
  renderRetrieval(bench, selected, status);
}
function showFlorida() {
  const record = data.florida.cases[$("florida-case").value] || data.florida.cases["econ-complete"];
  const {inputs, sections} = floridaVerdict(record);
  $("verdict").replaceChildren(inputs, ...sections, el("p", data.florida.scope, "fine"));
  $("evidence").replaceChildren(...floridaEvidence(record, floridaSourceIds(record)));
}
if (data) {
  floridaContext();
  versionContext();
  $("controls").addEventListener("change", update);
  $("controls").addEventListener("submit", (event) => event.preventDefault());
  update();
  compare();
} else {
  $("verdict").replaceChildren(el("p", "Local data could not load. Regenerate it with python3 showcase/export.py."));
}
