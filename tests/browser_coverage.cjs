// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
// Optional. From the project root with playwright-core available to Node and Chromium installed:
//   CHROMIUM=/path/to/chromium node tests/browser_coverage.cjs [--baseline]
// Each page's V8 ranges cover offsets in its exact inline JavaScript, including comments and
// whitespace. An inner range overrides outer ranges. Union the executed offsets across visits,
// then divide covered UTF-8 bytes by all inline script bytes. This is not branch or line coverage.
// Set GAPS=1 for unexecuted excerpts. The interactive run requires more than 90% on each page.
// JSON payloads and the review Web Worker (a blob built from JSON) are outside the page targets.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { chromium } = require('playwright-core');

const origin = 'https://davmunrey.github.io/anti-slop-index/';
const pages = new Map();
for (const name of ['home', 'directory', 'skills', 'review', 'compare', 'trends']) {
  const part = name === 'home' ? '' : name + '/';
  const html = fs.readFileSync(path.join('docs', part, 'index.html'), 'utf8');
  const scripts = [...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)]
    .filter(([, attrs]) => !attrs.includes('application/json'));
  assert.equal(scripts.length, 1, 'Expected one page script in ' + name);
  const source = scripts[0][2];
  pages.set(name, { url: origin + part, html, source, hits: new Uint8Array(source.length), seen: false });
}

function collect(scripts) {
  for (const script of scripts) {
    const page = [...pages.values()].find(x => x.source === script.source);
    if (!page) continue;
    page.seen = true;
    const mask = new Uint8Array(script.source.length);
    const ranges = script.functions.flatMap(fn => fn.ranges)
      .sort((a, b) => a.startOffset - b.startOffset || b.endOffset - a.endOffset);
    for (const r of ranges) mask.fill(r.count > 0 ? 1 : 0, r.startOffset, r.endOffset);
    for (let i = 0; i < mask.length; i++) page.hits[i] |= mask[i];
  }
}

function report() {
  let total = 0, covered = 0;
  const below = [];
  const print = (name, hits, count) => console.log(name, hits + '/' + count, (hits / count * 100).toFixed(2) + '%');
  for (const [name, { source, hits, seen }] of pages) {
    assert(seen, 'Missing coverage for ' + name);
    let used = 0;
    for (let i = 0; i < hits.length;) {
      const flag = hits[i], start = i;
      while (i < hits.length && hits[i] === flag) i++;
      const part = source.slice(start, i);
      if (flag) used += Buffer.byteLength(part);
      else if (process.env.GAPS && part.trim()) {
        console.log('  ', name, source.slice(0, start).split('\n').length, part.trim().slice(0, 100));
      }
    }
    const size = Buffer.byteLength(source);
    print(name, used, size);
    if (used * 10 <= size * 9) below.push(name);
    total += size;
    covered += used;
  }
  print('All page scripts', covered, total);
  if (!process.argv.includes('--baseline')) assert.deepEqual(below, [], 'At or below 90% on ' + below.join(', '));
}

const errors = [];
async function visit(browser, name, test, hash = '', options = {}, setup) {
  const page = await browser.newPage({ reducedMotion: 'reduce', ...options });
  page.on('pageerror', e => errors.push(e.message));
  page.setDefaultTimeout(10000);
  await page.route('**/*', route => {
    const fixture = [...pages.values()].find(x => x.url === route.request().url().split(/[?#]/)[0]);
    return fixture ? route.fulfill({ contentType: 'text/html; charset=utf-8', body: fixture.html }) : route.abort();
  });
  if (setup) await setup(page);
  await page.coverage.startJSCoverage({ resetOnNavigation: false });
  await page.goto(pages.get(name).url + hash);
  if (test) await test(page);
  collect(await page.coverage.stopJSCoverage());
  await page.close();
}

async function main() {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined });
  try {
    for (const name of pages.keys()) await visit(browser, name);
    if (!process.argv.includes('--baseline')) await exercise(browser);
    assert.deepEqual(errors, []);
    report();
  } finally { await browser.close(); }
}

async function clipboard(page, enabled) {
  // Avoid writing to a system clipboard. Each context gets its own test value.
  await page.evaluate(on => Object.defineProperty(navigator, 'clipboard', {
    configurable: true, value: on ? { writeText: async text => { window.copied = text; } } : null,
  }), enabled);
}

async function download(page, selector) {
  const [file] = await Promise.all([page.waitForEvent('download'), page.click(selector)]);
  return fs.readFileSync(await file.path(), 'utf8');
}

async function home(p) {
  // Change the booking rule, then compare the API prediction with the seats shown.
  const text = id => p.innerText('#'+id);
  const risks = () => p.locator('#seats .conflict').count();
  const enter = async value => {
    await p.fill('#lab-input', value);
    await p.press('#lab-input', 'Enter');
  };
  assert.equal(await risks(), 4);
  assert.match(await text('save-title'), /4 seats at risk/);
  const setup = '.save .after-fix a';
  assert.equal(await p.isVisible(setup), false);
  assert.match(await text('response'), /201 Created.*409/);
  assert.equal(await p.isVisible('#request'), true);
  assert.match(await text('diagnostic'), /LOGIC001.*booking.py:4/);
  await p.press('#try-review', 'Enter');
  assert.equal(await p.locator('#lab-tests .fail').count(), 1);
  assert.equal(await p.evaluate(() => document.activeElement.id), 'apply-rule');
  await p.keyboard.press('Enter');
  assert.equal(await risks(), 0);
  assert.equal(await text('save-title'), 'All four checks pass.');
  assert.equal(await p.isVisible(setup), true);
  assert.equal(await p.getAttribute(setup, 'href'), 'https://github.com/Davmunrey/anti-slop-index/tree/main/examples/pr-review');
  assert.equal(await p.getAttribute('.star', 'href'), 'https://github.com/Davmunrey/anti-slop-index');
  await p.click('#apply-rule');
  assert.equal(await p.isVisible('.save h2 .before-fix'), true);
  await p.click('#base-view');
  assert.equal(await risks(), 0);
  assert.match(await text('save-title'), /4 seats at risk/);
  assert.equal(await p.isVisible(setup), false);
  assert.match(await text('response'), /409 Conflict/);
  await p.click('#change-view');
  await p.click('#run-check');
  assert.equal(await p.locator('#lab-tests .fail').count(), 1);
  await p.click('#apply-rule');
  assert.equal(await text('case-count'), '4/4');
  assert.equal(await risks(), 0);
  await p.click('#apply-rule');
  await p.selectOption('#condition', 'held');
  assert.equal(await risks(), 9);
  assert.match(await text('save-title'), /9 seats at risk/);
  await p.selectOption('#condition', 'sold and held');
  assert.equal(await risks(), 13);
  assert.match(await text('save-title'), /13 seats at risk/);
  await p.click('#show-terminal');
  await p.locator('#seats button').filter({hasText:'A3'}).click();
  assert.match(await text('seat-info'), /already bought/);
  await enter('fix');
  assert.equal(await risks(), 0);
  await enter('seat a1');
  assert.match(await text('seat-info'), /seat is free/);
  await enter('check');
  assert.equal(await p.locator('#lab-tests .pass').count(), 4);
  await p.click('#show-terminal');
  await enter('reset');
  await enter('help');
  assert.match(await text('diagnostic'), /Try seat/);
  await enter('seat Z9');
  assert.match(await text('request'), /C4/);
  assert.deepEqual(JSON.parse(await download(p, '#download-booking')),
    JSON.parse(fs.readFileSync('examples/booking/pair.json','utf8')));
  await p.setViewportSize({width:320,height:760});
  // One stop on the map, including after a terminal command. Do not wrap at the edges.
  await enter('seat a1');
  await p.press('#change-view', 'Tab');
  for (const [key,expected] of [['ArrowLeft','A1'],['ArrowUp','A1'],['ArrowRight','A2'],['ArrowDown','B2'],
                                 ['ArrowUp','A2'],['ArrowLeft','A1'],['Shift+ArrowDown','A1']]) {
    await p.keyboard.press(key);
    assert.equal(await p.innerText('#seats button:focus[aria-pressed=true]'), expected);
    assert.match(await text('request'), new RegExp('/'+expected));
  }
  assert.equal(await p.locator('#seats button[tabindex="0"]').count(), 1);
  await p.keyboard.press('Tab');
  assert.equal(await p.evaluate(() => document.activeElement.id), 'download-booking');
  await p.click('#show-cases');
  await p.click('#apply-rule');
  assert.equal(await p.isVisible(setup), true);
  assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth), 320);
  assert(await p.locator('.local-review pre').evaluate(el => el.scrollWidth <= el.clientWidth));
  await p.setViewportSize({width:1280,height:800});
  await clipboard(p, true);
  const compare = 'npx --ignore-scripts github:Davmunrey/anti-slop-index#be58d2d6fdbcf390052eba702005bf8dc0f9ecc0' +
    ' code compare --base HEAD~1 --head HEAD --impact --history';
  await p.click('#copy-compare');
  assert.equal(await p.evaluate(() => window.copied), compare);
  assert.match(await p.getAttribute('.review-proof a', 'href'), /pull\/213#issuecomment-7677581753$/);
  assert.match(await p.getAttribute('#your-repo .action', 'href'), /first-review\.md$/);
  const replay = 'node bin/anti-slop.cjs code cases --replay examples/booking/pair.json';
  await p.click('#copy-replay');
  assert.equal(await p.evaluate(() => window.copied), replay);
  await p.click('.command');
  assert.match(await p.evaluate(() => window.copied), /npx skills add/);
  await clipboard(p, false);
  await p.click('#copy-compare');
  assert.equal(await p.inputValue('#compare-state input'), compare);
  await p.click('#copy-replay');
  assert.equal(await p.inputValue('#replay-state input'), replay);
  await p.click('.command');
  assert.match(await p.inputValue('#install-state input'), /anti-slop-index/);
  await p.evaluate(() => scrollTo(0, document.documentElement.scrollHeight));
  await p.waitForSelector('.advance[aria-pressed=true]');
  await p.evaluate(() => scrollTo(0, 0));
  await p.waitForSelector('.advance[aria-pressed=false]');
  for (const button of await p.locator('.modes button').all()) {
    await button.click();
    await p.click('.advance');
    await p.click('.advance');
    assert.equal(await button.getAttribute('aria-pressed'), 'true');
  }
  await p.click('#start');
  const draft = p.frameLocator('#preview iframe').locator('#draft');
  assert.equal(await draft.inputValue(), '');
  await p.click('#preview button');
  await p.click('.try-edit:visible');
  await p.frameLocator('#preview iframe').locator('#pin:enabled').waitFor();
  assert(await draft.inputValue());
  await draft.press('Escape');
  await p.waitForSelector('#preview', { state: 'hidden' });
}

async function skills(p) {
  await clipboard(p, true);
  const choice = p.locator('a[href="#skill-design"]');
  await choice.click();
  const toggle = p.locator('#skill-design button');
  await toggle.click();
  assert.equal(await toggle.getAttribute('aria-expanded'), 'true');
  await toggle.click();
  await p.click('#sp-copy');
  assert.match(await p.evaluate(() => window.copied), /CC BY 4.0/);
  assert.equal(await download(p, '#sp-download'), fs.readFileSync('skills/anti-slop-design/SKILL.md', 'utf8'));
  await p.setViewportSize({ width: 375, height: 800 });
  await p.selectOption('#sp-pick', 'skill-code');
  await clipboard(p, false);
  await p.click('#sp-share');
  assert.equal(await p.inputValue('#sp-fallback textarea'), origin + 'skills/#skill-code');
  await p.goBack();
  await p.waitForSelector('#skill-design:visible');
}

async function directory(p) {
  await clipboard(p, true);
  const visible = p.locator('.entry:visible');
  const total = await visible.count();
  assert(await visible.evaluateAll(items => items.every(item => Number(item.dataset.stars) >= 500)));
  await p.click('#saved');
  assert.match(await p.innerText('#empty-title'), /No bookmarks/);
  await p.click('#recover');
  await p.click('#recent');
  assert.equal(await visible.count(), Number(await p.getAttribute('#recent', 'data-count')));
  await p.click('#everything');
  await p.keyboard.press('Alt+/');
  await p.keyboard.type('tabler');
  await p.keyboard.press('Enter');
  const hits = await visible.count();
  assert(hits > 0 && hits < total);
  await p.selectOption('#order', 'stars');
  await p.selectOption('#area', 'writing');
  assert.equal(await visible.count(), 0);
  await p.click('#recover');
  assert.equal(await visible.count(), hits);
  await p.goBack();
  await p.waitForSelector('#recover');
  await p.goForward();
  await visible.first().waitFor();
  await p.click('#share');
  assert.equal(await p.evaluate(() => window.copied), p.url());
  await p.selectOption('#order', 'name');
  await visible.first().locator('.save').click();
  await p.click('#saved');
  assert.equal(await visible.count(), 1);
  assert.match(await download(p, '#export'), /CC BY 4.0/);
  await p.locator('.areas a:visible').first().click();
  await p.locator('.back:visible').first().click();
  assert.equal(await p.evaluate(() => document.activeElement.id), 'q');
  await visible.first().locator('.save').click();
  assert.equal(await p.innerText('#saved-count'), '0');
  await p.click('#reset');
  await p.click('#more summary');
  await p.selectOption('#language', 'es');
  await p.selectOption('#kind', 'field-guide');
  assert(await visible.count());
  await p.fill('#q', 'unknownword123456');
  assert.equal(await p.innerText('#recover'), 'Clear search');
  await p.click('#recover');
  assert.equal(await p.inputValue('#language'), 'es');
  await p.selectOption('#area', 'writing');
  await p.selectOption('#kind', 'css-framework');
  await p.click('#recover');
  await p.click('#open-all');
  assert.equal(await p.locator('.entry details[open]').count(), total);
  await p.click('#open-all');
  await clipboard(p, false);
  await p.click('#share');
  assert.equal(await p.inputValue('#share-link input'), origin + 'directory/#index');
  await p.goto(origin + 'directory/#license');
  await p.waitForSelector('#license[open]');
}

async function compare(p) {
  await clipboard(p, true);
  const textOnly = await p.evaluate(() => JSON.parse(document.getElementById('data').textContent)
    .pairs.filter(pair => pair.area === 'chat-style').every(pair => pair.replies.every(r => r.kind === 'text')));
  assert(textOnly, 'The fixture must only contain text replies');
  await p.click('#select-all');
  assert(await p.isDisabled('#start'));
  // Use only archived text replies. Do not execute code in generated page examples.
  await p.check('#areas-pick [value="chat-style"]');
  await p.fill('#name', 'Reviewer');
  await p.click('#start');
  await p.check('#source');
  assert(await p.isVisible('#reply-A pre.source'));
  await p.uncheck('#source');
  await p.check('#stack');
  await p.uncheck('#stack');
  await p.click('#jump-vote');
  await p.keyboard.press('Space');
  await p.fill('#why', 'Shorter, clearer.');
  await p.keyboard.press('Alt+Shift+n');
  assert.match(await p.innerText('#where'), /Pair 1 /);
  await p.click('#clear-choice');
  assert.match(await p.innerText('#vote-status'), /reason stays/);
  await p.check('input[value=B]');
  await p.keyboard.press('Alt+Shift+n');
  assert.match(await p.innerText('#where'), /Pair 2 /);
  await p.keyboard.press('Alt+Shift+p');
  await p.keyboard.press('Alt+Shift+v');
  assert(await p.isChecked('input[value=B]'));
  await p.click('#view-answers');
  const csv = await p.inputValue('#answers');
  assert.match(csv, /"Reviewer".*"B","Shorter, clearer."/);
  assert.equal(await download(p, '#download'), csv);
  await p.click('#copy');
  assert.equal(await p.evaluate(() => window.copied), csv);
  await p.click('#back-to-pairs');
  await p.click('#back-to-intro');
  await p.click('#to-done');
  await clipboard(p, false);
  await p.click('#copy');
  assert.equal(await p.evaluate(() => document.activeElement.id), 'answers');
  await p.click('#back-to-pairs');
  await p.click('#next');
  const pairs = await p.locator('#review-pair option').count();
  for (let i = 1; i < pairs; i++) {
    await p.check('input[value=none]');
    await p.click('#next');
  }
  assert(await p.isVisible('#done'));
  await p.click('#clear');
  await p.click('#clear');
  assert.equal(await p.inputValue('#name'), '');
}

async function review(p) {
  const ready = () => p.waitForSelector('#export:enabled');
  p.on('dialog', dialog => dialog.accept());
  await clipboard(p, true);
  await ready();
  await p.click('#previewEdit');
  assert(await p.isVisible('#revision'));
  await p.click('#previewEdit');
  await p.click('#card');
  await p.click('.share-proof .copy');
  assert.match(await p.evaluate(() => window.copied), /Draft score/);
  await p.click('.share-proof button[autofocus]');
  await p.click('#pin');
  await p.click('#diff');
  assert.match(await p.innerText('#list'), /No change/);
  await p.click('#catalog');
  await p.fill('#search', 'W003');
  const rule = p.locator('[data-id="W003"]');
  await rule.locator('summary').click();
  await rule.locator('.rule-links button').click();
  assert.match(await p.evaluate(() => window.copied), /review\/#W003$/);
  await rule.locator('.rule-links a').click();
  await p.waitForURL(/#W003$/);
  await p.waitForFunction(() => document.activeElement.tagName === 'SUMMARY');
  const draft = 'Cafe\u0301. In conclusion, let us delve into this rich tapestry.\n';
  await p.fill('#draft', draft);
  await ready();
  await p.click('#hits');
  const first = p.locator('#list details').first();
  if (!await first.locator('.body').isVisible()) {
    await first.locator('summary').click();
  }
  await first.locator('.body > button').first().click();
  const text = await p.locator('#draft').evaluate(el => {
    const { selectionStart, selectionEnd } = el;
    el.setSelectionRange(selectionStart, selectionStart);
    el.click();
    return el.value.slice(selectionStart, selectionEnd);
  });
  assert(text && draft.includes(text));
  await p.click('#diff');
  assert.match(await p.innerText('#list'), /→/);
  const report = JSON.parse(await download(p, '#export'));
  assert(report.baseline && report.draft.rules.length);
  assert(!JSON.stringify(report).includes('tapestry'));
  await clipboard(p, false);
  await p.click('#card');
  await p.click('.share-proof .copy');
  assert.match(await p.inputValue('.share-proof textarea'), /Before.*\nAfter/);
  await p.keyboard.press('Escape');
  await p.selectOption('#domain', 'code');
  await ready();
  assert.match(await p.innerText('#delta'), /lines?/);
  await p.click('#card');
  assert.match(await p.getAttribute('.share-proof img', 'alt'), /nonblank lines/);
  await p.keyboard.press('Escape');
  await p.click('#restore');
  await ready();
  await p.click('#diff');
  await p.click('#drop');
  await ready();
  await p.click('#clear');
  await ready();
  assert.equal(await p.inputValue('#draft'), '');
  await p.click('#sample');
  await ready();
  await p.selectOption('#domain', 'writing-es');
  await ready();
  const file = (name, value) => ({ name, mimeType: 'text/plain', buffer: Buffer.from(value) });
  for (const [bad, expected] of [
    [file('data.csv', 'x'), /Choose one/],
    [file('binary.txt', [255]), /UTF-8/],
    [file('empty.md', ' '), /no text/],
    [file('too-long.mdx', 'x'.repeat(100001)), /shorter/],
  ]) {
    await p.setInputFiles('#localFile', bad);
    await p.waitForFunction(() => document.getElementById('fileAlert').textContent);
    assert.match(await p.innerText('#fileAlert'), expected);
  }
  const [picker] = await Promise.all([p.waitForEvent('filechooser'), p.click('#openFile')]);
  await picker.setFiles(file('short.md', 'One\r\nTwo'));
  await p.waitForFunction(() => document.querySelector('#draft').value === 'One\nTwo');
  await ready();
  const data = await p.evaluateHandle(() => {
    const transfer = new DataTransfer();
    transfer.items.add(new File(['Dropped text'], 'note.txt'));
    return transfer;
  });
  for (const type of ['dragover', 'dragleave', 'drop']) {
    await p.dispatchEvent('#draft', type, { dataTransfer: data });
  }
  await p.waitForFunction(() => document.querySelector('#draft').value === 'Dropped text');
  await ready();
  await p.fill('#draft', 'x'.repeat(100001));
  assert.match(await p.innerText('#alert'), /100,000/);
}

// Eligibility can change at the next catalog refresh, even for this fixed historical fixture.
function expectedCounts(){
  const {history} = JSON.parse(pages.get('trends').html.match(/<script type="application\/json" id="data">([^<]+)<\/script>/)[1]);
  const counts=[0,0,0,0];
  for(const [repo,stars] of Object.entries(history['2026-12-08'])){
    if(stars<500) continue;
    const before=history['2026-12-07'][repo];
    counts[before===undefined?3:stars>before?0:stars<before?1:2]++;
  }
  return counts[0]+' rising · '+counts[1]+' falling · '+counts[2]+' unchanged · '+counts[3]+' missing a comparison';
}
async function trends(p) {
  await p.getByText(/Live data unavailable/).waitFor();
  assert.equal(await p.inputValue('#date'),'2026-12-08');
  assert.equal(await p.innerText('#count'),expectedCounts());
  await p.click('#more');
  await p.fill('#search','tt-a1i/archify');
  assert.match(await p.innerText('#results'),/\+469/);
  await p.click('summary');
  assert.match(await p.innerText('#results'),/105,240/);
  await p.selectOption('#period','30');
  assert.match(await p.innerText('#results'),/No matching pair/);
  await p.fill('#search','');
  await p.selectOption('#evidence','verified');
  await p.selectOption('#area','Code');
  await p.selectOption('#order','rate');
  await p.setViewportSize({width:350,height:790});
  assert(await p.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
  await p.fill('#search','not_in_any_project_name_00');
  assert.equal(await p.locator('details').count(),0);
}

// End each V8 coverage session before navigating away from that document.
// Some versions of Chromium discard the old script's ranges across reloads.
async function historyScenarios(browser) {
  const snapshot = JSON.parse(pages.get('trends').html.match(/<script type="application\/json" id="data">([^<]+)<\/script>/)[1]);
  const remote='https://raw.githubusercontent.com/Davmunrey/anti-slop-index/star-history/history.json';
  const [a,b,c,d] = Object.keys(snapshot.catalog);
  const history={'2026-12-13':{[a]:500,[b]:700,[c]:650,[d]:499,'Other/Unknown':1000},
    '2026-12-12':{[a]:530,[b]:499,[c]:650,[d]:900},
    '2026-12-06':{[a]:550,[b]:600,[c]:0},'2026-11-13':{[b]:690},'2026-11-12':{'Other/Unknown':1000}};
  const reply=json=>p=>p.route(remote,route=>route.fulfill({json,headers:{'Access-Control-Allow-Origin':'*'}}));
  const options={viewport:{width:350,height:790}};
  await visit(browser,'trends',async p=>{
    await p.getByText(/GitHub history/).waitFor();
    assert.match(await p.innerText('#count'),/1 rising · 1 falling · 1 unchanged/);
    await p.selectOption('#order','losses');
    assert.equal(await p.locator('details b').first().innerText(),a);
    await p.selectOption('#period','7');
    await p.selectOption('#order','rate');
    assert.match(await p.locator('summary').first().innerText(),/16.67% growth/);
    const data=JSON.parse(await download(p,'#export'));
    assert.deepEqual(data.repos.map(row=>row.repo).sort(),[a,b,c].sort());
    const [first,second,third] = [a,b,c].map(name=>{
      const row = data.repos.find(item=>item.repo===name);
      assert.ok(row, 'Missing exported row for '+name);
      return row;
    });
    assert.equal(first.stars,500);
    assert.equal(second.d1,201);
    assert.equal(first.d30,null);
    assert.equal(third.rate,null);
    assert.equal(second.d30,10);
    await p.selectOption('#order','stars');
    await p.selectOption('#date','2026-12-12');
    assert.deepEqual(await p.locator('details b').allTextContents(),[d,c,a]);
    await p.selectOption('#date','2026-12-06');
    assert.equal(await p.locator('details b').first().innerText(),b);
    assert(await p.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
    await p.selectOption('#date','2026-11-12');
    assert.equal(await p.locator('details').count(),0);
    assert(await p.isHidden('#export'));
    assert(await p.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
  },'',options,reply(history));
  for (const invalid of [{'2026-12-13':{[a]:'wrong'}}, [], {'2035-13-31':{}}, {'2026-12-13':{}}]) {
    await visit(browser,'trends',async p=>{
      await p.waitForLoadState('networkidle');
      assert.match(await p.innerText('#source'),/Built-in history/);
      assert.equal(await p.innerText('#count'),expectedCounts());
    },'',options,reply(invalid));
  }
}

async function exercise(browser) {
  await visit(browser, 'trends', trends);
  await historyScenarios(browser);
  await visit(browser, 'home', home, '', { reducedMotion: 'no-preference', viewport: { width: 1050, height: 540 } });
  await visit(browser, 'directory', directory);
  await visit(browser, 'directory', async p => {
    await p.addInitScript(() => Object.defineProperty(window, 'localStorage', {
      get: () => { throw new DOMException('Denied', 'SecurityError'); },
    }));
    await p.reload();
    await p.locator('.entry:visible .save').first().click();
    assert.match(await p.innerText('#storage-note'), /unavailable/);
    assert.equal(await p.innerText('#saved-count'), '1');
  }, '#index?kind=unknown&license=MIT');
  await visit(browser, 'skills', skills);
  await visit(browser, 'compare', compare);
  await visit(browser, 'review', review);
  await visit(browser, 'review', async p => {
    await p.waitForSelector('[data-id="W003"][open]');
    assert.equal(await p.inputValue('#search'), 'W003');
  }, '#W003');
  const redirects = [['#skills', 'skills/#skills'], ['#scorer', 'review/'], ['#index', 'directory/#index']];
  for (const [hash, dest] of redirects) {
    await visit(browser, 'home', p => p.waitForURL(origin + dest), hash);
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
