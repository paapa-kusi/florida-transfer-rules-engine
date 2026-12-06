import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { cp, mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const require = createRequire(import.meta.url);
const [playwrightPath, axePath, chrome, outputPath] = process.argv.slice(2);
if (!outputPath) throw new Error("Usage: node showcase/explorer/browser-audit.mjs PLAYWRIGHT_DIR AXE_DIR CHROME_PATH OUTPUT_DIR");
const { chromium } = require(resolve(playwrightPath));
const playwrightVersion = require(join(resolve(playwrightPath), "package.json")).version;
const axeVersion = require(join(resolve(axePath), "package.json")).version;
assert.equal(playwrightVersion, "1.58.2");
assert.equal(axeVersion, "4.11.1");

const output = resolve(outputPath);
const site = fileURLToPath(new URL(".", import.meta.url));
const index = pathToFileURL(join(site, "index.html")).href;
const viewports = [[390, 844], [768, 1024], [1440, 900]];
const cases = [
  ["florida", /Selected check met/],
  ["pair", /Fall 2026.*Transition review.*Spring 2027.*Selected check not met/s],
  ["versions", /Term and institution matched.*Transition review/s],
  ["retrieval", /Matched scope.*limited-access program/s],
  ["audit", /Insufficient evidence.*continuity is unknown/s],
  ["historical", /Contributes/],
];
const fixture = await mkdtemp(join(tmpdir(), "transfer-ui-fixtures-"));
let browser;
try {
  await mkdir(output, { recursive: true });
  for (const state of ["loading", "error"]) {
    const dest = join(fixture, state);
    await mkdir(dest);
    for (const asset of ["index.html", "styles.css"]) await cp(join(site, asset), join(dest, asset));
    // Keep the HTML placeholder for loading and run the actual error branch without data.js.
    if (state === "error") await cp(join(site, "explorer.js"), join(dest, "explorer.js"));
  }
  browser = await chromium.launch({ executablePath: chrome, headless: true });
  const report = { chromium: browser.version(), transport: "pipe", playwrightVersion, axeVersion, cases: [], keyboard: [] };
  const coverage = [];
  for (const [width, height] of viewports) {
    for (const colorScheme of ["light", "dark"]) {
      const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 2, colorScheme });
      await context.route(/^https?:/, (route) => route.abort());
      const page = await context.newPage();
      const errors = [];
      page.on("pageerror", (error) => errors.push(error.message));
      const instrument = width === 390 && colorScheme === "light";
      if (instrument) await page.coverage.startJSCoverage({resetOnNavigation: false});

      const check = async (state, verdict, { capture = true } = {}) => {
        const id = width + "-" + state + (colorScheme === "dark" ? "-dark" : "");
        assert.match(await page.locator("#verdict").innerText(), verdict, id);
        await page.addScriptTag({ path: join(resolve(axePath), "axe.min.js") });
        const metrics = await page.evaluate(async () => {
          const result = await axe.run();
          const targets = [...document.querySelectorAll("select, summary, a")]
            .map((node) => node.getBoundingClientRect()).filter((rect) => rect.height > 0);
          const panel = document.querySelector("#verdict-heading");
          return {
            overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            minimumTargetHeight: Math.min(...targets.map(({height}) => height)),
            minimumTargetWidth: Math.round(Math.min(...targets.map(({width}) => width)) * 100) / 100,
            decisionHeadingTop: Math.round(panel.getBoundingClientRect().top + scrollY),
            violations: result.violations.map(({id, impact, nodes}) => ({id, impact, nodes: nodes.length})),
            contrastManualChecks: result.incomplete.filter(({id}) => id === "color-contrast").length,
          };
        });
        report.cases.push({ id, width, height, colorScheme, ...metrics });
        assert.equal(metrics.overflow, 0, id);
        assert.equal(metrics.violations.length, 0, JSON.stringify({id, ...metrics}));
        assert.equal(metrics.contrastManualChecks, 0, id);
        assert.ok(metrics.minimumTargetHeight >= 44 && metrics.minimumTargetWidth >= 44, JSON.stringify({id, ...metrics}));
        if (capture) await page.screenshot({ path: join(output, id + ".png"), fullPage: true });
      };

      await page.goto(index);
      if (colorScheme === "light") {
        await page.keyboard.press("Tab");
        assert.equal(await page.locator(":focus-visible").innerText(), "Skip to demo");
        await page.keyboard.press("Enter");
        assert.equal(await page.locator(":focus").getAttribute("id"), "main");
        await page.keyboard.press("Tab");
        assert.equal(await page.locator(":focus-visible").getAttribute("id"), "mode");
        const outline = await page.locator("#mode").evaluate((node) => getComputedStyle(node).outlineWidth);
        assert.equal(outline, "3px");
        await page.keyboard.press("Tab");
        assert.equal(await page.locator(":focus-visible").getAttribute("id"), "florida-case");
        const disclosure = page.locator("#evidence summary");
        // Continue in document order to the first disclosure, then open it via the keyboard.
        for (let step = 0; step <= await page.locator("#evidence a").count(); step++) await page.keyboard.press("Tab");
        assert.ok(await disclosure.evaluate((node) => node.matches(":focus-visible")));
        await page.keyboard.press("Enter");
        assert.ok(await disclosure.evaluate((node) => node.parentElement.open));
        await page.reload();
        report.keyboard.push({width, skipDestination: "main", focus: "mode", outline, openedFixture: true});
      }
      assert.equal(await page.locator("#mode").inputValue(), "florida");
      for (const [mode, verdict] of cases) {
        await page.locator("#mode").selectOption(mode);
        assert.ok(await page.locator("#timeline li").count());
        await check(mode, verdict, {capture: colorScheme === "light" || mode === "florida"});
      }
      await page.locator("#historical-case").selectOption("missing");
      assert.match(await page.locator("#announcement").textContent(), /Insufficient evidence/);
      await page.locator("#mode").selectOption("versions");
      await page.locator("#version-case").selectOption("irsc-rollout");
      assert.match(await page.locator("#verdict").innerText(), /Unknown policy version/);
      await page.locator("#mode").selectOption("audit");
      await page.locator("#college").selectOption("Other-college");
      assert.match(await page.locator("#announcement").textContent(), /Receiving breadth policy is missing/);
      await check("abstain", /Insufficient evidence.*Receiving breadth policy is missing/s, {capture: colorScheme === "light"});
      // Clear a native select to reproduce a missing case key with the original exported data.
      await page.locator("#college").evaluate((node) => {
        node.selectedIndex = -1;
        node.dispatchEvent(new Event("change", { bubbles: true }));
      });
      await check("empty", /No result is available/, {capture: colorScheme === "light"});
      await page.locator("#mode").selectOption("retrieval");
      const source = page.locator("#evidence a").first();
      assert.equal(new URL(await source.getAttribute("href")).protocol, "https:");
      await check("long", /limited-access program/, {capture: colorScheme === "light"});
      await source.evaluate((node) => node.append(" " + "LongCitationToken".repeat(25)));
      await check("long-stress", /limited-access program/, {capture: false});

      await page.goto(index);
      await page.locator("#florida-case").selectOption("cps-lab-unknown");
      assert.match(await page.locator("#announcement").textContent(), /Applies.*Insufficient evidence.*PHY 2048L.*unknown/s);
      assert.match(await page.locator("#evidence").innerText(), /uf-cise-cps/);
      if (width === 1440 && colorScheme === "light") {
        await page.screenshot({path: join(output, "hero.png"), scale: "css"});
      }
      await page.locator("#florida-case").selectOption("other-date");
      assert.match(await page.locator("#verdict").innerText(), /Outside verified snapshot/);
      assert.match(await page.locator("#evidence").innerText(), /uf-clas-economics/);
      for (const state of ["loading", "error"]) {
        await page.goto(pathToFileURL(join(fixture, state, "index.html")).href);
        assert.equal(await page.locator("#controls").isVisible(), false);
        await check("forced-" + state, state === "loading" ? /Loading local fixture/ : /Local data could not load/,
          {capture: colorScheme === "light"});
      }
      if (instrument) {
        const entries = await page.coverage.stopJSCoverage();
        coverage.push(...entries.filter(({url}) => url === new URL("explorer.js", index).href)
          .map(({functions}) => ({sourcePath: "showcase/explorer/explorer.js", functions})));
      }
      assert.deepEqual(errors, []);
      await context.close();
    }
  }

  // Exercise the same relative assets under a project subpath without a listener or external requests.
  const pages = await browser.newPage();
  const base = "https://showcase.invalid/transfer-pathway/showcase/explorer/";
  const dataUrl = new URL("../data.js", base).href;
  const contentTypes = { "index.html": "text/html", "explorer.js": "text/javascript", "styles.css": "text/css" };
  await pages.route(/^https?:/, async (route) => {
    const url = route.request().url();
    if (url === dataUrl) return route.fulfill({
      contentType: "text/javascript", body: await readFile(join(site, "..", "data.js")),
    });
    const name = url.slice(base.length);
    if (!url.startsWith(base) || !Object.hasOwn(contentTypes, name)) return route.abort();
    await route.fulfill({ contentType: contentTypes[name], body: await readFile(join(site, name)) });
  });
  await pages.goto(base + "index.html");
  assert.match(await pages.locator("#verdict").innerText(), /Selected check met/);
  assert.equal(await pages.locator(".result-grid").evaluate((node) => getComputedStyle(node).display), "grid");
  report.projectSubpath = "Intercepted HTTPS subpath passed with local files";
  await writeFile(join(output, "findings.json"), JSON.stringify(report, null, 2) + "\n");
  await writeFile(join(output, "explorer-v8-coverage.json"), JSON.stringify(coverage, null, 2) + "\n");
  console.log(`Passed ${report.cases.length} Playwright / axe checks in Chrome ${report.chromium}.`);
} finally {
  await browser?.close();
  await rm(fixture, { recursive: true, force: true });
}
