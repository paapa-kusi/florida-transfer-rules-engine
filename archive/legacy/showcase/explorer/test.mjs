import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createContext, runInContext } from "node:vm";

class Node {
  constructor() { this.children = []; this.listeners = {}; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  addEventListener(name, callback) { this.listeners[name] = callback; }
  text() { return [this.textContent, ...this.children.map((child) => child.text())].filter(Boolean).join(" "); }
}
const html = readFileSync(new URL("./index.html", import.meta.url), "utf8");
const ids = new Map([...html.matchAll(/\sid="([^"]+)"/g)].map((match) => [match[1], new Node()]));
assert.equal(ids.size, [...html.matchAll(/\sid="/g)].length, "IDs must be unique");
const set = (name, value) => { ids.get(name).value = value; };
const get = (name) => ids.get(name).text();
set("mode", "audit");
set("audit-date", "2025-09-01");
set("college", "Letters-and-Science");
set("continuity", "unknown");
set("historical-case", "matching");
const context = createContext({
  URL,
  document: { createElement: () => new Node(), getElementById: (id) => ids.get(id) },
});
for (const name of ["../data.js", "../shared.js", "explorer.js"]) {
  runInContext(readFileSync(new URL(name, import.meta.url), "utf8"), context, {filename: name});
}
const update = ids.get("controls").listeners.change;
assert.match(get("verdict"), /Insufficient evidence.*continuity is unknown/);
assert.match(get("evidence"), /breadth-new/);
set("college", "Legacy-college");
update();
assert.match(get("verdict"), /^Satisfied/);
assert.match(get("evidence"), /breadth-legacy-college/);
assert.doesNotMatch(get("evidence"), /breadth-new/);
set("audit-date", "2025-08-31");
update();
assert.match(get("verdict"), /Insufficient evidence/);
assert.match(get("evidence"), /No applicable evidence/);
set("mode", "historical");
update();
assert.equal(ids.get("audit-controls").hidden, true);
assert.equal(ids.get("historical-controls").hidden, false);
assert.match(get("verdict"), /^Contributes/);
assert.match(get("evidence"), /Intersegmental.*10\.2/);
assert.match(ids.get("evidence").children[1].href, /^https:\/\/icas-ca\.org\//);
set("historical-case", "missing");
update();
assert.match(get("verdict"), /Insufficient evidence/);
set("historical-case", "mismatched");
update();
assert.match(get("verdict"), /^Does not establish area/);
assert.match(get("scores"), /Temporal graph 5 \/ 5/);
assert.match(get("scores"), /Keyword baseline 1 \/ 5/);
assert.equal(ids.get("questions").children.length, 5);
set("mode", "florida");
update();
assert.match(get("verdict"), /Statewide A.A. route Applies.*Selected check met.*Actual admission Not determined.*Santa Fe College/);
assert.match(get("evidence"), /Florida Senate.*UF CLAS/);
set("florida-case", "cps-lab-failed");
update();
assert.match(get("verdict"), /Statewide A.A. route Applies.*Selected check not met.*PHY 2048L/);
assert.match(get("evidence"), /UF CISE/);
assert.doesNotMatch(get("evidence"), /UF CLAS/);
set("florida-case", "other-date");
update();
assert.match(get("verdict"), /Outside verified snapshot/);
assert.match(get("uf-outcome-metrics"), /5,870.*2,633.*2,124/);
assert.match(get("uf-outcome-source"), /Not a Santa Fe cohort/);
assert.match(get("florida-scores"), /10 \/ 10.*4 \/ 10/);
console.log("UI state smoke passed: dates, colleges, evidence IDs, official source and retrieval comparison.");
set("mode", "versions");
update();
assert.match(get("verdict"), /Term and institution matched Transition review.*Latest-only comparator.*Selected check not met/);
assert.match(get("evidence"), /uf-clas-cs-transition.*13\/13/);
set("version-case", "clas-spring");
update();
assert.match(get("verdict"), /Term and institution matched Selected check not met/);
set("version-case", "irsc-rollout");
update();
assert.match(get("verdict"), /Unknown policy version.*Institution route documented/);
set("version-case", "irsc-current-as");
update();
assert.match(get("verdict"), /Credential outside documented route/);
set("mode", "retrieval");
update();
assert.match(get("verdict"), /6\/6 exact.*2\/6 exact/);
assert.match(get("evidence"), /Controlling scope.*ucf-guarantee.*Context only.*irsc-current/);
set("retrieval-case", "rollout-unknown");
update();
assert.match(get("verdict"), /No applicable rule/);
assert.match(get("evidence"), /explicit boundary None.*Context only.*ucf-board-2025/);
set("mode", "pair");
update();
assert.equal(ids.get("pair-controls").hidden, false);
assert.equal(ids.get("version-controls").hidden, true);
assert.match(get("verdict"), /Fall 2026.*Transition review.*Equivalence unknown.*Eligibility unknown.*Not determined.*Spring 2027.*Selected check not met.*Equivalence unknown/);
assert.match(get("verdict"), /Physics II \+ lab missing.*Other prerequisites complete/);
assert.match(get("evidence"), /uf-clas-cs-required · observed 2026-12-03.*Limit:.*uf-clas-cs-transition · observed 2026-12-03.*Limit:/);
assert.match(get("evidence"), /Limits.*Not a guarantee.*Synthetic policy-stage fixtures.*Proposal only.*Approved · opening not established.*Operative on supplied opening date.*Post-cutoff evidence · not verified/);
assert.match(get("verdict"), /Before results.*College of Liberal Arts and Sciences.*Computer Science.*Fall 2026 incoming-class transition.*Spring 2027 application term.*Credit.*Pathway.*Admission.*Publication date: unknown.*ask a UF CLAS advisor.*Fall 2026.*Transition review/);
assert.ok(get("verdict").indexOf("ask a UF CLAS advisor") < get("verdict").indexOf("Selected major prerequisite"));
assert.match(get("verdict"), /Retrospective observation · 2026-12-06.*p01.*Transition review.*p02.*Selected check not met/);
assert.match(get("evidence"), /Retrospective observation.*3d1325e2de84.*8a8c1abeebcb.*florida-reconciliation-2026-12-06\.json#p01/);
assert.doesNotMatch(get("verdict") + get("evidence"), /\/tmp\//);
assert.doesNotMatch(get("verdict") + get("evidence"), /uf-cise-cps|Engineering Computer Science|CISE/);
