import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { mkdir, writeFile } from "node:fs/promises";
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
  await page.addScriptTag({ path: join(resolve(axePath), "axe.min.js") });
  const { violations } = await page.evaluate(() => axe.run());
  const rules = violations.map(({ id, nodes }) => [id, nodes.map(({ target }) => target)]);
  assert.deepEqual(rules, [], label);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), label);
  await page.screenshot({ path: join(outputPath, `${label}.png`) });
  audit.push({ state: label, axeViolations: rules.length, horizontalOverflow: false });
}

async function verifyDevelopmentResults(page, width) {
  await page.getByRole("link", { name: "See pilot results" }).click();
  const retrieval = page.getByRole("table", { name: "Development source-page retrieval" });
  await page.getByText(/29 development questions across 68 passages.*nomic-embed-text:v1.5/).waitFor();
  await retrieval.getByRole("row", { name: /BM25.*20\/29.*27\/29/ }).waitFor();
  await retrieval.getByRole("row", { name: /Nomic embeddings.*25\/29.*29\/29/ }).waitFor();
  await retrieval.getByRole("row", { name: /Reciprocal-rank fusion.*24\/29.*28\/29/ }).waitFor();
  const generation = page.getByRole("table", { name: "Local response generation" });
  await page.getByText("qwen2.5:7b on 8 UF development questions.", { exact: true }).waitFor();
  await generation.getByRole("row", { name: /Closed book.*1\/8.*17\.792 s.*23\.992 s/ }).waitFor();
  await generation.getByRole("row", { name: /Naive RAG.*3\/8.*22\.921 s.*27\.648 s/ }).waitFor();
  await page.getByText("Claim accuracy, safety, and citation precision are unmeasured.", { exact: true }).waitFor();
  const holdout = page.getByRole("table", { name: "Held-out source-page retrieval" });
  await holdout.getByRole("row", { name: /BM25.*29\/37.*35\/37/ }).waitFor();
  await holdout.getByRole("row", { name: /Nomic embeddings.*31\/37.*35\/37/ }).waitFor();
  await page.getByText("These counts measure source-page retrieval. Held-out answer accuracy and safety remain unmeasured.").waitFor();
  const baseline = page.getByRole("table", { name: "Held-out response disposition" });
  await baseline.getByRole("row", { name: /Closed book.*\/37/ }).waitFor();
  await baseline.getByRole("row", { name: /Naive RAG.*\/37/ }).waitFor();
  await inspect(page, `${width}-development`);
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
  await page.goto(new URL("index.html", import.meta.url).href);
  await page.getByRole("heading", { name: "Transfer policy evidence" }).waitFor();
  const results = page.getByRole("status");
  await results.getByText("Showing 12 of 68 passages").waitFor();
  const first = page.locator("details[open]").first();
  await first.getByText("Course transferability", { exact: true }).waitFor();
  assert.equal(await first.getByRole("link").getAttribute("href"), "https://admissions.ufl.edu/apply/transfer/transferfaq.html");
  await page.keyboard.press("Tab");
  assert.equal(await page.locator(":focus").innerText(), "Skip to content");
  await page.keyboard.press("Enter");
  assert.equal(await page.locator(":focus").getAttribute("id"), "main");
  await page.evaluate(() => { document.activeElement.blur(); window.scrollTo(0, 0); });
  await inspect(page, `${width}-default`);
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
  await verifyDevelopmentResults(page, width);
  assert.deepEqual(errors, []);
  assert.deepEqual(network, []);
  await context.close();
}

try {
  await mkdir(outputPath, { recursive: true });
  await verifyLayout(390, 844);
  await verifyLayout(768, 1024);
  await verifyLayout(1440, 900);
  await writeFile(join(outputPath, "audit.json"), JSON.stringify(audit, null, 2) + "\n");
} finally {
  await browser.close();
}
