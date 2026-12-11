const { test, expect } = require("../../.github/ci/browser/node_modules/@playwright/test");
const path = require("node:path");
const fs = require("node:fs");
const { pathToFileURL } = require("node:url");
const { execFileSync } = require("node:child_process");
const root = path.resolve(__dirname, "../..");
const baseline = path.join(root, "build/product/iteration-2/pre-round-one");
const roundOne = path.join(root, "build/product/iteration-2/round-one-tests");
const axe = require.resolve("../../.github/ci/browser/node_modules/axe-core/axe.min.js");
const url = dir => pathToFileURL(path.join(dir, "index.html")).href;

test.beforeAll(() => {
  for (const [dir, revision] of [[baseline, "1f95f7ba"], [roundOne, "d0ac0b74c7717d9b3b01886577a0137cf74f0867"]]) {
    fs.mkdirSync(dir, {recursive: true});
    for (const name of ["index.html", "app.js", "data.js", "styles.css"]) {
      fs.writeFileSync(path.join(dir, name), execFileSync("git", ["show", revision + ":showcase/copilot/" + name], {cwd: root}));
    }
  }
});

async function plan(page) {
  for (const id of ["origin", "destination", "major", "term", "course"]) await page.locator("#" + id).selectOption({index:1});
}

async function inspect(page) {
  await page.addScriptTag({ path: axe });
  const violations = await page.evaluate(async () => (await axe.run()).violations.filter(
    rule => ["serious", "critical"].includes(rule.impact)).map(rule => rule.id));
  expect(violations).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
}

for (const [stage, dir] of [["before", baseline], ["after", roundOne], ["iteration-2", __dirname]]) {
  test(stage + " student journey", async ({ page }) => {
    await page.goto(url(dir));
    if (stage === "iteration-2" && page.viewportSize().width === 390) {
      const action = await page.locator("#student-check button").boundingBox();
      expect(action.y + action.height).toBeLessThanOrEqual(844);
      for (const field of await page.locator(".check-fields select:visible").all()) {
        expect((await field.boundingBox()).height).toBeGreaterThanOrEqual(44);
      }
    }
    await expect(page).toHaveScreenshot(stage + "-default.png");
    if (stage === "before") await page.locator('a[href="#student-check"]').click();
    else {
      await expect(page.getByLabel("Transferring from")).toBeVisible();
      await plan(page);
      await page.locator("#application").check();
    }
    for (const lab of ["COMPLETE", "MISSING"]) {
      await page.locator("#lecture").selectOption("COMPLETE");
      await page.locator("#lab").selectOption(lab);
      await page.locator("#student-check button").click();
      const result = page.locator("#check-result");
      await expect(result).toContainText(lab === "COMPLETE" ? "Requirement met" : "Requirement not met");
      if (stage === "iteration-2") {
        await expect(result).toContainText("UF requirement: Physics II (PHY 2054)");
        await expect(result).toContainText("Sending-school planning context: Santa Fe College");
      }
      if (stage !== "before") {
        await expect(result).toBeFocused();
        await expect(result).toContainText("This check can’t determine whether UF will award transfer credit");
        await expect(result.getByRole("listitem").first()).toContainText("Starting with Spring 2027 applications");
        if (page.viewportSize().width === 390) {
          for (const link of await result.locator("a").all()) expect((await link.boundingBox()).height).toBeGreaterThanOrEqual(44);
        }
        const motion = await page.evaluate(() => ({
          reduced: matchMedia("(prefers-reduced-motion: reduce)").matches,
          animations: document.getAnimations().length,
          scroll: getComputedStyle(document.documentElement).scrollBehavior,
        }));
        expect(motion).toEqual({reduced: true, animations: 0, scroll: "auto"});
      }
      await result.scrollIntoViewIfNeeded();
      await inspect(page);
      await expect(page).toHaveScreenshot(stage + "-" + lab.toLowerCase() + ".png");
    }
  });
}

test("keyboard path and unsupported destination", async ({page}) => {
  await page.goto(url(__dirname));
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  for (const id of ["origin", "destination", "major", "term", "course", "application", "lecture", "lab"]) {
    await page.keyboard.press("Tab");
    const field = page.locator("#" + id);
    await expect(field).toBeFocused();
    expect(await field.evaluate(el => getComputedStyle(el).outlineStyle)).toBe("solid");
    const choice = {origin: "s", destination: "u", major: "r", term: "s", course: "p"}[id];
    if (choice) await page.keyboard.press(choice);
    if (id === "application") await page.keyboard.press("Space");
    if (["lecture","lab"].includes(id)) await page.keyboard.press("c");
  }
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await expect(page.locator("#check-result")).toContainText("Requirement met");
  await page.locator("#destination").selectOption({index:2});
  await page.locator("#student-check button").click();
  await expect(page.locator("#check-result")).toContainText("Not covered yet");
  await expect(page.locator("#check-result")).toContainText("On your destination’s official admissions site, look for Transfer Admissions or search for “transfer advising”. Bring your course code, planned major, and entry term.");
  await inspect(page);
});

test("application scope and incomplete information", async ({page}) => {
  await page.goto(url(__dirname));
  const submit = page.locator("#student-check button");
  await submit.click();
  await expect(page.locator("#origin")).toBeFocused();
  await plan(page);
  await submit.click();
  await expect(page.locator("#check-result")).toContainText(/confirm/i);
  await page.locator("#application").check();
  await submit.click();
  await expect(page.locator("#check-result")).toContainText("Completion not established");
  await inspect(page);
});

test("unavailable bundle offers recovery", async ({page}) => {
  await page.route("**/data.js", route => route.abort());
  await page.goto(url(__dirname));
  await expect(page.locator("#check-unavailable")).toBeVisible();
  await expect(page.locator("#student-check button")).toBeHidden();
  await inspect(page);
});

test("loading and recovery while bundled evidence is delayed", async ({page}) => {
  let resume;
  const gate = new Promise(resolve => { resume = resolve; });
  await page.route("**/data.js", async route => { await gate; await route.continue(); });
  await page.goto(url(__dirname), {waitUntil: "commit"});
  try {
    await expect(page.locator("#check-unavailable")).toContainText("Loading");
    await expect(page.getByRole("link", { name: "UF transfer advising" })).toBeVisible();
  } finally {
    resume();
  }
  await expect(page.locator("#origin")).toBeVisible();
});

test("course and origin changes clear stale evidence", async ({page}) => {
  await page.goto(url(__dirname) + "#student-check");
  await plan(page);
  await page.locator("#application").check();
  await page.locator("#lecture").selectOption("COMPLETE");
  await page.locator("#lab").selectOption("MISSING");
  await page.locator("#student-check button").click();
  await expect(page.locator("#check-result")).toContainText("Requirement not met");
  await page.locator("#origin").selectOption("fscj");
  await expect(page.locator("#check-result")).toBeEmpty();
  await page.locator("#course").selectOption("2049");
  await page.locator("#application").check();
  await expect(page.locator("#lecture")).toHaveValue("UNKNOWN");
  await expect(page.locator("#lab")).toHaveValue("UNKNOWN");
  await page.locator("#lab").selectOption("MISSING");
  await page.locator("#student-check button").click();
  await expect(page.locator("#check-result")).toContainText("Requirement not met");
  await expect(page.locator("#check-result")).toContainText("confirm with your current school whether you will finish the lecture");
});

for (const corruption of ["duplicate", "invalid citation"]) {
  test("simulated failure with " + corruption, async ({page}) => {
    await page.addInitScript(kind => {
      Object.defineProperty(window, "transferPilot", {configurable: true, set(data) {
        const rows = data.physics_check;
        if (kind === "duplicate") rows[1] = rows[0];
        else rows[0].citations[0].source_sha256 = "";
        Object.defineProperty(window, "transferPilot", {value: data});
      }});
    }, corruption);
    await page.goto(url(__dirname));
    await plan(page);
    await page.locator("#application").check();
    await page.locator("#lecture").selectOption("COMPLETE");
    await page.locator("#lab").selectOption("COMPLETE");
    await page.locator("#student-check button").click();
    await expect(page.locator("#check-result")).toContainText("Check unavailable");
    await expect(page.locator("#check-result a")).toHaveCount(0);
    await inspect(page);
  });
}

test("Physics II search includes the current rule and the earlier transition", async ({page}) => {
  await page.goto(url(__dirname) + "#proof");
  const search = page.getByLabel("Search passages");
  await search.fill("physics ii");
  const cards = page.locator("#passages details");
  await expect(cards.filter({hasText: "Computer Science Spring 2027 paragraph"})).toHaveCount(1);
  await expect(cards.filter({hasText: "Computer Science transition paragraph"})).toHaveCount(1);
  if (page.viewportSize().width === 390) {
    expect((await page.getByRole("link", {name: "Case explorer"}).boundingBox()).height).toBeGreaterThanOrEqual(44);
  }
});

test("student brand guide opens offline", async ({page}) => {
  await page.goto(url(__dirname));
  const errors = [];
  page.on("console", message => { if (message.type() === "error") errors.push(message.text()); });
  await page.getByRole("link", {name:"Brand guide"}).click();
  await expect(page).toHaveURL(/brand\/index\.html$/);
  await expect(page.getByText("Prerequisite met", {exact: true})).toHaveCount(1);
  const loaded = await page.evaluate(async () => {
    await document.fonts.ready;
    return [...document.fonts].some(face => face.family === "Figtree" && face.status === "loaded");
  });
  expect(loaded).toBe(true);
  expect(errors).toEqual([]);
  await inspect(page);
  await expect(page).toHaveScreenshot("iteration-2-brand.png");
});
