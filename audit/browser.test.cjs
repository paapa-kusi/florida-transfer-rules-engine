'use strict';
// Real-browser checks of the shipped page (file://, no server): zero-click audit, presets, autocomplete,
// every supported route/program renders, phone width, axe. usage: node audit/browser.test.cjs
const assert = require('node:assert');
const path = require('node:path');
const fs = require('node:fs');
const deps = path.join(__dirname, '..', '.github', 'ci', 'browser', 'node_modules');
const { chromium } = require(path.join(deps, 'playwright'));
const axeSource = fs.readFileSync(path.join(deps, 'axe-core', 'axe.min.js'), 'utf8');
const url = 'file://' + path.join(__dirname, 'index.html');
const chrome = process.env.CHROME_PATH || (fs.existsSync('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome') ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' : undefined);

(async () => {
  const browser = await chromium.launch(chrome ? { executablePath: chrome } : {});
  const errors = [];
  let axing = false; // axe's own stylesheet fetches log CORS noise under file://
  const open = async (width = 1280) => {
    const context = await browser.newContext({ viewport: { width, height: 900 }, bypassCSP: true }); // bypass only so axe can be injected
    const page = await context.newPage();
    page.on('pageerror', (e) => errors.push(String(e)));
    page.on('console', (m) => m.type() === 'error' && !axing && errors.push(m.text()));
    await page.goto(url);
    await page.waitForSelector('#results .req', { timeout: 5000 });
    return page;
  };

  // 1. zero clicks: FSCJ -> UF business, ACG 2021 met with the credit-hour difference, a named next step
  let page = await open();
  const first = await page.innerText('#results');
  assert.match(first, /Met\s*ACG 2021/);
  assert.match(first, /Credit-hour difference: your course carries 3 credit hours; the University of Florida requirement is 4/);
  assert.match(first, /Next: /);
  assert.equal(await page.inputValue('#origin'), 'fscj');
  // the ACG 2021 credit gap is visible on the first screen, without scrolling
  const gap = await page.locator('#results .req').first();
  assert.match(await gap.innerText(), /ACG 2021[\s\S]*Credit-hour difference/);
  assert.ok((await gap.locator('.credit.gap').boundingBox()).y < 900, 'credit gap above the fold');

  // 2. Broward bundle preset
  await page.click('button.preset >> text=Broward');
  await page.waitForTimeout(300);
  assert.match(await page.innerText('#results'), /1 of 2 complete\. Still need ACG 2011/);

  // 3. autocomplete + chip + in-progress toggle
  await page.fill('#course-input', 'acg 20');
  assert.ok((await page.locator('#suggest li').count()) > 0, 'suggestions');
  await page.fill('#course-input', 'ACG 2011');
  await page.click('#add-btn');
  await page.waitForTimeout(300);
  assert.match(await page.innerText('#results'), /Met\s*ACG 2021/);
  await page.locator('.chip-status').first().click();
  assert.match(await page.innerText('#results'), /In progress/);

  // 4. the question box: in-contract questions are answered with a source and date; everything else is declined and changes nothing
  await page.close();
  page = await open();
  const askAndRead = async (q) => {
    await page.fill('#ask-input', q);
    await page.click('#ask-btn');
    await page.waitForTimeout(600);
    return { line: await page.innerText('#ask-answer'), audit: await page.innerText('#results') };
  };
  let seen = await askAndRead('Does Valencia MAC 2311 count for USF computer science?');
  assert.match(seen.line, /direct equivalent/);
  assert.match(seen.line, /Source: [a-z0-9.]+, checked \d{4}-\d\d-\d\d/);
  assert.equal(await page.inputValue('#destination'), 'usf');
  assert.equal(await page.inputValue('#program'), 'computer-science');
  assert.ok((await page.locator('#ask-answer a[href^="https://"]').count()) > 0, 'answer links its source');
  const before = seen.audit.replace(/computed in [\d.]+ ms/, '');
  for (const q of ['I got a c in MAC 2311 at Valencia. Does it count for USF computer science?', 'Does FSCJ ACG 2021 (accounting) count for UF business?',
    'I am at FSCJ and finished ACG 2021. Will I get into UF?', 'Does Santa Fe CHM 2045 count for UF biology chemistry?']) {
    seen = await askAndRead(q);
    assert.match(seen.line, /use the menus above/, q);
    assert.equal(seen.audit.replace(/computed in [\d.]+ ms/, ''), before, `declined question leaves the audit alone: ${q}`);
  }
  await page.fill('#term', 'Fall 2025');
  seen = await askAndRead('Does Valencia MAC 2311 count for USF computer science?');
  assert.match(seen.line, /only has 2026/);
  await page.fill('#term', '');
  // every requirement card shows an official link and the date it was checked
  await page.selectOption('#origin', 'santa-fe');
  await page.waitForSelector('#results .req');
  for (const card of await page.locator('#results .req .cite').allInnerTexts()) assert.match(card, /checked \d{4}-\d\d-\d\d/);
  assert.equal(await page.locator('#results .req .cite').count(), await page.locator('#results .req').count());
  await page.close();

  // 4b. a term outside the shipped data gets no audit; a supported one does; only UF and USF are selectable
  page = await open();
  await page.fill('#term', 'Fall 2025');
  await page.waitForFunction(() => !document.querySelector('#results .req'));
  assert.match(await page.innerText('#results'), /only has 2026/);
  await page.fill('#term', 'Spring 2027');
  await page.waitForSelector('#results .req');
  for (const o of await page.locator('#origin option').evaluateAll((os) => os.map((x) => x.value))) {
    await page.selectOption('#origin', o);
    assert.deepEqual(await page.locator('#destination option').evaluateAll((os) => os.map((x) => x.value).sort()), ['uf', 'usf']);
  }
  await page.close();

  // 5. no dead ends: every offered origin x destination x major renders requirement cards with a citation
  page = await open();
  const origins = await page.locator('#origin option').evaluateAll((os) => os.map((o) => o.value));
  let combos = 0;
  for (const o of origins) {
    await page.selectOption('#origin', o);
    const dests = await page.locator('#destination option').evaluateAll((os) => os.map((x) => x.value));
    for (const d of dests) {
      await page.selectOption('#destination', d);
      assert.equal(await page.inputValue('#destination'), d, `${o}: destination ${d} sticks`);
      const progs = await page.locator('#program option').evaluateAll((os) => os.map((x) => x.value));
      for (const m of progs) {
        await page.selectOption('#program', m);
        assert.equal(await page.inputValue('#program'), m, `${o}/${d}: major ${m} sticks`);
        assert.equal(await page.inputValue('#destination'), d, `${o}/${d}/${m}: destination unchanged by major`);
        await page.waitForSelector('#results .req');
        await page.waitForFunction(([oo, dd, mm]) => { const t = document.getElementById('audit-context').textContent; return t.includes(document.querySelector('#origin option[value="' + oo + '"]').textContent) && t.includes(document.querySelector('#program option[value="' + mm + '"]').textContent); }, [o, d, m]);
        assert.ok((await page.locator('#results .req').count()) > 0, `${o}/${d}/${m} has requirements`);
        assert.ok((await page.locator('#results a[href^="https://"]').count()) > 0, `${o}/${d}/${m} cites sources`);
        combos += 1;
      }
    }
  }
  assert.ok(combos >= 20, `combos ${combos}`);
  await page.close();

  // 6. phone width: no horizontal overflow; axe
  page = await open(390);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), 'no horizontal overflow');
  axing = true;
  await page.addScriptTag({ content: axeSource });
  const axe = await page.evaluate(() => window.axe.run());
  assert.deepEqual(axe.violations.map((v) => v.id), [], 'axe violations');
  await page.close();

  await browser.close();
  assert.deepEqual(errors, [], 'console errors: ' + JSON.stringify(errors));
  console.log(`browser checks passed (${combos} route/major combinations)`);
})().catch((e) => { console.error(e); process.exit(1); });
