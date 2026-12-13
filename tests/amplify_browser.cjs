// SPDX-License-Identifier: Apache-2.0
// Exercise both file:// and a supplied static site. Block unexpected requests.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright-core');

const root = path.resolve(__dirname,'..');
const url = process.env.AMPLIFY_URL || pathToFileURL(path.join(root,'examples/amplify/app/index.html')).href;
const fixture = fs.readFileSync(path.join(root,'examples/console/shipping.json'),'utf8');
const sample = () => JSON.parse(fixture);

function checkHeaders(headers) {
  assert.equal(headers['x-content-type-options'],'nosniff');
  assert.equal(headers['x-frame-options'],'DENY');
  assert.equal(headers['referrer-policy'],'no-referrer');
  assert.match(headers['cache-control'] || '',/\bmust-revalidate\b/);
  const permissions = (headers['permissions-policy'] || '').split(',').map(rule => rule.trim());
  for (const rule of ['camera=()','microphone=()','geolocation=()']) assert(permissions.includes(rule));
  const html = fs.readFileSync(path.join(root,'examples/amplify/app/index.html'),'utf8');
  const policy = html.match(/http-equiv="Content-Security-Policy" content="([^"]+)"/)[1];
  assert.equal(headers['content-security-policy'],policy + "; frame-ancestors 'none'");
}

async function checkScreenshots(page,button,see,snapshot,fits) {
  const panel = page.locator('#screenshots');
  const before = panel.getByLabel('Before',{exact:true});
  const after = panel.getByLabel('After',{exact:true});
  const slider = panel.getByRole('slider');
  const status = panel.getByRole('status');
  const preview = panel.locator('canvas');
  const png = buffer => ({name:'capture.png',mimeType:'image/png',buffer});
  const samplePixel = x => preview.evaluate((canvas,x) =>
    Array.from(canvas.getContext('2d').getImageData(x,0,1,1).data),x);
  const empty = async () => {
    assert(await preview.isHidden());
    assert.equal(await before.inputValue(),'');
    assert.equal(await after.inputValue(),'');
    assert.equal(await status.textContent(),'');
    assert(await preview.evaluate(canvas => !canvas.width && !canvas.height));
  };

  // Capture the real example cards before opening the panel. Keep network blocking active.
  const cards = page.locator('#heads .head');
  const first = {...png(await cards.first().screenshot()),name:'before.png'};
  const second = {...png(await cards.last().screenshot()),name:'after.png'};
  await page.evaluate(() => { location.hash = 'screenshots'; });
  await before.waitFor();
  assert(await panel.locator('summary').evaluate(node => node === document.activeElement));
  await before.setInputFiles(first);
  await see('Choose the After screenshot to compare.');
  await after.setInputFiles(second);
  await slider.waitFor();
  assert.match(await status.textContent(),/^[1-9][\d,]* of [\d,]+ pixels changed/);
  const rect = await preview.boundingBox();
  await page.mouse.move(rect.x + rect.width / 2,rect.y + 10);
  await page.mouse.down();
  await page.mouse.move(rect.x + rect.width / 3,rect.y + 10);
  await page.mouse.up();
  assert.equal(await slider.inputValue(),'33');
  await snapshot('screenshots');
  await button('Highlight changes');
  assert(await slider.isHidden());
  await snapshot('diff');
  await page.setViewportSize({width:320,height:740});
  await fits();
  await snapshot('diff-mobile');
  await button('Highlight changes');
  await fits();
  await snapshot('screenshots-mobile');
  await button('Clear images');
  await empty();
  await see('LOGIC001 · line 5');

  const image = async (type,changed = false,width = 4) => {
    const encoded = await page.evaluate(({type,changed,width}) => {
      const canvas = document.createElement('canvas');
      canvas.width = width;
      canvas.height = 1;
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = '#0000ff';
      ctx.fillRect(0,0,width,1);
      if (changed) ctx.clearRect(0,0,1,1);
      return canvas.toDataURL(type).split(',')[1];
    },{type,changed,width});
    return {name:'test.' + type.split('/')[1],mimeType:type,buffer:Buffer.from(encoded,'base64')};
  };
  const blue = await image('image/png');
  const transparent = await image('image/png',true);
  await page.evaluate(bytes => {
    const transfer = new DataTransfer();
    transfer.items.add(new File([new Uint8Array(bytes)],'drop.png',{type:'image/png'}));
    window.dispatchEvent(new DragEvent('drop',{dataTransfer:transfer}));
  },Array.from(blue.buffer));
  await see('Choose the After screenshot to compare.');
  await see('LOGIC001 · line 5');
  await after.setInputFiles(transparent);
  await see('1 of 4 pixels changed · 25.00%');
  await slider.press('Home');
  assert.deepEqual(await samplePixel(0),[0,0,0,0]);
  await slider.press('End');
  assert.deepEqual(await samplePixel(0),[0,0,255,255]);
  await button('Highlight changes');
  assert.deepEqual(await samplePixel(0),[215,33,82,255]);
  assert.deepEqual(await samplePixel(1),[191,191,191,255]);
  await after.setInputFiles(await image('image/png',false,5));
  await see('Sizes differ. Before is 4 × 1 and After is 5 × 1. Choose matching dimensions.');
  assert(await preview.isHidden());

  for (const type of ['image/jpeg','image/webp']) {
    const still = await image(type);
    await before.setInputFiles(still);
    await after.setInputFiles(still);
    await see('0 of 4 pixels changed · 0.00%');
    await slider.waitFor();
    await button('Clear images');
  }
  const rejected = async (file,message = 'Choose a valid PNG, JPEG or WebP screenshot.') => {
    await before.setInputFiles(file);
    await see(message);
    assert.equal(await before.inputValue(),'');
    assert(await preview.isHidden());
  };
  await rejected(png(Buffer.from('<svg xmlns="http://www.w3.org/2000/svg"></svg>')));
  await rejected({...blue,mimeType:'image/jpeg'});
  await rejected(png(blue.buffer.subarray(0,24)));
  await rejected(png(Buffer.alloc(8 * 1024 * 1024 + 1)),'Choose a screenshot up to 8 MiB.');
  for (const [width,height] of [[4097,1],[2001,2000]]) {
    const oversize = Buffer.from(blue.buffer);
    oversize.writeUInt32BE(width,16);
    oversize.writeUInt32BE(height,20);
    await rejected(png(oversize),'Use at most 4 million pixels and 4,096 px per side.');
  }

  // Force a decode to finish after the user discards its input.
  await before.setInputFiles(blue);
  await see('Choose the After screenshot to compare.');
  await page.evaluate(() => {
    const decode = window.createImageBitmap.bind(window);
    window.createImageBitmap = async file => {
      window.createImageBitmap = decode;
      const bitmap = await decode(file);
      window.pendingImage = bitmap;
      return new Promise(resolve => { window.finishDecode = () => resolve(bitmap); });
    };
  });
  await after.setInputFiles(transparent);
  await page.waitForFunction(() => window.finishDecode);
  await panel.locator('summary').click();
  await page.waitForFunction(() => !document.getElementById('before').value);
  await page.evaluate(() => window.finishDecode());
  await page.waitForFunction(() => window.pendingImage.width === 0);
  await panel.locator('summary').click();
  await empty();
  await before.setInputFiles(blue);
  await after.setInputFiles(blue);
  await see('0 of 4 pixels changed · 0.00%');
  await button('Clear');
  await empty();
  const webp = await image('image/webp',true);
  await page.evaluate(bytes => {
    const transfer = new DataTransfer();
    for (const name of ['before.webp','after.webp']) {
      transfer.items.add(new File([new Uint8Array(bytes)],name,{type:'image/webp'}));
    }
    window.dispatchEvent(new DragEvent('drop',{dataTransfer:transfer}));
  },Array.from(webp.buffer));
  await see('0 of 4 pixels changed · 0.00%');
  await see('Open a comparison');
  await panel.locator('summary').click();
  await page.evaluate(() => { location.hash = ''; });
  await button('Open example');
}

async function checkImpact(page,upload,see,fits,snapshot,invalid) {
  const pair = sample();
  const root = pair.right.files[0].file;
  const first = [{file:root},{file:'cart.ts',line:8}];
  const second = [...first,{file:'checkout.ts',line:12}];
  const third = [...second,{file:'form.tsx',line:4}];
  const fourth = [...third,{file:'src/' + 'a'.repeat(480) + '.tsx',line:3}];
  pair.left.impact = {roots:[root],eligible:1,scanned:1,unresolved:0,limited:false,traces:[],omitted:0};
  pair.right.impact = {roots:[root],eligible:6,scanned:5,unresolved:2,limited:true,
    traces:[first,second,third,fourth],omitted:1};
  await page.setViewportSize({width:320,height:740});
  await upload(pair.right);
  const panel = page.locator('#heads details');
  await see('Reviewed revision');
  await see('Passed');
  await see('Partial import graph · 1 unchanged file skipped · 2 unresolved references · 1 path omitted');
  assert.equal(await panel.locator('code').first().isVisible(),false);
  await panel.locator('summary').click();
  await see('1 changed module · 5 of 6 unchanged files scanned');
  await see(root + ' ← cart.ts:8 ← checkout.ts:12');
  assert.equal(await panel.locator('code').count(),4);
  await fits();
  await snapshot('impact-mobile');
  await upload(pair);
  await see('Compare proposals');
  assert.equal(await panel.count(),2);
  await panel.first().locator('summary').click();
  await see('1 changed module · 1 of 1 unchanged file scanned');
  assert.equal(await panel.first().locator('code').count(),0);
  await panel.last().locator('summary').click();
  await see(root + ' ← cart.ts:8');
  await see('LOGIC001 · line 5');
  await fits();
  await page.setViewportSize({width:1280,height:840});
  await snapshot('impact');

  for (const change of [
    g => { g.extra = 'sensitive-content'; },
    g => { g.roots.push(root); },
    g => { g.roots[0] = 'missing.ts'; },
    g => { g.eligible = 4; },
    g => { g.scanned = 4; },
    g => { g.unresolved = 4097; },
    g => { g.limited = false; },
    g => { g.omitted = -1; },
    g => { g.traces[0] = []; },
    g => { g.traces[0][0].file = 'other.ts'; },
    g => { g.traces[0][0].line = 1; },
    g => { g.traces[0][1].line = 0; },
    g => { g.traces[0][1].file = '../sensitive-content.ts'; },
    g => { g.traces[0][1].file = '<img src="sensitive-content">.ts'; },
    g => { g.traces[1][1].line++; },
    g => { g.traces[1][2].file = root; },
    g => { g.traces[2][3].file = 'cart.ts'; },
    g => { g.traces[3].push({file:'last.ts',line:1}); },
    g => {
      g.scanned = g.eligible = 42;
      g.traces = Array.from({length:41},(_,i) => [{file:root},{file:i+'.ts',line:1}]);
    },
  ]) {
    const report = JSON.parse(JSON.stringify(pair));
    change(report.right.impact);
    await invalid(report);
  }
  pair.left.impact.limited = true;
  await invalid(pair.left);
  pair.left.impact.limited = false;
  pair.left.status = 'incomplete';
  pair.left.unscanned = 1;
  await invalid(pair.left);
  pair.left.impact.limited = true;
  await upload(pair.left);
  await see('Partial import graph · 1 changed file outside this review');
}

async function main() {
  const strict = process.env.AMPLIFY_HEADERS === '1';
  if (strict) {
    const target = new URL(url);
    assert(target.protocol === 'https:' ||
      (target.protocol === 'http:' && ['127.0.0.1','[::1]'].includes(target.hostname)),
      'Set AMPLIFY_URL to a trusted HTTPS preview or a loopback test server');
  }
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM || undefined});
  try {
    const page = await browser.newPage({viewport:{width:1280,height:840},serviceWorkers:'block'});
    page.setDefaultTimeout(4000);
    const errors = [];
    const assets = [url,new URL('app.css',url).href,new URL('app.js',url).href];
    const resources = new Set(assets);
    const responses = new Map();
    page.on('response',response => {
      if (assets.includes(response.url())) responses.set(response.url(),response);
    });
    await page.route('**/*',route => {
      const request = route.request();
      if (request.method() === 'GET' && resources.delete(request.url())) return route.continue();
      errors.push('Unexpected request');
      return route.abort();
    });
    page.on('pageerror',err => errors.push(err.message));
    page.on('console',msg => { if (msg.type() === 'error') errors.push(msg.text()); });
    const button = name => page.getByRole('button',{name,exact:true}).click();
    const see = text => page.getByText(text,{exact:true}).first().waitFor();
    const upload = value => page.setInputFiles('#file',{
      name:'private-file.json',mimeType:'application/json',
      buffer:Buffer.from(typeof value === 'string' ? value : JSON.stringify(value)),
    });
    const snapshot = async name => {
      if (process.env.AMPLIFY_SCREENSHOTS) await page.screenshot({
        path:path.join(process.env.AMPLIFY_SCREENSHOTS,name+'.png'),fullPage:true,
      });
    };
    const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.goto(url);
    for (const [index,name] of ['index.html','app.css','app.js'].entries()) {
      const response = responses.get(assets[index]);
      assert(response && response.ok(),name + ' did not load');
      const original = fs.readFileSync(path.join(root,'examples/amplify/app',name));
      assert(original.equals(await response.body()),name + ' differs from the checkout');
      if (strict) checkHeaders(response.headers());
    }
    await see('Free shipping at €50');
    await see('LOGIC001 · line 5');
    await see('Predicted results for €49.99 (case 2), €50 (case 3) and €50.01 (case 4).');
    assert.deepEqual(await page.evaluate(() => example),sample());
    const table = page.getByRole('table',{name:/Predicted results/});
    const cells = () => table.locator('tbody tr').evaluateAll(rows =>
      rows.map(row => Array.from(row.cells,cell => cell.textContent)));
    assert.deepEqual(await cells(),[['2','Match','Match'],['3','Mismatch','Match'],['4','Match','Match']]);
    await fits();
    await snapshot('review');
    await checkScreenshots(page,button,see,snapshot,fits);
    await page.setViewportSize({width:350,height:775});
    await fits();
    await snapshot('mobile');
    await button('Clear');
    await see('Open a comparison');
    assert.equal(await page.locator('#examples').textContent(),'');
    await button('Open example');
    await see('Example report');
    const [chooser] = await Promise.all([page.waitForEvent('filechooser'),button('Open report')]);
    await chooser.setFiles(path.join(root,'examples/console/shipping.json'));
    await see('Compare proposals');
    await see('Predicted results for cases in the base revision of anti-slop.contracts.json.');
    await see('A comparison now excludes equality.');
    await page.fill('#search','missing');
    await see('No matches. Change the search or filter.');
    await page.fill('#search','logic001');
    await see('LOGIC001 · line 5');
    await page.selectOption('#filter','limited');
    await see('No matches. Change the search or filter.');
    await page.selectOption('#filter','different');
    await page.locator('article').getByText('Different results').waitFor();

    const single = sample().left;
    await page.evaluate(report => {
      const transfer = new DataTransfer();
      transfer.items.add(new File([JSON.stringify(report)],'review.json',{type:'application/json'}));
      window.dispatchEvent(new DragEvent('drop',{dataTransfer:transfer}));
    },single);
    await see('Review changes');
    assert.deepEqual(await cells(),[['2','Match'],['3','Mismatch'],['4','Match']]);
    assert.equal(await page.locator('.pane').count(),1);
    assert.equal(await page.inputValue('#search'),'');
    assert.equal(await page.inputValue('#file'),'');
    const plus = sample().right.files[0];
    plus.file = 'app/' + 'a'.repeat(480) + '.ts';
    single.files.push(plus);
    single.context.examples += plus.examples_checked;
    await upload(single);
    await see('2 of 2');
    await button('Next file');
    await see('No findings reported');
    await fits();
    await button('Previous file');
    await see('LOGIC001 · line 5');
    await page.selectOption('#filter','findings');
    await see('1 of 2');
    await button('Clear');
    assert(!/shipping\.ts|LOGIC001|private-file/.test(await page.locator('body').textContent()));

    const incomplete = sample();
    incomplete.right = {base:incomplete.base,head:incomplete.right.head,limited:true,
      status:'incomplete',files:[],error:'Revision unavailable.'};
    incomplete.paths.unknown = incomplete.paths.shared_different.splice(0);
    incomplete.status = 'incomplete';
    incomplete.limited = true;
    await upload(incomplete);
    await see('Coverage gaps · Verify these changes manually');
    await see('Only reviewed paths are shown. Some differences may be missing.');
    await see('1 path with unknown overlap');
    await see('No result available for this path.');
    await see('LOGIC001 · line 5');
    assert.deepEqual((await cells())[1],['3','Mismatch','Not checked']);
    await fits();
    await snapshot('incomplete');
    const paged = sample();
    paged.status = paged.left.status = 'incomplete';
    paged.limited = true;
    paged.page = {number:2,count:2,size:1,total:513};
    paged.left.unscanned = 512;
    paged.left.context.base_examples = [{case:64,result:'unknown'},{case:3,result:'mismatch'}];
    paged.left.context.error = 'Could not read one target.';
    await page.setViewportSize({width:320,height:700});
    await upload(paged);
    await see('Check calls across pages using the same commit IDs.');
    assert.match(await page.locator('#revision').innerText(),/Page 2 of 2/);
    assert.deepEqual(await cells(),[['2','Not checked','Match'],['3','Mismatch','Match'],
      ['4','Not checked','Match'],['64','Unknown','Not checked']]);
    await fits();
    await snapshot('paginated');
    const old = sample().left;
    delete old.context.base_examples;
    await upload(old);
    await see('Review changes');
    assert.equal(await page.locator('#examples').textContent(),'');
    assert(!/Page/.test(await page.locator('#revision').innerText()));
    delete old.files[0].findings[0].case;
    await upload(old);
    await see('LOGIC001 · line 5');
    const changed = sample().left;
    changed.files[0].findings[0].problem = 'Proposed example 3 returns the opposite Boolean result.';
    changed.files[0].examples_checked = changed.context.examples = 4;
    changed.context.base_examples[1].result = 'match';
    await upload(changed);
    await see('Proposed example 3 returns the opposite Boolean result.');
    assert.deepEqual((await cells())[1],['3','Match']);
    const many = sample().right;
    many.context.examples = many.files[0].examples_checked = 64;
    many.context.base_examples = Array.from({length:64},(_,i) => ({case:i+1,result:'match'}));
    many.page = {number:1,count:1,size:1,total:1};
    await upload(many);
    await page.getByText('Base examples · 64',{exact:true}).click();
    assert.equal((await cells()).length,64);
    await fits();
    const limited = sample().right;
    limited.limited = limited.context.limited = true;
    limited.status = 'limited';
    limited.context.eligible = 1;
    await upload(limited);
    await see('limited caller context');
    const sections = sample().left;
    const item = sections.files[0];
    const finding = item.findings[0];
    finding.definition = {file:'shipping.ts',line:9,column:2};
    finding.scope = 'changed';
    item.change.hunks = 2;
    item.change.added = 2;
    item.change.removed = 2;
    item.change.sections = [5,19].map(line => ({
      old_start:line,new_start:line,added:1,removed:1,line,
      summary:item.change.summary,check:item.change.check,
    }));
    sections.context.unparsed = ['test_delivery.py'];
    sections.context.sampled = false;
    sections.limited = sections.context.limited = item.calls_limited = true;
    await upload(sections);
    await see('definition · shipping.ts · line 9');
    await see('Some calls or duplicates were outside the review.');
    await page.getByText('2 diff sections',{exact:true}).click();
    await see('−19 +19');
    const busy = sample().left;
    busy.finding_count = 51;
    busy.files[0].findings = Array.from({length:51},(_,index) => ({
      ...busy.files[0].findings[0],line:index + 1,
    }));
    busy.files[0].findings[50].rule = 'F821';
    await upload(busy);
    const range = page.getByLabel('Finding range',{exact:true});
    await range.waitFor();
    assert.equal(await page.locator('.evidence.bad').count(),50);
    await range.selectOption({label:'51–51 of 51'});
    await see('F821 · line 51');
    await range.selectOption({index:0});
    await page.fill('#search','f821');
    await see('F821 · line 51');
    assert.equal(await page.locator('.evidence.bad').count(),1);
    await fits();
    const binary = sample().right;
    binary.context.examples = 0;
    delete binary.context.base_examples;
    binary.status = 'incomplete';
    binary.limited = true;
    binary.incomplete_count = 1;
    binary.unscanned = 4;
    binary.files = [{
      file:'logo.png',tool:'binary metadata',status:'incomplete',findings:[],
      reason:'Only size and SHA-256 checked.',next_step:'Open this file with its native viewer.',
      bytes_read:1024,level:'binary',read_complete:true,sha256:'a'.repeat(64),
      change:{status:'added',summary:'Added a file.',check:'Inspect the new image.'},
    }];
    await upload(binary);
    await see('Only binary metadata checked.');
    await see('Open this file with its native viewer.');
    assert.match(await page.locator('#gaps').innerText(),/4 files not scanned/);
    const twins = sample();
    twins.right = twins.left;
    twins.paths.shared_same = twins.paths.shared_different.splice(0);
    twins.identical_heads = true;
    await upload(twins);
    await see('Identical revisions. Showing the review once.');

    const invalid = async value => {
      await upload(value);
      await page.waitForSelector('#error:visible');
      assert.equal(await page.locator('.pane').count(),0);
      assert.equal(await page.locator('#examples').textContent(),'');
      assert.equal(await page.locator('#heads').textContent(),'');
      assert(!/private-file|sensitive-content/.test(await page.locator('body').textContent()));
    };
    await checkImpact(page,upload,see,fits,snapshot,invalid);
    for (const problem of ['Proposed example 2 returns too much.', 'Business example 3 returns too much.']) {
      changed.files[0].findings[0].problem = problem;
      await invalid(changed);
    }
    changed.files[0].findings[0].case = 65;
    changed.files[0].findings[0].problem = 'Proposed example 65 returns too much.';
    await invalid(changed);
    for (const change of [
      r => { r.left.base = 'c'.repeat(40); },
      r => { r.left.files[0].findings[0].problem = 'Base example 2 returns too much.'; },
      r => { r.left.files[0].findings[0].problem = 'Base example 30 returns too much.'; },
      r => { r.right.context.base_examples[1].case = 2; },
      r => { r.right.context.base_examples[1].case = 65; },
      r => { r.right.context.base_examples[1].case = 0; },
      r => { r.right.context.base_examples[1].result = 'sensitive-content'; },
      r => { r.right.context.base_examples[1].result = 'mismatch'; },
      r => { r.left.context.base_examples[1].result = 'match'; },
      r => { r.right.context.base_examples[1].result = 'unknown'; },
      r => { r.right.context.base_examples.push({case:1,result:'match'}); },
      r => { r.right.context.base_examples[1].args = [1]; },
      r => { r.page = {number:1,count:2,size:1,total:513}; },
      r => { r.page = {number:2,count:2,size:1,total:513}; },
      r => { r.page = {number:1,count:1,size:2,total:2}; },
      r => { r.left.page = {number:1,count:1,size:1,total:1}; },
      r => { r.left.finding_count = 0; },
      r => { r.status = 'passed'; },
      r => { r.right.context.eligible = 15; },
      r => { r.right.files[0].file = '../sensitive-content'; },
      r => { r.left.files[0].change.check = 'x'.repeat(241); },
      r => { r.left.files[0].findings[0].problem = '<img src="sensitive-content">'; },
      r => { r.right.head = 'x'.repeat(4096); },
      r => { r.paths.shared_same.push(r.paths.shared_different[0]); },
      r => { r.extra = 'sensitive-content'; },
      r => { r.left.files[0].tool = 'asi_' + 'a'.repeat(43); },
    ]) {
      const data = sample();
      change(data);
      await invalid(data);
    }
    await invalid('bad JSON');
    await invalid(fixture.replace('{','{"base":"sensitive-content",'));
    await invalid(fixture + ' '.repeat(2 * 1024 * 1024));
    for (const resource of assets) resources.add(resource);
    await page.reload();
    await see('Free shipping at €50');
    assert(await page.evaluate(() => !localStorage.length && !sessionStorage.length));
    assert.deepEqual(errors,[]);
    console.log('Static review browser checks passed.');
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
