// SPDX-License-Identifier: Apache-2.0
// Local Chromium only. Run CHROMIUM=/path/to/chromium node tests/viewer_stress.cjs
// with playwright-core available. Timings include Playwright and a browser frame.
'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const {performance} = require('node:perf_hooks');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright-core');

const app = pathToFileURL(path.resolve(__dirname,'../examples/amplify/app/index.html')).href;
const maxBytes = 2 * 1024 * 1024;
const base = '1'.repeat(40);

// The first 128 files overlap. The other paths exercise one-sided results.
// Each proposal reaches both limits: 512 files and 4096 findings.
function proposal(id,dense = false) {
  const files = Array.from({length:512},(_,index) => {
    const folder = index < 128 ? 'shared' : id;
    const stem = 'src/' + folder + '/module-' + String(index).padStart(4,'0');
    if (index >= 480) {
      return {file:stem + '.txt',tool:'text',level:'text',status:'passed',findings:[],
        change:{status:'modified',summary:'Changed a file.',check:'Compare both revisions.'}};
    }
    const count = dense ? (index === 0 ? 4096 : 0) : (index < 256 ? 16 : 0);
    const findings = Array.from({length:count},(_,line) => ({
      rule:'F401',name:'unused-import',line:line + 1,column:1,
      problem:'An import is unused.',fix:'Remove the unused import.',
      reference:'https://docs.astral.sh/ruff/rules/unused-import/',
    }));
    return {file:stem + '.py',tool:'ruff',status:findings.length ? 'findings' : 'passed',findings,
      change:{status:'modified',summary:'Changed a source file.',check:'Test normal and failing inputs.'}};
  });
  return {base,head:id.repeat(40),status:'findings',limited:true,files,
    context:{read:0,eligible:0,calls:0,assertions:0,examples:0,removed_examples:0,limited:false},
    finding_count:4096,removed:0,unscanned:0,incomplete_count:0};
}

function fixtures(dense) {
  const left = proposal('a',dense), right = proposal('b',dense);
  const names = side => side.files.map(f => f.file);
  const paths = {shared_different:names(left).slice(0,128),shared_same:[],unknown:[],
    left_only:names(left).slice(128),right_only:names(right).slice(128)};
  const report = {base,left,right,paths,status:'findings',limited:true,identical_heads:false};
  const json = Buffer.from(JSON.stringify(report));
  assert(json.length <= maxBytes && json.length > 0.8 * maxBytes);
  // JSON permits trailing whitespace. Add exactly one more byte for the rejection case.
  const full = Buffer.alloc(maxBytes,32);
  json.copy(full);
  const over = Buffer.concat([full,Buffer.from(' ')]);
  const wrongCount = Buffer.from(JSON.stringify({...report,right:{...right,finding_count:4095}}));
  const tooManyFiles = Buffer.from(JSON.stringify({...left,files:[...left.files,
    {...left.files[511],file:'extra.txt'}]}));
  const extraFinding = proposal('b');
  extraFinding.files[1].findings.push({...extraFinding.files[1].findings[0],line:17});
  extraFinding.finding_count++;
  const invalid = dense ? [over] : [over,json.subarray(0,json.length - 1),wrongCount,tooManyFiles,
    Buffer.from(JSON.stringify(extraFinding))];
  for (const input of invalid.slice(1)) assert(input.length <= maxBytes);
  return {full,invalid,bytesBeforePadding:json.length};
}

function metrics(samples) {
  const sorted = [...samples].sort((a,b) => a - b);
  const percentile = n => Number(sorted[Math.ceil(sorted.length * n) - 1].toFixed(1));
  return {runs:sorted.length,p50:percentile(0.5),p95:percentile(0.95),max:percentile(1)};
}

async function exercise(browser,dense) {
  const {full,invalid,bytesBeforePadding} = fixtures(dense);
  const context = await browser.newContext({offline:true,serviceWorkers:'block'});
  try {
    const allowed = new Set([app,new URL('app.css',app).href,new URL('app.js',app).href]);
    const errors = [];
    await context.route('**/*',route => {
      const request = route.request();
      if (request.method() === 'GET' && allowed.delete(request.url())) return route.continue();
      errors.push('Unexpected request');
      return route.abort();
    });
    const page = await context.newPage();
    page.setDefaultTimeout(10000);
    page.on('pageerror',err => errors.push(err.message));
    page.on('console',message => { if (message.type() === 'error') errors.push(message.text()); });
    page.on('websocket',() => errors.push('Unexpected socket'));
    const session = await context.newCDPSession(page);
    const heap = async () => {
      await session.send('HeapProfiler.collectGarbage');
      return (await session.send('Runtime.getHeapUsage')).usedSize;
    };
    const storage = async () => {
      const counts = await page.evaluate(async () => [
        localStorage.length,sessionStorage.length,(await indexedDB.databases()).length,
        'caches' in window ? (await caches.keys()).length : 0,
      ]);
      assert.deepEqual(counts,[0,0,0,0]);
      assert.equal((await context.cookies()).length,0);
    };
    await page.goto(app);
    await page.click('#clear');
    const timings = {import:[],search:[],filter:[],clear:[],reject:[]};
    const nodes = async () => page.evaluate(() => document.getElementsByTagName('*').length);
    const empty = await nodes();
    const afterClear = [];
    let loaded = 0;
    async function timed(kind,action) {
      const start = performance.now();
      await action();
      const fits = await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() =>
        resolve(document.documentElement.scrollWidth <= innerWidth))));
      timings[kind].push(performance.now() - start);
      assert(fits,'Horizontal overflow during ' + kind);
    }
    async function upload(buffer,valid) {
      await timed(valid ? 'import' : 'reject',async () => {
        await page.setInputFiles('#file',{name:'comparison.json',mimeType:'application/json',buffer});
        await page.waitForFunction(() => !document.getElementById('review').hidden ||
          !document.getElementById('error').hidden);
      });
      assert.equal(await page.isVisible('#error'),!valid);
      assert.equal(await page.isVisible('#review'),valid);
      assert.equal(await page.inputValue('#file'),'');
    }
    const cleaned = async () => {
      assert.equal(await nodes(),empty,'Report elements retained after clearing');
      assert(!/module-|F401|comparison\.json/.test(await page.locator('body').textContent()));
      assert.equal(await page.inputValue('#search'),'');
      assert.equal(await page.inputValue('#filter'),'all');
      await storage();
    };
    const matches = async count => {
      assert.equal(await page.textContent('#count'),count + ' of 896');
      assert.equal(await page.locator('#paths option').count(),count);
    };
    const withFindings = dense ? 1 : 384;
    await storage();
    for (const width of [1280,320]) {
      await page.setViewportSize({width,height:760});
      for (const bad of invalid) {
        await upload(bad,false);
        await cleaned();
        await upload(full,true);
        await matches(896);
        assert.equal(await page.locator('.head').count(),2);
        assert.equal(await page.locator('.evidence.bad').count(),dense ? 100 : 32);
        assert(await page.isVisible('#gaps'));
        const total = await nodes();
        loaded ||= total;
        assert.equal(total,loaded,'DOM size grew between imports');
        if (dense) {
          const left = page.getByLabel('Finding range for proposal A');
          const right = page.getByLabel('Finding range for proposal B');
          await left.selectOption({label:'4051–4096 of 4096'});
          assert.equal(await page.locator('.evidence.bad').count(),96);
          assert.equal(await right.inputValue(),'1–50 of 4096');
          await right.selectOption({index:81});
          assert.equal(await page.locator('.evidence.bad').count(),92);
          assert.equal(await page.getByText('F401 · line 4096',{exact:true}).count(),2);
        }
        for (const [query,count] of [['F401',withFindings],['src/b/module-0511',1],['no-match',0],['',896]]) {
          await timed('search',() => page.fill('#search',query));
          await matches(count);
        }
        for (const [filter,count] of [['limited',64],['different',128],['only',768],['findings',withFindings],['all',896]]) {
          await timed('filter',() => page.selectOption('#filter',filter));
          await matches(count);
        }
        await page.selectOption('#paths',{label:'src/b/module-0511.txt'});
        assert.match(await page.textContent('#detail'),/src\/b\/module-0511\.txt/);
        await timed('filter',() => page.selectOption('#filter','findings'));
        await timed('search',() => page.fill('#search','shared'));
        await matches(dense ? 1 : 128);
        await storage();
        await timed('clear',() => page.click('#clear'));
        await cleaned();
        afterClear.push(await heap());
      }
    }
    assert.deepEqual(errors,[]);
    const milliseconds = Object.fromEntries(Object.entries(timings).map(([k,v]) => [k,metrics(v)]));
    return {bytesBeforePadding,bytes:full.length,
      proposals:2,filesPerProposal:512,findingsPerProposal:4096,uniquePaths:896,widths:[1280,320],
      milliseconds,domElements:{loaded,cleared:empty},heapAfterClearAndGCBytes:afterClear,
      unexpectedRequests:0,storageEntries:0};
  } finally {
    await context.close();
  }
}

async function main() {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM || undefined});
  try {
    const spread = await exercise(browser,false);
    const concentrated = await exercise(browser,true);
    console.log(JSON.stringify({chromium:browser.version(),spread,concentrated},null,2));
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
