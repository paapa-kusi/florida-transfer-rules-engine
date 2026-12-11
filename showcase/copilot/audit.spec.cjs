const { test, expect } = require("../../.github/ci/browser/node_modules/@playwright/test");
const { pathToFileURL } = require("node:url");
const path = require("node:path");
const axe = require.resolve("../../.github/ci/browser/node_modules/axe-core/axe.min.js");
const url = pathToFileURL(process.env.AUDIT_PAGE || path.join(__dirname, "index.html")).href;
const browser = process.env.CHROME_PATH ? { launchOptions: { executablePath: process.env.CHROME_PATH } }
  : { channel: process.env.CHROME_CHANNEL || "chrome" };
test.use(browser);

for (const [width, height] of [[1440, 900], [390, 844]]) {
  test.describe(`${width}px student audit`, () => {
    test.use({ viewport: { width, height }, offline: true, reducedMotion: "reduce" });

    test("opens offline on a cited accounting match in the initial viewport", async ({ page }) => {
      const network = [];
      const errors = [];
      page.on("request", request => { if (/^https?:/.test(request.url())) network.push(request.url()); });
      page.on("pageerror", error => errors.push(error.message));
      page.on("console", message => { if (message.type() === "error") errors.push(message.text()); });
      await page.goto(url);
      const match = page.locator(".audit-result-row").filter({ hasText: "Published match" });
      await expect(match).toContainText("ACG 2021");
      await expect(match.getByRole("link", { name: "UF Warrington mapping table" }).first())
        .toHaveAttribute("href", /^https:\/\/warrington\.ufl\.edu\//);
      const title = await match.getByRole("heading").boundingBox();
      expect(title.y + title.height).toBeLessThan(height);
      await expect(page.locator("#audit-results")).toContainText("Effective term unstated");
      await expect(page.locator("#audit-results")).toContainText(/3 (catalog )?credits[^.]*4 (catalog )?credits/);
      await expect(page.locator("#audit-results")).toContainText("ECO 2013");
      await expect(page.locator(".audit-requirement-list")).toContainText("Matched coursework");
      expect(network).toEqual([]);
      expect(errors).toEqual([]);
      const elapsed = await page.evaluate(() => performance.getEntriesByName("student-audit-rendered")[0].startTime);
      expect(elapsed).toBeGreaterThan(0);
      await page.evaluate(require("node:fs").readFileSync(axe, "utf8"));
      const accessibility = await page.evaluate(async () => (await axe.run()).violations.filter(
        rule => ["serious", "critical"].includes(rule.impact)).map(rule => rule.id));
      expect(accessibility).toEqual([]);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    });

    test("paints the same verifiable example with scripting disabled", async ({ browser, page }) => {
      const context = await browser.newContext({ viewport: { width, height }, offline: true, javaScriptEnabled: false });
      try {
        const initial = await context.newPage();
        await initial.goto(url);
        await page.goto(url);
        const before = initial.locator(".audit-result-row").first();
        const after = page.locator(".audit-result-row").first();
        await expect(before.getByRole("heading", { name: "ACG 2021 → UF ACG 2021" })).toBeVisible();
        expect(await before.getByRole("heading").innerText()).toBe(await after.getByRole("heading").innerText());
        await expect(before.locator(".audit-hours p")).toHaveText(await after.locator(".audit-hours p").innerText());
        const evidence = card => card.locator(".audit-citations a, .audit-citations time").evaluateAll(
          nodes => nodes.map(node => node.getAttribute("href") ?? node.dateTime),
        );
        expect(await evidence(before)).toEqual(await evidence(after));
        await expect(initial.getByRole("link", { name: "Edit courses" })).toBeHidden();
      } finally {
        await context.close();
      }
    });

    test("shows Broward's second course and retains in-progress status until completion", async ({ page }) => {
      await page.goto(url);
      await page.getByRole("button", { name: "Broward two-course example" }).click();
      const results = page.locator("#audit-results");
      await expect(results).toContainText("Partial bundle");
      await expect(results).toContainText("Add ACG 2011");
      await page.getByLabel("Course code").fill("ACG 2011");
      await page.getByLabel("New course status").selectOption("in_progress");
      await page.getByRole("button", { name: "Add course" }).click();
      await expect(results).toContainText("ACG 2011 is in progress");
      await page.getByLabel("Status for ACG 2011").selectOption("completed");
      await expect(results).toContainText("Published match");
      await expect(results).not.toContainText("Partial bundle");
    });

    test("offers advising when the student's listed calculus alternative has no mapping", async ({ page }) => {
      await page.goto(url);
      await page.getByRole("button", { name: "Broward two-course example" }).click();
      await page.getByLabel("Course code").fill("MAC 2311");
      await page.getByRole("button", { name: "Add course" }).click();
      await expect(page.getByRole("listitem").filter({ hasText: "MAC 2233 or MAC 2311" }))
        .toContainText("Check with advising");
      await expect(page.getByRole("heading", { name: "MAC 2311", exact: true })).toBeVisible();
    });

    test("distinguishes a published negative from an unknown course and an unsupported term", async ({ page }) => {
      await page.goto(url);
      await page.getByRole("button", { name: "Miami Dade to USF example" }).click();
      const results = page.locator("#audit-results");
      await expect(results).toContainText("Published no equivalent");
      await expect(results.getByRole("link", { name: "USF transfer equivalency lookup" })).toHaveAttribute("href", /^https:\/\//);
      await page.getByLabel("Course code").fill("ZZZ 9999");
      await page.getByRole("button", { name: "Add course" }).click();
      await expect(results).toContainText("No published evidence found");
      await page.getByRole("button", { name: "FSCJ accounting example" }).click();
      const term = page.getByRole("textbox", { name: "Term (optional)" });
      await term.fill("Spring 2027");
      await term.press("Enter");
      await expect(results).toContainText("The available sources don’t establish a match for Spring 2027");
      await expect(results).not.toContainText("Published match");
    });

    test("shows a statewide Santa Fe physics match with the separate CISE scope", async ({ page }) => {
      await page.goto(url);
      await page.getByRole("button", { name: "Santa Fe physics example" }).click();
      const results = page.locator("#audit-results");
      const match = results.locator(".audit-result-row");
      await expect(match.getByRole("heading")).toHaveText("PHY 2048 → UF PHY 2048");
      await expect(match).toContainText("Statewide course match");
      await expect(match.getByRole("link", { name: "UF Registrar statewide numbering rule" }))
        .toHaveAttribute("href", "https://registrar.ufl.edu/registration/transfer-credits");
      await expect(results).toContainText(/At application CISE requires .*Before enrollment it requires/);
      await expect(results.getByRole("link", { name: "UF CISE transfer requirements" }))
        .toHaveAttribute("href", /https:\/\/cise\.ufl\.edu\//);
    });

    test("navigates to the Physics check and evidence and then back to the audit", async ({ page }) => {
      await page.goto(url);
      await page.getByRole("link", { name: "UF Physics II check" }).click();
      await expect(page.getByRole("form", { name: "Check your Physics II prerequisite" })).toBeVisible();
      for (const id of ["origin", "destination", "major", "term", "course"]) {
        await page.locator("#" + id).selectOption({ index: 1 });
      }
      await page.locator("#application").check();
      await page.locator("#lecture").selectOption("COMPLETE");
      await page.locator("#lab").selectOption("MISSING");
      await page.getByRole("button", { name: "Check prerequisite" }).click();
      await expect(page.locator("#check-result")).toContainText("Requirement not met");
      await page.getByRole("link", { name: "View evidence", exact: true }).click();
      await expect(page.getByRole("heading", { name: "Evidence library" })).toBeVisible();
      await page.getByRole("link", { name: "Course audit", exact: true }).click();
      await expect(page.locator("#audit-results")).toBeVisible();
    });
  });
}
