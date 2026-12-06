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
