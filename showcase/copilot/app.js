(() => {
  "use strict";

  const find = id => document.getElementById(id);
  const navigation = Array.from(document.querySelectorAll(".bar nav a"));
  function markView() {
    const view = ["#student-check", "#proof"].includes(location.hash) ? location.hash : "#audit";
    for (const link of navigation) {
      if (link.hash === view) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    }
  }
  window.addEventListener("hashchange", markView);
  markView();

  const engine = globalThis.transferAudit;
  const data = globalThis.transferAuditData;
  if (!engine || !data) return;
  const routes = engine.supportedRoutes(data);
  if (!routes.length) return;

  const origin = find("audit-origin");
  const destination = find("audit-destination");
  const program = find("audit-program");
  const term = find("audit-term");
  const coursesList = find("audit-courses");
  const codeInput = find("audit-code");
  const statusInput = find("audit-course-status");
  const add = find("audit-add");
  const maxCourses = 8;
  const formatDate = new Intl.DateTimeFormat("en-US", { dateStyle: "medium", timeZone: "UTC" });
  const names = {
    "University of Florida": "UF",
    "University of South Florida": "USF",
    "University of Central Florida": "UCF",
    "Florida State College at Jacksonville": "FSCJ",
  };
  const statusNames = { completed: "Completed", in_progress: "In progress" };
  const rowNames = {
    equivalent: "Published match",
    no_equivalent: "Published no equivalent",
    no_evidence: "No published evidence found",
    partial_bundle: "Partial bundle",
    conflicting_evidence: "Conflicting sources",
  };
  const requirementNames = {
    completed: "Matched coursework",
    in_progress: "In progress",
    missing: "Missing from your list",
    no_evidence: "Check with advising",
  };
  const presetCandidates = [
    { label: "FSCJ accounting example", origin: "Florida State College at Jacksonville",
      destination: "University of Florida", program: "Business prerequisites", course: "ACG2021", kind: "equivalent" },
    { label: "Broward two-course example", origin: "Broward College", destination: "University of Florida",
      program: "Business prerequisites", course: "ACG2001", kind: "partial_bundle" },
    { label: "Miami Dade to USF example", origin: "Miami Dade College", destination: "University of South Florida",
      program: "", course: "ACG1003", kind: "no_equivalent" },
    { label: "Santa Fe physics example", origin: "Santa Fe College", destination: "University of Florida",
      program: "Computer Science (CISE)", course: "PHY2048", kind: "equivalent" },
  ];
  let courses = [];
  let isExample = false;

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function formatCode(code) {
    return code.replace(/^([A-Z]{2,5})(?=\d)/u, "$1 ");
  }

  function formatCodes(codes) {
    return codes.map(formatCode).join(" + ");
  }

  function setOptions(select, values, preferred, labels = {}) {
    select.replaceChildren(...values.map(value => new Option(labels[value] ?? value, value)));
    if (values.includes(preferred)) select.value = preferred;
  }

  function setRoute(preferredDestination = destination.value, preferredProgram = program.value) {
    const outgoing = routes.filter(route => route.origin === origin.value);
    setOptions(destination, outgoing.map(route => route.destination), preferredDestination);
    const selected = outgoing.find(route => route.destination === destination.value);
    const scopes = selected.programs?.length ? selected.programs : [""];
    setOptions(program, scopes, preferredProgram, {
      "": "Equivalencies", "Business prerequisites": "Business prereqs", "Computer Science (CISE)": "UF CS (CISE)",
    });
  }

  function query() {
    return { origin: origin.value, destination: destination.value, program: program.value,
      term: term.value || undefined, courses };
  }

  function setSuggestions() {
    const list = find("audit-suggestions");
    const prefix = codeInput.value.trim();
    if (!prefix) {
      list.replaceChildren();
      return;
    }
    const suggestions = engine.suggestCourses(data, { ...query(), prefix })
      .filter(code => !courses.some(course => course.code === code))
      .slice(0, 20);
    list.replaceChildren(...suggestions.map(code => new Option(formatCode(code), formatCode(code))));
  }

  const publisherLabels = new Map([
    ["catalog.ufl.edu", "UF course catalog"],
    ["catalog.fscj.edu", "FSCJ course catalog"],
    ["cloud.usf.edu", "USF course catalog"],
    ["registrar.ufl.edu", "UF Registrar statewide numbering rule"],
    ["cise.ufl.edu", "UF CISE transfer requirements"],
    ["epublic.sfcollege.edu", "Santa Fe course catalog"],
    ["csprod-ss.net.ucf.edu", "UCF transfer equivalency lookup"],
    ["main.d15lv3xo04q0ui.amplifyapp.com", "USF transfer equivalency lookup"],
  ]);

  function sourceLabel(url, context) {
    if (url.hostname === "warrington.ufl.edu") {
      if (url.pathname.includes("equivalencies")) return "UF Warrington mapping table";
      if (context === "requirements") return "UF business prerequisite checklist";
    }
    const fallback = context === "requirements" ? "Program prerequisites" : "Published source";
    return publisherLabels.get(url.hostname) ?? fallback + " (" + url.hostname.replace(/^www\./u, "") + ")";
  }

  function appendObservation(item, record) {
    if (/^\d+$/u.test(String(record.source_record))) item.append(" · record " + record.source_record);
    if (!record.observed_on) return;
    const date = new Date(record.observed_on);
    if (!Number.isFinite(date.valueOf())) return;
    const observed = element("time", formatDate.format(date));
    observed.dateTime = record.observed_on;
    item.append(" · observed ", observed);
  }

  function citations(evidence, context) {
    const links = element("ul", "", "audit-citations");
    const shown = new Set();
    for (const record of evidence ?? []) {
      if (!URL.canParse(record.source_url)) continue;
      const url = new URL(record.source_url);
      const key = JSON.stringify([url.href, record.observed_on, record.source_record]);
      if (url.protocol !== "https:" || url.username || url.password || shown.has(key)) continue;
      shown.add(key);
      const item = element("li");
      const link = element("a", sourceLabel(url, context));
      link.href = url.href;
      item.append(link);
      appendObservation(item, record);
      links.append(item);
    }
    return links.childElementCount ? links : null;
  }

  function usesStatewideRule(row) {
    return row.kind === "equivalent" && row.evidence.some(record => record.evidence_kind === "scns");
  }

  function rowName(row) {
    return usesStatewideRule(row) ? "Statewide course match" : rowNames[row.kind];
  }

  function renderRow(row) {
    const card = element("article", "", "audit-result-row");
    card.dataset.kind = row.kind;
    const identity = element("div", "", "audit-result-identity");
    const path = element("h3");
    path.append(formatCodes(row.codes));
    if (row.target) {
      path.append(" ", element("span", "→", "audit-arrow"), " ", `${names[destination.value] ?? destination.value} ${formatCode(row.target)}`);
    }
    identity.append(element("span", rowName(row), "audit-state"), path);
    card.append(identity);
    if (row.kind === "partial_bundle") {
      if (row.missing.length) card.append(element("p", `Add ${formatCodes(row.missing)} to check the full published bundle.`));
      if (row.inProgress.length) {
        const verb = row.inProgress.length === 1 ? "is" : "are";
        card.append(element("p", `${formatCodes(row.inProgress)} ${verb} in progress. Finish every course in the published bundle.`));
      }
    } else if (row.kind === "equivalent" && row.inProgress.length) {
      card.append(element("p", "Your course is in progress."));
    } else if (row.kind === "no_evidence") {
      const message = term.value
        ? `The available sources don’t establish a match for ${term.value}. Check the published snapshot or ask the receiving university.`
        : "Ask transfer advising to review your course code and syllabus.";
      card.append(element("p", message));
    } else if (row.kind === "no_equivalent") {
      card.append(element("p", "The receiving university’s lookup explicitly lists no equivalent."));
    } else if (row.kind === "conflicting_evidence") {
      card.append(element("p", "Ask transfer advising which source applies to your course and term."));
    }
    if (usesStatewideRule(row)) {
      card.append(element("p", "Both catalogs list the same Florida course number. See the UF Registrar’s statewide numbering rule."));
    }
    if (row.timeScope === "observed") {
      const dated = row.evidence.some(record => record.effective_from || record.effective_to);
      const note = dated ? "Published snapshot. Check the source for its effective dates."
        : "Effective term unstated. This is what the university published when observed.";
      card.append(element("p", note, "audit-time"));
    } else if (row.timeScope === "term") {
      card.append(element("p", `Published evidence covers ${term.value}.`, "audit-time"));
    }
    const links = citations(row.evidence, "mapping");
    if (links) card.append(links);
    if (row.hours && (row.hours.difference || usesStatewideRule(row))) {
      const note = element("div", "", "audit-hours");
      const from = names[origin.value] ?? origin.value;
      const to = names[destination.value] ?? destination.value;
      const gap = Math.abs(row.hours.difference);
      const source = row.hours.source;
      const target = row.hours.target;
      const label = gap ? `Catalog credit gap · ${gap} ${gap === 1 ? "credit" : "credits"}` : "Catalog credit hours";
      const creditText = `${from} lists ${source} ${source === 1 ? "credit" : "credits"}, and ${to} lists ${target} ${target === 1 ? "credit" : "credits"}.`;
      const guidance = gap ? " Ask how the receiving university records the credit." : "";
      note.append(element("strong", label), element("p", creditText + guidance));
      const hourSources = citations(row.hours.evidence, "hours");
      if (hourSources) note.append(hourSources);
      card.append(note);
    }
    return card;
  }

  function renderRequirements(requirements, scopeNote) {
    const section = element("section", "", "audit-requirements");
    section.append(element("h3", "Program prerequisites"));
    if (!requirements.length) {
      const message = term.value ? `This audit has no verified program checklist for ${term.value}.`
        : "This route has course mapping evidence. Ask the receiving university for its program checklist.";
      section.append(element("p", message, "audit-hint"));
      return section;
    }
    const list = element("ul", "", "audit-requirement-list");
    const evidence = [];
    for (const requirement of requirements) {
      const item = element("li");
      item.dataset.status = requirement.status;
      const choices = [requirement.code, ...(requirement.alternatives ?? [])].map(formatCode).join(" or ");
      item.append(element("strong", choices), element("span", requirementNames[requirement.status]));
      list.append(item);
      evidence.push(...(requirement.evidence ?? []));
    }
    section.append(list);
    if (scopeNote) section.append(element("p", scopeNote, "audit-hint"));
    if (term.value && requirements.every(requirement => requirement.status === "no_evidence")) {
      section.append(element("p", `The published checklist doesn’t establish requirements for ${term.value}.`, "audit-hint"));
    }
    const links = citations(evidence, "requirements");
    if (links) section.append(links);
    return section;
  }

  function updateResults(announce = true) {
    const report = find("audit-results");
    const route = `${origin.value} → ${destination.value}${program.value ? ` · ${program.value}` : ""}`;
    find("audit-context").textContent = `${isExample ? "Example plan · " : ""}${route}`;
    if (!courses.length) {
      report.replaceChildren(element("p", "Add a course to compare it with published matches and program prerequisites.", "audit-empty"));
      if (announce) find("audit-announcement").textContent = "No courses to audit.";
      return;
    }
    const result = engine.audit(data, query());
    const count = result.rows.filter(row => row.kind === "equivalent").length;
    report.replaceChildren(...result.rows.map(renderRow), renderRequirements(result.requirements, result.requirementScopeNote));
    if (announce) {
      const status = `${courses.length} ${courses.length === 1 ? "course" : "courses"}. ${count} published ${count === 1 ? "match" : "matches"}.`;
      const changes = [...new Set(result.rows.map(rowName))].join(", ");
      find("audit-announcement").textContent = `${status} ${changes}`;
    }
  }

  function renderCourses() {
    const rows = courses.map((course, index) => {
      const name = formatCode(course.code);
      const item = element("li");
      const title = element("strong", name);
      const status = element("select");
      status.setAttribute("aria-label", `Status for ${name}`);
      setOptions(status, Object.keys(statusNames), course.status, statusNames);
      status.addEventListener("change", () => {
        isExample = false;
        course.status = status.value;
        updateResults();
      });
      const remove = element("button", "×", "audit-remove");
      remove.type = "button";
      remove.setAttribute("aria-label", `Remove ${name}`);
      remove.addEventListener("click", () => {
        isExample = false;
        courses.splice(index, 1);
        updateEditor();
        const next = coursesList.children[Math.min(index, courses.length - 1)]?.querySelector("button");
        (next ?? codeInput).focus();
      });
      item.append(title, status, remove);
      return item;
    });
    coursesList.replaceChildren(...rows);
  }

  function updateEditor(announce = true) {
    renderCourses();
    const atLimit = courses.length === maxCourses;
    find("audit-total").textContent = `${courses.length} of ${maxCourses}`;
    find("audit-form-message").textContent = atLimit ? "Remove a course to add another." : "";
    for (const field of add.elements) field.disabled = atLimit;
    setSuggestions();
    updateResults(announce);
  }

  const presets = presetCandidates.filter(item => {
    const route = routes.find(route => route.origin === item.origin && route.destination === item.destination);
    if (!route || (item.program ? !route.programs.includes(item.program) : route.programs.length)) return false;
    const result = engine.audit(data, { ...item, courses: [{ code: item.course, status: "completed" }] });
    return result.rows.some(row => row.kind === item.kind);
  });

  function choosePreset(preset, announce = true) {
    origin.value = preset.origin;
    setRoute(preset.destination, preset.program);
    term.value = "";
    codeInput.value = "";
    statusInput.value = "completed";
    isExample = true;
    courses = [{ code: preset.course, status: "completed" }];
    updateEditor(announce);
  }

  setOptions(origin, [...new Set(routes.map(route => route.origin))], "");
  if (presets.length) {
    const examples = find("audit-examples");
    const buttons = find("audit-presets");
    for (const preset of presets) {
      const button = element("button", preset.label);
      button.type = "button";
      button.addEventListener("click", () => choosePreset(preset));
      buttons.append(button);
    }
    examples.hidden = false;
    choosePreset(presets[0], false);
  } else {
    setRoute();
    updateEditor(false);
  }

  origin.addEventListener("change", () => {
    isExample = false;
    courses = [];
    codeInput.value = "";
    setRoute();
    updateEditor();
  });
  destination.addEventListener("change", () => {
    isExample = false;
    setRoute();
    setSuggestions();
    updateResults();
  });
  program.addEventListener("change", () => {
    isExample = false;
    setSuggestions();
    updateResults();
  });
  term.addEventListener("change", () => {
    term.value = term.value.trim();
    updateResults();
  });
  term.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.isComposing) term.blur();
  });
  codeInput.addEventListener("input", () => {
    find("audit-form-message").textContent = "";
    setSuggestions();
  });
  add.addEventListener("submit", event => {
    event.preventDefault();
    if (courses.length >= maxCourses) return;
    const code = codeInput.value.trim().toUpperCase().replace(/\s+/gu, "");
    const message = find("audit-form-message");
    if (!/^[A-Z]{2,5}\d{3,5}[A-Z]?$/u.test(code)) {
      message.textContent = "Enter a course code such as ACG 2021 or PHY 2049L.";
      codeInput.focus();
      return;
    }
    if (courses.some(course => course.code === code)) {
      message.textContent = `${formatCode(code)} is already on your course list.`;
      codeInput.focus();
      return;
    }
    isExample = false;
    courses.push({ code, status: statusInput.value });
    codeInput.value = "";
    updateEditor();
    if (courses.length === maxCourses) coursesList.lastElementChild.querySelector("select").focus();
    else codeInput.focus();
  });

  find("audit-unavailable").hidden = true;
  find("audit-editor").hidden = false;
  find("audit-edit-link").hidden = false;
  performance.mark("student-audit-rendered");
})();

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
