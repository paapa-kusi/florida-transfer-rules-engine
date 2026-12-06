(() => {
  "use strict";

  const pilot = globalThis.transferPilot;
  const status = document.querySelector("#status");
  if (!pilot) {
    status.textContent = "Evidence data is unavailable. Open this page with its companion files.";
    return;
  }

  const { sources, passages } = pilot;
  const search = document.querySelector("#search");
  const institution = document.querySelector("#institution");
  const results = document.querySelector("#passages");
  const more = document.querySelector("#more");
  const clear = document.querySelector("#clear");
  const template = document.querySelector("#passage-template");
  const institutionNames = Object.fromEntries(
    Array.from(institution.options, ({ value, text }) => [value, text]),
  );
  const batchSize = 12;
  const formatDate = new Intl.DateTimeFormat("en-US", { dateStyle: "medium", timeZone: "UTC" });
  let matches = [];
  let shown = 0;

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

  function showMore(moveFocus) {
    const start = shown;
    const cards = matches.slice(start, start + batchSize).map(
      (record, index) => makeCard(record, start === 0 && index === 0),
    );
    results.append(...cards);
    shown += cards.length;
    const unit = matches.length === 1 ? "passage" : "passages";
    status.textContent = matches.length ? `Showing ${shown} of ${matches.length} ${unit}` : "No matching passages.";
    more.hidden = shown >= matches.length;
    if (moveFocus) cards[0]?.querySelector("summary").focus();
  }

  function filter() {
    const words = search.value.trim().toLowerCase().split(/\s+/u);
    matches = passages.filter((record) => recordMatches(record, words));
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
  clear.addEventListener("click", () => {
    search.value = "";
    institution.value = "";
    filter();
    search.focus();
  });
  more.addEventListener("click", () => showMore(true));
  filter();
})();
