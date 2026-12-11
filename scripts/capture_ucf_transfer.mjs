// Capture the public Valencia equivalency table using a normal browser session.
import { createHash } from "node:crypto";
import { mkdir, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { join } from "node:path";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const captures = process.argv[2];
if (!captures) throw new Error("Provide an ignored local capture directory.");

const portal = "https://csprod-ss.net.ucf.edu/psc/CSPROD/EMPLOYEE/SA/c/FX_TRNSFR_EQUIV_MENU.FX_TRNSFR_EQUIV.GBL";
const robots = await fetch(new URL("/robots.txt", portal));
if (robots.status !== 404) {
  throw new Error(`UCF robots returned ${robots.status}; review the current rules before recapturing.`);
}
const browser = await chromium.launch({ channel: "chrome" });
try {
  const page = await browser.newPage();
  await page.goto(portal, { waitUntil: "networkidle", timeout: 30_000 });
  await page.getByRole("textbox", { name: "by State Code or Partial Name:" }).fill("Valencia");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await page.getByRole("link", { name: "Valencia College", exact: true }).click();
  await page.getByText("External Catalog", { exact: true }).waitFor({ timeout: 30_000 });

  const table = await page.evaluate(() => {
    const tables = [...document.querySelectorAll("table")];
    const match = tables.find((element) => [...element.rows].some((row) =>
      row.cells.length === 6 && row.cells[0].innerText.trim() === "External Subject"
    ));
    if (!match) throw new Error("UCF results table was missing.");
    const visibleText = match.innerText;
    const rows = [...match.rows]
      .filter((row) => row.cells.length === 6)
      .map((row) => [...row.cells].map((cell) => cell.innerText.trim()));
    return { visibleText, rows };
  });
  if (table.rows.length < 1501) throw new Error("UCF Valencia lookup returned an incomplete table.");

  await mkdir(captures, { recursive: true });
  const receipt = {
    url: portal,
    publisher_scope: "https://registrar.ucf.edu/transfer-student-resources/",
    query: { sending_institution: "Valencia College" },
    observed_utc: new Date().toISOString(),
    visible_table_sha256: createHash("sha256").update(table.visibleText).digest("hex"),
  };
  await writeFile(join(captures, "ucf-valencia.json"), JSON.stringify({ receipt, rows: table.rows }));
  console.log(`Captured ${table.rows.length - 1} Valencia rows.`);
} finally {
  await browser.close();
}
