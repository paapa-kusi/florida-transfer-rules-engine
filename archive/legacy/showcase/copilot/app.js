(() => {
  "use strict";

  const pilot = globalThis.transferPilot;
  const status = document.querySelector("#status");
  const unavailable = document.querySelector("#check-unavailable");
  unavailable.textContent = "Check unavailable. Reopen this page with its included evidence or use UF transfer advising below.";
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
    MET: ["Requirement met", "Based on your answers, this prerequisite is complete if UF accepts your lecture and lab as the required courses."],
    NOT_MET: ["Requirement not met", "Both the lecture and its corresponding lab must be complete before transfer."],
    INSUFFICIENT_EVIDENCE: ["Completion not established", "Your answers leave completion by transfer uncertain. Your current school can confirm your schedule. UF can confirm which courses count."],
  };
  const check = document.querySelector("#student-check form");
  const lecture = check.querySelector("#lecture");
  const lab = check.querySelector("#lab");
  const checkResult = document.querySelector("#check-result");

  const ruleUrl = "https://www.advising.ufl.edu/clas-transfer-center/prospective-students/";
  const sourceNotes = new Map([
    ["UF-CLAS-CS-PREREQ-AND-LAB", ["Physics II with lab", "PHY 2054 or PHY 2049 requires its corresponding lab."]],
    ["UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE", ["Application-term rule", "Starting with Spring 2027 applications, complete Physics II with lab before transfer."]],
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
    return ids.size === sourceNotes.size && citations.length === sourceNotes.size
      && citations.every(citation => sourceNotes.has(citation?.clause_id)
        && citation.capture_kind === "registry"
        && citation.source_sha256 === "6b31d60d1af12054633b1295cd0e3210b3805c186646539d4f2a7e47e2f48c4f"
        && citation.source_url === ruleUrl && citation.observed_on === "2026-12-06");
  }

  function sourceLink(citation) {
    const item = document.createElement("li");
    const link = document.createElement("a");
    link.href = citation.source_url;
    link.dataset.clause = citation.clause_id;
    const [title, rule] = sourceNotes.get(citation.clause_id);
    link.textContent = `UF Computer Science · ${title}`;
    const observed = formatDate.format(new Date(citation.observed_on));
    item.append(rule + " ", link, ` · observed ${observed}`);
    return item;
  }

  function showCheck(event) {
    event.preventDefault();
    const outside = unsupported();
    if (outside) return display("Not covered yet",
      "On your destination’s official admissions site, look for Transfer Admissions or search for “transfer advising”. Bring your course code, planned major, and entry term. " +
      `You can also revise the “${outside}” selection. Coverage is UF residential CLAS Computer Science, Spring 2027 application, Physics II with lab.`);
    if (!application.checked) return display("Confirm your UF application term", "Check the Spring 2027 confirmation or ask UF transfer advising.");
    const rows = physics.filter(item => item?.lecture === lecture.value && item.lab === lab.value);
    const row = rows.length === 1 && rows[0];
    const summary = checkSummary(row);
    if (!summary) return display("Check unavailable", "Reopen the page with its companion files or use UF transfer advising below.");
    const missing = componentsWith("MISSING");
    const uncertain = componentsWith("UNKNOWN");
    const action = missing ? `Plan to complete ${missing} before transfer` : uncertain
      ? `Check your completion plans for ${uncertain}` : "Confirm with UF that your courses count";
    const completion = missing && uncertain ? ` Also confirm with your current school whether you will finish ${uncertain}.` : "";
    display(action, resultItem({MET:"✓", NOT_MET:"△", INSUFFICIENT_EVIDENCE:"?"}[row.decision ?? row.reason], "Major prerequisite", `${summary[0]}. ${summary[1]}${completion}`));
    checkResult.dataset.state = row.decision ?? row.reason;
    const context = document.createElement("p");
    const selected = field => check.elements[field].selectedOptions[0].textContent;
    context.textContent = `UF requirement: ${selected("course")}. Sending-school planning context: ${selected("origin")}.`;
    checkResult.firstElementChild.after(context);
    if (row.citations.length) {
      const citations = document.createElement("ul");
      citations.append(...row.citations.map(sourceLink));
      checkResult.append(citations);
    }
    checkResult.append(resultItem("◇", "Transfer credit", "This check can’t determine whether UF will award transfer credit."),
      resultItem("?", "We can’t determine this from published evidence",
        `Bring your sending school’s lecture and lab descriptions or syllabi to UF advising. Ask which courses count toward this prerequisite and what else the application requires.`));
  }

  function resultItem(icon, title, text) {
    const item = document.createElement("p");
    item.className = "result-item";
    const label = document.createElement("strong");
    const symbol = document.createElement("span");
    symbol.setAttribute("aria-hidden", "true");
    symbol.textContent = icon + " ";
    label.append(symbol, title);
    item.append(label, text);
    return item;
  }

  function display(title, detail) {
    delete checkResult.dataset.state;
    const heading = document.createElement("h2");
    heading.textContent = title;
    if (typeof detail === "string") {
      const paragraph = document.createElement("p");
      paragraph.textContent = detail;
      checkResult.replaceChildren(heading, paragraph);
    } else {
      checkResult.replaceChildren(heading, detail);
    }
  }

  function componentsWith(value) {
    return [lecture, lab].filter(field => field.value === value)
      .map(field => field === lecture ? "the lecture" : "the corresponding lab").join(" and ");
  }

  const application = check.querySelector("#application");
  const supported = { origin: ["sf", "fscj", "other"], destination: ["uf"], major: ["cs"], term: ["spring"], course: ["2049", "2054"] };
  function unsupported() {
    const field = Object.keys(supported).find(id => !supported[id].includes(check.elements[id].value));
    return field && check.elements[field].labels[0].firstChild.textContent.trim();
  }

  function updatePlan(event) {
    checkResult.replaceChildren();
    if (event.target.id === "course") lecture.value = lab.value = "UNKNOWN";
    if (event.target.id !== "origin" && Object.hasOwn(supported, event.target.id)) application.checked = false;
    document.querySelector("#scope").hidden = Boolean(unsupported());
    document.querySelector("#components").hidden = !application.checked || Boolean(unsupported());
  }

  if (Array.isArray(physics) && physics.length === 9) {
    check.addEventListener("submit", event => {
      showCheck(event);
      checkResult.focus();
    });
    check.addEventListener("change", updatePlan);
    check.hidden = false;
    unavailable.hidden = true;
  }

  function formatTerm(term) {
    return term ? term[0].toUpperCase() + term.slice(1).replace("-", " ") : "";
  }

  function recordMatches(record, words) {
    const source = sources[record.source_id];
    const courseName = /\bPHY\s*20(?:49|54)\b/i.test(record.text) ? "Physics II" : "";
    const text = [courseName, institutionNames[source.institution], source.title,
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
    if (typeof record.url === "string" && URL.canParse(record.url)) {
      const url = new URL(record.url);
      if (url.protocol === "https:" && !url.username && !url.password) citation.href = url.href;
    }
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

  search.closest(".filters").hidden = false;
  search.addEventListener("input", filter);
  institution.addEventListener("change", filter);
  function setQuery(query) {
    search.value = query;
    institution.value = "";
    filter();
    search.focus();
  }
  tryCourse.addEventListener("click", () => setQuery("ACG 2021"));
  clear.addEventListener("click", () => setQuery(""));
  more.addEventListener("click", () => showMore(true));
  filter();
})();
