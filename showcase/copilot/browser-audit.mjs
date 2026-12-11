import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { readFile, mkdir, writeFile } from "node:fs/promises";
import { join, resolve } from "node:path";

const [playwrightPath, axePath, chromePath, outputPath] = process.argv.slice(2);
assert.ok(outputPath, "Usage: node showcase/copilot/browser-audit.mjs PLAYWRIGHT_DIR AXE_DIR CHROME_PATH OUTPUT_DIR");
const require = createRequire(import.meta.url);
const { chromium } = require(resolve(playwrightPath));
assert.equal(require(join(resolve(playwrightPath), "package.json")).version, "1.58.2");
assert.equal(require(join(resolve(axePath), "package.json")).version, "4.11.1");
const browser = await chromium.launch({ executablePath: chromePath });
const audit = [];

async function inspect(page, label) {
  await page.evaluate(await readFile(join(resolve(axePath), "axe.min.js"), "utf8"));
  const { violations } = await page.evaluate(() => axe.run());
  const rules = violations.map(({ id, nodes }) => [id, nodes.map(({ target }) => target)]);
  assert.deepEqual(rules, [], label);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), label);
  await page.screenshot({ path: join(outputPath, `${label}.png`) });
  audit.push({ state: label, axeViolations: rules.length, horizontalOverflow: false });
}

async function chooseCoveredPlan(page) {
  for (const id of ["origin", "destination", "major", "term", "course"]) {
    await page.locator("#" + id).selectOption({index: 1});
  }
  await page.locator("#application").check();
}

async function verifyPrerequisite(page, width) {
  const form = page.getByRole("form", { name: "Check your Physics II prerequisite" });
  await form.waitFor({ timeout: 3000 });
  await chooseCoveredPlan(page);
  const result = page.locator("#check-result");
  const labels = { MET: "Requirement met", NOT_MET: "Requirement not met", UNKNOWN: "Completion not established" };
  const cases = [
    ["COMPLETE", "COMPLETE", "MET"], ["COMPLETE", "MISSING", "NOT_MET"], ["COMPLETE", "UNKNOWN", "UNKNOWN"],
    ["MISSING", "COMPLETE", "NOT_MET"], ["MISSING", "MISSING", "NOT_MET"], ["MISSING", "UNKNOWN", "NOT_MET"],
    ["UNKNOWN", "COMPLETE", "UNKNOWN"], ["UNKNOWN", "MISSING", "NOT_MET"], ["UNKNOWN", "UNKNOWN", "UNKNOWN"],
  ];
  for (const [lecture, lab, expected] of cases) {
    await form.getByLabel("Physics II lecture").selectOption(lecture);
    await form.getByLabel("Corresponding Physics II lab").selectOption(lab);
    assert.equal(await result.textContent(), "");
    await form.getByRole("button", { name: "Check prerequisite" }).click();
    assert.ok((await result.textContent()).includes(labels[expected]));
    const expectedIds = expected === "UNKNOWN" ? [] : [
      "UF-CLAS-CS-PREREQ-AND-LAB", "UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE",
    ];
    const links = result.getByRole("link");
    assert.deepEqual(await links.evaluateAll(items => items.map(item => item.dataset.clause).sort()), expectedIds.sort());
    if (expectedIds.length) {
      const urls = await links.evaluateAll(items => items.map(item => item.href));
      assert.deepEqual(urls, Array(2).fill("https://www.advising.ufl.edu/clas-transfer-center/prospective-students/"));
      assert.equal(await result.getByText(/observed Dec 6, 2026/).count(), 2);
      if (expected === "MET") await inspect(page, `${width}-met-prerequisite`);
    }
  }
  await inspect(page, `${width}-unknown-prerequisite`);
}

async function verifyCourseMappings(page, width) {
  await page.getByRole("button", { name: "Try ACG 2021" }).click();
  const mappings = page.getByRole("region", { name: "ACG 2021 course mappings" });
  await mappings.getByText("Effective term is unknown. Individual credit decisions require university review.").waitFor();
  await mappings.getByText(/UF ACG 2021 lists 4 credits/).waitFor();
  assert.equal(await mappings.getByText(/lists 3 credits/).count(), 2);
  const urls = [
    "https://warrington.ufl.edu/current-students/undergraduate/advising/course-equivalencies/",
    "https://catalog.ufl.edu/UGRD/courses/accounting/",
    "https://catalog.fscj.edu/courses/1000961",
    "https://cloud.usf.edu/academic-programs/details/prefix/ACG/code/2021",
  ];
  assert.deepEqual(await mappings.getByRole("link").evaluateAll((links) => links.map((link) => link.href).sort()), urls.sort());
  await mappings.scrollIntoViewIfNeeded();
  await inspect(page, `${width}-course`);
  await page.getByLabel("Search passages").fill("FSCJ ACG 2021");
  assert.equal(await mappings.getByRole("listitem").count(), 1);
  await mappings.getByRole("link", { name: /Florida State College at Jacksonville/ }).waitFor();
  await page.getByLabel("Institution").selectOption("USF");
  await mappings.waitFor({ state: "hidden" });
  await page.getByLabel("Search passages").fill("ACG2021");
  await mappings.getByRole("link", { name: /University of South Florida/ }).waitFor();
  assert.equal(await mappings.getByRole("listitem").count(), 1);
  await page.getByRole("button", { name: "Clear filters" }).click();
  await mappings.waitFor({ state: "hidden" });
}

async function verifyLayout(width, height) {
  const context = await browser.newContext({ viewport: { width, height }, offline: true });
  const page = await context.newPage();
  const network = [];
  const errors = [];
  page.on("request", (request) => {
    const url = request.url();
    if (url.startsWith("http")) network.push(url);
  });
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto(new URL("index.html#student-check", import.meta.url).href);
  await page.locator("#origin").waitFor();
  await page.getByRole("link", { name: "View evidence" }).click();
  const results = page.locator("#status");
  await results.getByText("Showing 12 of 68 passages").waitFor();
  const first = page.locator("details[open]").first();
  await first.getByText("Course transferability", { exact: true }).waitFor();
  assert.equal(await first.getByRole("link").getAttribute("href"), "https://admissions.ufl.edu/apply/transfer/transferfaq.html");
  await page.goto(new URL("index.html", import.meta.url).href);
  await page.keyboard.press("Tab");
  assert.equal(await page.locator(":focus").innerText(), "Skip to content");
  await page.keyboard.press("Enter");
  assert.equal(await page.locator(":focus").getAttribute("id"), "main");
  await page.evaluate(() => { document.activeElement.blur(); window.scrollTo(0, 0); });
  await inspect(page, `${width}-default`);
  await page.getByRole("link", { name: "View evidence" }).click();
  await page.getByRole("button", { name: "Show more passages" }).click();
  await results.getByText("Showing 24 of 68 passages").waitFor();
  await page.getByLabel("Institution").selectOption("USF");
  await page.getByLabel("Search passages").fill("spring 2028");
  await results.getByText("Showing 1 of 1 passage").waitFor();
  await page.getByText("Spring 2028", { exact: true }).waitFor();
  await inspect(page, `${width}-term`);
  await page.getByLabel("Search passages").fill("zzzzzzzz");
  await page.getByText("No matching passages.").waitFor();
  await inspect(page, `${width}-empty`);
  await page.getByRole("button", { name: "Clear filters" }).click();
  await results.getByText("Showing 12 of 68 passages").waitFor();
  await verifyCourseMappings(page, width);
  await page.getByRole("link", { name: "Student check" }).click();
  await verifyPrerequisite(page, width);
  assert.match(await page.locator("#legacy-scope-note").innerText(), /Spring 2027 applications/);
  await page.getByRole("link", { name: "UF transfer advising" }).waitFor();
  assert.deepEqual(await page.locator("#destination option").allTextContents(),
    ["Choose a destination", "University of Florida"]);
  await page.getByRole("link", {name: "Brand guide"}).click();
  await page.getByRole("heading", {level: 1}).waitFor();
  await inspect(page, `${width}-brand`);
  assert.deepEqual(errors, []);
  assert.deepEqual(network, []);
  await context.close();
}

async function verifyIncompleteEvidence() {
  const page = await browser.newPage({ offline: true });
  try {
    await page.addInitScript(() => {
      Object.defineProperty(globalThis, "transferPilot", {
        configurable: true,
        set(data) {
          data.physics_check[0].citations = [];
          data.passages[0].url = "http://example.invalid/catalog";
          Object.defineProperty(globalThis, "transferPilot", { value: data });
        },
      });
    });
    await page.goto(new URL("index.html#student-check", import.meta.url).href);
    const citation = page.locator("#passages .citation").first();
    await citation.waitFor({state: "attached"});
    assert.equal(await citation.getAttribute("href"), null);
    await chooseCoveredPlan(page);
    await page.getByLabel("Physics II lecture").selectOption("COMPLETE");
    await page.getByLabel("Corresponding Physics II lab").selectOption("COMPLETE");
    await page.getByRole("button", { name: "Check prerequisite" }).click();
    const result = page.locator("#check-result");
    await result.getByText("Check unavailable", { exact: true }).waitFor();
    assert.equal(await result.getByRole("link").count(), 0);
  } finally {
    await page.close();
  }
}

try {
  await mkdir(outputPath, { recursive: true });
  await verifyLayout(390, 844);
  await verifyLayout(768, 1024);
  await verifyLayout(1440, 900);
  await verifyIncompleteEvidence();
  await writeFile(join(outputPath, "audit.json"), JSON.stringify(audit, null, 2) + "\n");
} finally {
  await browser.close();
}
