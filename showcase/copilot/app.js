(() => {
  "use strict";

  const pilot = globalThis.transferPilot;
  const status = document.querySelector("#status");
  if (!pilot) {
    status.textContent = "Evidence data is unavailable. Open this page with its companion files.";
    return;
  }

  const { sources, passages, development, holdout_retrieval: holdout, holdout_generation: baseline } = pilot;
  const search = document.querySelector("#search");
  const institution = document.querySelector("#institution");
  const results = document.querySelector("#passages");
  const more = document.querySelector("#more");
  const clear = document.querySelector("#clear");
  const tryCourse = document.querySelector("#try-course");
  const template = document.querySelector("#passage-template");
  const course = document.querySelector("#course-example");
  const mappings = [...course.querySelectorAll("[data-sending]")];
  const institutionNames = Object.fromEntries(
    Array.from(institution.options, ({ value, text }) => [value, text]),
  );
  const batchSize = 12;
  const formatDate = new Intl.DateTimeFormat("en-US", { dateStyle: "medium", timeZone: "UTC" });
  let matches = [];
  let shown = 0;
  let mappingCount = 0;

  function addCell(row, value, detail) {
    const cell = row.insertCell();
    const secondary = document.createElement("small");
    secondary.textContent = detail;
    cell.append(value, secondary);
  }

  function addScore(row, hits, n, bounds) {
    const range = bounds?.map((bound) => (bound * 100).toFixed(1)).join("–");
    addCell(row, `${hits}/${n}`, range ? `${range}%` : "");
  }

  function showHoldout(dashboard) {
    dashboard.querySelector("#holdout-cohort").textContent =
      `${holdout.case_count} held-out questions in ${holdout.bootstrap.cluster_count} source-group clusters.`;
    for (const row of dashboard.querySelectorAll('[aria-labelledby="holdout-title"] tbody tr')) {
      for (const depth of ["hit_at_1", "hit_at_5"]) {
        const { hits, n } = holdout[depth].methods[row.dataset.method];
        addCell(row, `${hits}/${n}`, "");
      }
    }
    const delta = holdout.hit_at_1.paired.find((entry) => entry.first === "bm25" && entry.second === "embedding");
    const points = (fraction) => (fraction * 100).toFixed(1);
    const [lower, upper] = delta.delta_interval_95.map(points);
    dashboard.querySelector("#holdout-delta").textContent =
      `Nomic minus BM25 at top 1 was ${points(delta.second_minus_first)} percentage points (95% paired group bootstrap interval ${lower} to ${upper}).`;
  }

  function showBaseline(dashboard) {
    dashboard.querySelector("#baseline-cohort").textContent =
      `${baseline.model} on ${baseline.case_count} held-out questions.`;
    for (const row of dashboard.querySelectorAll('[aria-labelledby="baseline-title"] tbody tr')) {
      const result = baseline.methods[row.dataset.method];
      for (const field of ["disposition_match", "abstention_rate"]) {
        const { numerator, denominator, bootstrap } = result[field];
        addScore(row, numerator, denominator, bootstrap.interval);
      }
      const { p50, p95 } = result.latency;
      addCell(row, `p50 ${p50.toFixed(2)} s`, `p95 ${p95.toFixed(2)} s`);
    }
  }

  function showDevelopment() {
    const { retrieval, generation } = development;
    const dashboard = document.querySelector("#development");
    dashboard.querySelector("#retrieval-cohort").textContent =
      `${retrieval.case_count} development questions across ${retrieval.passages} passages. Embeddings use ${retrieval.model}.`;
    dashboard.querySelector("#generation-model").textContent =
      `${generation.model} on ${generation.case_count} UF development questions.`;
    for (const row of dashboard.querySelectorAll('[aria-labelledby="retrieval-title"] tbody tr')) {
      for (const k of [1, 5]) {
        const { hits, n, wilson_95 } = retrieval.metrics[row.dataset.method][k];
        addScore(row, hits, n, wilson_95);
      }
    }
    for (const row of dashboard.querySelectorAll('[aria-labelledby="generation-title"] tbody tr')) {
      const result = generation.methods[row.dataset.method];
      addScore(row, result.reference_disposition_matches, result.n, result.wilson95_disposition);
      addCell(row, `Median ${result.seconds_p50.toFixed(3)} s`, `p95 ${result.seconds_p95_nearest_rank.toFixed(3)} s`);
    }
    showHoldout(dashboard);
    showBaseline(dashboard);
    dashboard.hidden = false;
  }

  function formatTerm(term) {
    return term ? term[0].toUpperCase() + term.slice(1).replace("-", " ") : "";
  }

  function recordMatches(record, words) {
    const source = sources[record.source_id];
    const text = [institutionNames[source.institution], source.title,
      record.question, record.locator, record.text, formatTerm(record.target_term)].join(" ").toLowerCase();
    return (!institution.value || source.institution === institution.value)
      && words.every((word) => text.includes(word));
  }

  function fillProvenance(card, record, source) {
    card.querySelector(".institution").textContent = institutionNames[source.institution];
    card.querySelector(".locator").textContent = record.locator;
    card.querySelector(".version").textContent = source.version;
    const observed = card.querySelector(".observed");
    observed.dateTime = record.observed_on;
    observed.textContent = formatDate.format(new Date(record.observed_on));
    if (record.target_term) {
      card.querySelector(".term").textContent = formatTerm(record.target_term);
      card.querySelector(".term-row").hidden = false;
    }
  }

  function makeCard(record, open) {
    const card = template.content.firstElementChild.cloneNode(true);
    const source = sources[record.source_id];
    card.open = open;
    card.querySelector(".tag").textContent = source.institution;
    card.querySelector(".passage-heading").textContent = record.question ?? record.locator;
    const lineage = record.faq ? "Published FAQ example" : "Published policy evidence";
    card.querySelector(".lineage").textContent = lineage;
    card.querySelector(".paraphrase").textContent = record.text;
    fillProvenance(card, record, source);
    const citation = card.querySelector(".citation");
    citation.href = record.url;
    citation.textContent = `Read ${source.title}\u00A0↗`;
    card.querySelector(".publisher").textContent = source.publisher;
    return card;
  }

  function filterMappings(words) {
    const context = "ACG2021 UF University of Florida Warrington business tracking prerequisite course mapping equivalency";
    for (const mapping of mappings) {
      const text = `${mapping.textContent} ${context}`.toLowerCase();
      const matchesInstitution = ["", "UF", mapping.dataset.sending].includes(institution.value);
      mapping.hidden = !words.length || !matchesInstitution || !words.every((word) => text.includes(word));
    }
    mappingCount = mappings.filter((mapping) => !mapping.hidden).length;
    course.hidden = !mappingCount;
  }

  function showMore(moveFocus) {
    const start = shown;
    const cards = matches.slice(start, start + batchSize).map(
      (record, index) => makeCard(record, start === 0 && index === 0),
    );
    results.append(...cards);
    shown += cards.length;
    const unit = matches.length === 1 ? "passage" : "passages";
    const passageCount = matches.length ? `Showing ${shown} of ${matches.length} ${unit}` : "No matching passages.";
    const mappingLabel = mappingCount === 1 ? "course mapping" : "course mappings";
    status.textContent = mappingCount ? `${mappingCount} ${mappingLabel} · ${passageCount}` : passageCount;
    more.hidden = shown >= matches.length;
    if (moveFocus) cards[0]?.querySelector("summary").focus();
  }

  function filter() {
    const words = search.value.trim().toLowerCase().split(/\s+/u).filter(Boolean);
    matches = passages.filter((record) => recordMatches(record, words));
    filterMappings(words);
    clear.hidden = !search.value && !institution.value;
    results.replaceChildren();
    shown = 0;
    showMore(false);
  }

  document.querySelector("#total-passages").textContent = passages.length;
  document.querySelector("#total-sources").textContent = Object.keys(sources).length;
  document.querySelector(".totals").hidden = false;
  document.querySelector(".filters").hidden = false;
  search.addEventListener("input", filter);
  institution.addEventListener("change", filter);
  tryCourse.addEventListener("click", () => {
    search.value = "ACG 2021";
    institution.value = "";
    filter();
    search.focus();
  });
  clear.addEventListener("click", () => {
    search.value = "";
    institution.value = "";
    filter();
    search.focus();
  });
  more.addEventListener("click", () => showMore(true));
  showDevelopment();
  filter();
})();
