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
  assert.ok((await gap.locator('.credit.gap').boundingBox()).y < 830, 'credit gap on the first screen, with room to read it');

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

  // 4. there is no free-text question box, and every requirement card shows an official link and the date it was checked
  await page.close();
  page = await open();
  assert.equal(await page.locator('#ask-input, #ask-btn, textarea').count(), 0, 'no free-text question box');
  await page.selectOption('#origin', 'santa-fe');
  await page.waitForSelector('#results .req');
  for (const card of await page.locator('#results .req .cite').allInnerTexts()) assert.match(card, /checked \d{4}-\d\d-\d\d/);
  assert.equal(await page.locator('#results .req .cite').count(), await page.locator('#results .req').count());
  await page.close();

  // 4a. what the review found on the page: half a bundle, disputed records, assumed matches, lecture and lab, uncited rows
  page = await open();
  const pick = async (origin, destination, program, ...courses) => {
    await page.selectOption('#origin', origin);
    await page.selectOption('#destination', destination);
    await page.selectOption('#program', program);
    for (const c of courses) {
      await page.fill('#course-input', c);
      await page.click('#add-btn');
      await page.waitForFunction((code) => [...document.querySelectorAll('.chip-code')].some((x) => x.textContent.replace(' ', '') === code), c);
    }
    await page.waitForFunction((n) => document.querySelectorAll('.courses tbody tr').length === n, courses.length);
    return { cards: await page.innerText('#results'), table: await page.innerText('.courses') };
  };
  let seen = await pick('broward', 'uf', 'warrington-business', 'ACG2001');
  assert.match(seen.table, /Only with another course/);
  assert.doesNotMatch(seen.table, /Direct equivalent/);
  seen = await pick('broward', 'usf', 'accounting', 'CGS1570');
  assert.match(seen.cards, /Ask advising\s*CGS 1570/);
  assert.match(seen.table, /records disagree/);
  seen = await pick('santa-fe', 'uf', 'cise-computer-science', 'PHY2048');
  assert.match(seen.cards, /PHY 2048 and PHY 2048L/);
  seen = await pick('fscj', 'uf', 'warrington-business', 'ENC1101');
  assert.match(seen.table, /searched, checked \d{4}-\d\d-\d\d/);
  await page.close();

  // 4c. Enter adds exactly what was typed: it never swaps in a suggested course
  page = await open();
  await page.selectOption('#origin', 'fscj');
  await page.selectOption('#destination', 'usf');
  await page.selectOption('#program', 'biology');
  await page.waitForFunction(() => /Biology/.test(document.getElementById('audit-context').textContent) && /Florida State College/.test(document.getElementById('audit-context').textContent));
  await page.fill('#course-input', 'BSC 1010');
  assert.ok((await page.locator('#suggest li').count()) > 0, 'a suggestion is showing');
  await page.press('#course-input', 'Enter');
  assert.equal(await page.locator('.chip').count(), 0, 'a partial code adds nothing');
  assert.match(await page.innerText('#add-msg'), /not in/);
  await page.close();

  // 4d. a selection whose data will not load shows nothing from the previous one
  const broken = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'audit-'));
  fs.cpSync(__dirname, broken, { recursive: true });
  fs.rmSync(path.join(broken, 'data', 'pair-broward__uf.js'));
  {
    const context = await browser.newContext();
    const p2 = await context.newPage();
    await p2.goto('file://' + path.join(broken, 'index.html'));
    await p2.waitForSelector('#results .req');
    await p2.selectOption('#origin', 'broward');
    await p2.waitForFunction(() => /Could not load/.test(document.getElementById('results').textContent));
    assert.equal(await p2.locator('#results .req').count(), 0, 'no verdicts left from the previous selection');
    await p2.fill('#course-input', 'ACG 2011');
    await p2.click('#add-btn');
    assert.match(await p2.innerText('#add-msg'), /did not load/, 'a failed load is not reported as a missing course');
    await p2.fill('#term', 'Fall 2025');
    await p2.waitForFunction(() => /only has 2026/.test(document.getElementById('results').textContent));
    await context.close();
  }
  fs.rmSync(broken, { recursive: true, force: true });

  // 4f. unconfirmed or unfinished work is never badged as partly met
  page = await open();
  await page.selectOption('#origin', 'miami-dade');
  await page.selectOption('#destination', 'usf');
  await page.selectOption('#program', 'biology');
  await page.waitForFunction(() => /Miami Dade/.test(document.getElementById('audit-context').textContent) && /Biology/.test(document.getElementById('audit-context').textContent));
  while (await page.locator('.chip-x').count()) await page.locator('.chip-x').first().click();
  await page.fill('#course-input', 'CHM 1045');
  await page.click('#add-btn');
  const card = page.locator('#results .req', { hasText: 'CHM 2045' }).first();
  await page.waitForFunction(() => /CHM 1045/.test(document.getElementById('results').textContent));
  assert.equal(await card.locator('.badge').innerText(), 'Ask advising');
  assert.match(await card.innerText(), /still needed: CHM 2045L/i);
  await page.selectOption('#origin', 'broward');
  await page.selectOption('#destination', 'uf');
  await page.selectOption('#program', 'warrington-business');
  await page.waitForFunction(() => /Broward/.test(document.getElementById('audit-context').textContent) && /Business Administration/.test(document.getElementById('audit-context').textContent));
  while (await page.locator('.chip-x').count()) await page.locator('.chip-x').first().click();
  await page.fill('#course-input', 'ACG 2001');
  await page.click('#add-btn');
  await page.locator('.chip-status').click();
  const bundle = page.locator('#results .req', { hasText: 'ACG 2021' }).first();
  await page.waitForFunction(() => /in progress/i.test(document.getElementById('results').textContent));
  assert.equal(await bundle.locator('.badge').innerText(), 'In progress, not complete');
  await page.close();

  // 4e. the program's application conditions are on the page
  page = await open();
  await page.selectOption('#destination', 'usf');
  await page.selectOption('#program', 'biology');
  await page.waitForFunction(() => /Before you apply/.test(document.getElementById('results').textContent));
  assert.match(await page.innerText('#results .apply'), /3 of[\s\S]*checked \d{4}-\d\d-\d\d/);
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
