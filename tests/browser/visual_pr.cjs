// SPDX-License-Identifier: Apache-2.0
// Render HTML blobs without checking out or running the proposed revision.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const {compare,incomplete,launch,requireCheck,layout,formatShare} = require('./visual_compare.cjs');

const viewports = {desktop:{width:1280,height:900},mobile:{width:390,height:844}};
const validSha = sha => /^[0-9a-f]{40}$/.test(sha);

function checkedPages(pages) {
  requireCheck(Array.isArray(pages) && pages.length >= 1 && pages.length <= 8 &&
    new Set(pages).size === pages.length && pages.every(file => typeof file === 'string' &&
    /^docs\/(?:[a-z][a-z0-9-]{0,39}\/)?index\.html$/.test(file)),
    'List one to eight distinct static index pages under docs.');
  return pages;
}

function readPage(sha,file) {
  requireCheck(validSha(sha),'Use full Git commit IDs.');
  const git = (...args) => execFileSync('git',['--no-replace-objects','--no-lazy-fetch',...args],{
    stdio:['ignore','pipe','pipe'],timeout:10000,maxBuffer:2 * 1024 * 1024,
  });
  requireCheck(git('cat-file','-t',sha).toString().trim() === 'commit','Choose a Git commit.');
  const entry = git('ls-tree','-l',sha,'--',file).toString('utf8');
  const match = /^100(?:644|755) blob ([a-f0-9]{40}) +([0-9]+)\t/.exec(entry);
  requireCheck(match && Number(match[2]) > 0 && Number(match[2]) <= 2 * 1024 * 1024,
    'Each revision needs a regular nonempty HTML file up to 2 MiB.');
  return git('cat-file','blob',match[1]);
}

async function capture(browser,html,viewport) {
  const page = await browser.newPage({viewport,javaScriptEnabled:false,serviceWorkers:'block',offline:true,
    deviceScaleFactor:1,reducedMotion:'reduce',colorScheme:'light',locale:'en-US',timezoneId:'UTC'});
  const url = 'https://visual.invalid/';
  const policy = "sandbox; default-src 'none'; script-src 'none'; style-src 'unsafe-inline'; " +
    "img-src data:; connect-src 'none'; base-uri 'none'; frame-src 'none'; form-action 'none'";
  try {
    page.setDefaultTimeout(10000);
    let served = false;
    await page.route('**/*',route => {
      const request = route.request();
      if (served || request.url() !== url || !request.isNavigationRequest()) return route.abort();
      served = true;
      return route.fulfill({contentType:'text/html; charset=utf-8',body:html,
        headers:{'Content-Security-Policy':policy,'X-DNS-Prefetch-Control':'off'}});
    });
    await page.goto(url);
    const png = await page.screenshot({animations:'disabled',type:'png'});
    requireCheck(served && page.url() === url,'The static page navigated away.');
    return png;
  } finally {
    await page.close();
  }
}

function overview(report) {
  const tiles = report.results.map(row => {
    const title = row.file + ' · ' + row.viewport;
    return `<figure><figcaption><a href="${row.folder}/index.html">${title}</a></figcaption>
<p>${row.changed_pixels.toLocaleString('en-US')} changed pixels · ${formatShare(row.changed_percent)}</p>
<a href="${row.folder}/index.html"><img class="tile" alt="Inspect ${title}" src="${row.folder}/diff.png"></a></figure>`;
  });
  return layout(`<p>Anti-Slop · Review · ${report.base.slice(0,8)} → ${report.head.slice(0,8)}</p>
<h1>Static screenshot comparison</h1>
<p><b>Red marks changed pixels.</b> Select a preview to compare the two captures.</p>
<p>Chrome rendered the first viewport with scripts and external resources disabled. <a href="report.json">JSON report</a></p>
<div>${tiles.join('')}</div>`);
}

function summary(report) {
  const rows = report.results.map(row => {
    const box = row.bounds;
    const region = box ? `(${box.x}, ${box.y}) · ${box.width} × ${box.height}` : '—';
    return `| ${row.file} | ${row.viewport} | ${row.changed_pixels} | ${formatShare(row.changed_percent)} | ${region} |`;
  });
  return [
    '## Static screenshot comparison','',
    `Base \`${report.base}\` · Head \`${report.head}\``,'',
    '| Page | Viewport | Changed pixels | Share | Region in px |',
    '| --- | --- | ---: | ---: | --- |',...rows,'',
    'Download the visual artifact and open index.html to inspect the screenshots and changed pixels.',
    'Chrome rendered the first viewport with scripts and external resources disabled. Changes need manual review.','',
  ].join('\n');
}

async function run(base,head,output) {
  requireCheck(validSha(base) && validSha(head) && output,'Pass the base SHA, head SHA and new output directory.');
  const pages = checkedPages(JSON.parse(fs.readFileSync(path.join(__dirname,'visual_pages.json'),'utf8')));
  fs.mkdirSync(output,{mode:0o700});
  const browser = await launch();
  const results = [];
  try {
    for (const [index,file] of pages.entries()) {
      const original = readPage(base,file), proposed = readPage(head,file);
      for (const [viewport,size] of Object.entries(viewports)) {
        const folder = `page-${index + 1}-${viewport}`;
        const before = await capture(browser,original,size);
        const after = await capture(browser,proposed,size);
        const result = await compare(browser,before,after,path.join(output,folder));
        results.push({file,viewport,folder,...result});
      }
    }
  } finally {
    await browser.close();
  }
  const status = results.some(row => row.status === 'changed') ? 'changed' : 'passed';
  const report = {version:1,status,base,head,results};
  fs.writeFileSync(path.join(output,'report.json'),JSON.stringify(report,null,2) + '\n',{flag:'wx'});
  fs.writeFileSync(path.join(output,'index.html'),overview(report),{flag:'wx'});
  fs.writeFileSync(path.join(output,'summary.md'),summary(report),{flag:'wx'});
  return report;
}

if (require.main === module) {
  run(...process.argv.slice(2)).catch(incomplete).then(report => {
    console.log(JSON.stringify(report));
    process.exitCode = {passed:0,changed:1,incomplete:2}[report.status];
  });
}
module.exports = {capture,checkedPages,readPage,run};
