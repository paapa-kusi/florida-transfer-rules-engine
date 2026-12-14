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

  // 4. plain-English ask is answered by the same engine
  await page.fill('#ask-input', 'I am at FSCJ and finished ACG 2021. Will I get into UF?');
  await page.click('#ask-btn');
  await page.waitForTimeout(800);
  assert.match(await page.innerText('#ask-answer'), /admission/i);
  await page.close();

  // 4a. asking about a failed or low-graded course never paints it as met
  page = await open();
  const askAndRead = async (q) => {
    await page.fill('#ask-input', q);
    await page.click('#ask-btn');
    await page.waitForTimeout(800);
    return { line: await page.innerText('#ask-answer'), audit: await page.innerText('#results') };
  };
  let seen = await askAndRead('FSCJ: ACG 2021 done, failed ECO 2013, STA 2023 in progress. Where do I stand for UF business?');
  assert.doesNotMatch(seen.audit, /Met\s*ECO 2013/);
  assert.match(seen.audit, /In progress\s*STA 2023/);
  seen = await askAndRead('I got a C in MAC 2311 at Valencia. Does that satisfy the Calculus I requirement for USF Computer Science?');
  assert.match(seen.line, /below the minimum B/);
  assert.doesNotMatch(seen.audit, /Met\s*MAC 2311/);
  // review 2: lower-case grades, a D on both codes, and a C+/C in a bundle must not be painted as met
  seen = await askAndRead('At FSCJ I took ACG 2021 (d) and ECO 2013 (f). Do those count as met for UF business?');
  assert.doesNotMatch(seen.audit, /Met\s*(ACG 2021|ECO 2013)/);
  seen = await askAndRead('I took BSC 2010 and BSC 2010L at Santa Fe and got a D. Does that count for UF biology?');
  assert.doesNotMatch(seen.audit, /Met\s*BSC 2010/);
  seen = await askAndRead('Broward: PHY 2048 and PHY 2048L finished with a C+. Is Physics I met for USF computer science?');
  assert.doesNotMatch(seen.audit, /Met\s*PHY 2048/);
  assert.equal(await page.inputValue('#destination'), 'usf');
  assert.equal(await page.inputValue('#program'), 'computer-science');
  await page.close();

  // review 3: lower-case grades, and an abstaining question about a failed course repaints the audit (the 0-click page starts with ACG 2021 met)
  page = await open();
  assert.match(await page.innerText('#results'), /Met\s*ACG 2021/);
  seen = await askAndRead('I failed ACG 2021 at FSCJ. Does it count for UF business?');
  assert.doesNotMatch(seen.audit, /Met\s*ACG 2021/);
  for (const q of ['I took MAC 2311 at Valencia and got a c. Does that satisfy Calculus I for USF computer science?',
    'C+ in Valencia MAC 2311: does that satisfy Calculus I for USF computer science?',
    'USF CS requires a B in MAC 2311, and I got a C at Valencia. Is Calculus I satisfied?']) {
    seen = await askAndRead(q);
    assert.doesNotMatch(seen.audit, /Met\s*MAC 2311/, q);
  }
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
