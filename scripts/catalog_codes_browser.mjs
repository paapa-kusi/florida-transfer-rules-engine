// Headless-Chrome helper for scripts/ingest_catalog_codes.py.
// Usage: node scripts/catalog_codes_browser.mjs <santa-fe|fscj>
// Prints one JSON object on stdout: {source_url, raw_codes, pages, expected_total, errors}.
// Loads only public catalog pages in a fresh browser profile (no cookies, no login),
// waits >= 1.5 s between requests to one host, and never retries past a 403/challenge.
import { createRequire } from 'module';
import path from 'path';
import { fileURLToPath } from 'url';

const here = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(path.join(here, '..', '.github', 'ci', 'browser', 'node_modules') + '/');
const { chromium } = require('playwright');
const CHROME = process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const PAUSE_MS = 1500;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function santaFe(page) {
  const base = 'https://catalog.sfcollege.edu/content.php?catoid=28&navoid=857'
    + '&filter%5Bitem_type%5D=3&filter%5Bonly_active%5D=1&filter%5B3%5D=1&filter%5Bcpage%5D=';
  const out = { source_url: 'https://catalog.sfcollege.edu/content.php?catoid=28&navoid=857', raw_codes: [], pages: 0, expected_total: null, errors: [] };
  const seen = new Set();
  for (let n = 1; n <= 60; n++) {
    const resp = await page.goto(base + n, { waitUntil: 'load', timeout: 60000 });
    await page.waitForTimeout(PAUSE_MS);
    // The site's own script may reload the page once after load; wait for the list itself.
    await page.waitForSelector('a[href*="preview_course_nopop.php"]', { timeout: 20000 }).catch(() => {});
    const title = await page.title();
    if (!resp || ![200, 202].includes(resp.status()) || !/Course Descriptions/.test(title)) {
      out.errors.push(`page ${n}: HTTP ${resp && resp.status()} title=${JSON.stringify(title)}`);
      break;
    }
    const catalogName = await page.evaluate(() => (document.querySelector('select[name="catalog"] option[selected]') || {}).textContent || '');
    if (n === 1) out.catalog = catalogName.trim();
    const codes = await page.$$eval('a[href*="preview_course_nopop.php"]', (as) => as.map((a) => a.textContent.replace(/ /g, ' ').split(' - ')[0].trim()).filter(Boolean));
    const fresh = codes.filter((c) => !seen.has(c));
    out.pages = n;
    if (fresh.length === 0) break; // past the last page Acalog repeats or empties the list
    fresh.forEach((c) => { seen.add(c); out.raw_codes.push(c); });
  }
  return out;
}

async function fscj(page) {
  const out = { source_url: 'https://catalog.fscj.edu/courses', raw_codes: [], pages: 0, expected_total: null, errors: [] };
  // Capture the catalog app's own search request, then page through it from inside the page.
  let searchUrl = null; let searchBody = null;
  page.on('request', (r) => {
    if (!searchUrl && r.url().includes('/courses/search/')) { searchUrl = r.url(); searchBody = r.postData(); }
  });
  const resp = await page.goto(out.source_url, { waitUntil: 'load', timeout: 60000 });
  for (let i = 0; i < 30 && !searchUrl; i++) await page.waitForTimeout(500);
  if (!resp || resp.status() !== 200 || !searchUrl) {
    out.errors.push(`landing: HTTP ${resp && resp.status()} searchUrl=${Boolean(searchUrl)}`);
    return out;
  }
  out.search_endpoint = searchUrl.split('?')[0];
  const limit = 100;
  for (let skip = 0; skip < 5000; skip += limit) {
    await page.waitForTimeout(PAUSE_MS);
    const u = new URL(searchUrl);
    u.searchParams.set('skip', String(skip));
    u.searchParams.set('limit', String(limit));
    u.searchParams.set('columns', 'code,career,status');
    const res = await page.evaluate(async ({ url, body }) => {
      const r = await fetch(url, { method: 'POST', body, headers: { 'content-type': 'application/json', accept: 'application/json', 'x-requested-with': 'catalog' } });
      return { status: r.status, json: r.ok ? await r.json() : null };
    }, { url: u.toString(), body: searchBody });
    out.pages += 1;
    if (res.status !== 200 || !res.json) { out.errors.push(`skip ${skip}: HTTP ${res.status}`); break; }
    out.expected_total = res.json.listLength;
    for (const c of res.json.data) out.raw_codes.push(c.code);
    if (res.json.data.length < limit || skip + limit >= res.json.listLength) break;
  }
  return out;
}

const which = process.argv[2];
const runners = { 'santa-fe': santaFe, fscj };
if (!runners[which]) { console.error('usage: catalog_codes_browser.mjs <santa-fe|fscj>'); process.exit(2); }
const browser = await chromium.launch({ executablePath: CHROME, headless: true });
try {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const result = await runners[which](page);
  process.stdout.write(JSON.stringify(result));
} finally {
  await browser.close();
}
