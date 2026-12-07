(() => {
  "use strict";

  const pilot = globalThis.transferPilot;
  const status = document.querySelector("#status");
  if (!pilot) {
    status.textContent = "Evidence data is unavailable. Open this page with its companion files.";
    return;
  }

  const { sources, passages, physics_check: physics } = pilot;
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

  const summaries = {
    MET: ["Requirement met", "The reported lecture and lab satisfy this Physics II prerequisite."],
    NOT_MET: ["Requirement not met", "Both the lecture and its corresponding lab must be complete before transfer."],
    INSUFFICIENT_EVIDENCE: ["Completion not established", "Confirm whether you will complete both components before transfer."],
  };
  const check = document.querySelector("#student-check form");
  const lecture = check.querySelector("#lecture");
  const lab = check.querySelector("#lab");
  const checkResult = document.querySelector("#check-result");

  const ruleUrl = "https://www.advising.ufl.edu/clas-transfer-center/prospective-students/";
  const sourceTitles = new Map([
    ["UF-CLAS-CS-PREREQ-AND-LAB", "Course list"],
    ["UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE", "Application-term rule"],
  ]);

  function checkSummary(row) {
    if (!Array.isArray(row?.citations)) return null;
    if (row.decision === null && row.reason === "INSUFFICIENT_EVIDENCE" && !row.citations.length) {
      return summaries.INSUFFICIENT_EVIDENCE;
    }
    if (!["MET", "NOT_MET"].includes(row.decision) || row.reason !== null) return null;
    return matchingCitations(row.citations) ? summaries[row.decision] : null;
  }

  function matchingCitations(citations) {
    const ids = new Set(citations.map(citation => citation?.clause_id));
    return ids.size === sourceTitles.size && citations.length === sourceTitles.size
      && citations.every(citation => sourceTitles.has(citation?.clause_id)
        && citation.source_url === ruleUrl && citation.observed_on === "2026-12-06");
  }

  function sourceLink(citation) {
    const item = document.createElement("li");
    const link = document.createElement("a");
    link.href = citation.source_url;
    link.dataset.clause = citation.clause_id;
    const title = sourceTitles.get(citation.clause_id);
    link.textContent = `UF Computer Science · ${title}`;
    const observed = formatDate.format(new Date(citation.observed_on));
    item.append(link, ` · observed ${observed}`);
    return item;
  }

  function showCheck(event) {
    event.preventDefault();
    const row = physics.find(item => item?.lecture === lecture.value && item.lab === lab.value);
    const summary = checkSummary(row);
    const fallback = ["Check unavailable", "Use the UF transfer advising link above."];
    const [title, detail] = summary ?? fallback;
    const heading = document.createElement("strong");
    const message = document.createElement("p");
    const citations = document.createElement("ul");
    heading.textContent = title;
    message.textContent = detail;
    checkResult.replaceChildren(heading, message);
    if (summary && row.citations.length) {
      citations.append(...row.citations.map(sourceLink));
      checkResult.append(citations);
    }
  }

  if (Array.isArray(physics) && physics.length === 9) {
    check.addEventListener("submit", showCheck);
    check.addEventListener("change", () => checkResult.replaceChildren());
    check.hidden = false;
    document.querySelector("#check-unavailable").hidden = true;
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

  document.querySelector(".side .filters").hidden = false;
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
  filter();
})();
