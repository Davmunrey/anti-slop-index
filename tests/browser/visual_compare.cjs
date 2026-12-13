// SPDX-License-Identifier: Apache-2.0
// Local PNG comparison. Use the same Chrome and playwright-core as the browser checks.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {parseArgs} = require('node:util');

const usage = 'Run node tests/browser/visual_compare.cjs before.png after.png --out DIR [--max-changed-pixels N]';
class ComparisonError extends Error {}

function requireCheck(ok,message) {
  if (!ok) throw new ComparisonError(message);
}

function incomplete(error) {
  if (error.code?.startsWith('ERR_PARSE_ARGS_')) return {version:1,status:'incomplete',error:usage};
  if (error.code === 'EEXIST') return {version:1,status:'incomplete',error:'Use a new output directory.'};
  return {version:1,status:'incomplete',error:error instanceof ComparisonError ?
    error.message : 'Check Chrome, Playwright Core, the input files and the output directory.'};
}

function readPng(file) {
  const stat = fs.lstatSync(file);
  requireCheck(stat.isFile() && stat.size <= 8 * 1024 * 1024,'Choose a regular PNG file up to 8 MiB.');
  return fs.readFileSync(file);
}

function dimensions(data) {
  requireCheck(data.length >= 33 && data.length <= 8 * 1024 * 1024 &&
    data.subarray(0,16).toString('hex') === '89504e470d0a1a0a0000000d49484452',
    'Expected a PNG up to 8 MiB.');
  const width = data.readUInt32BE(16), height = data.readUInt32BE(20);
  requireCheck(width && height && width <= 4096 && height <= 4096 && width * height <= 4000000,
    'Limit each image to 4 million pixels and 4096 pixels per side.');
  for (let offset = 8; offset + 12 <= data.length; offset += data.readUInt32BE(offset) + 12) {
    requireCheck(data.toString('latin1',offset + 4,offset + 8) !== 'acTL','Choose still PNG files.');
  }
  return {width,height};
}

async function launch() {
  const {chromium} = require('playwright-core');
  return chromium.launch({executablePath:process.env.CHROMIUM || undefined,chromiumSandbox:true});
}

// Runs only in a fresh blank page, separate from the pages under review.
async function measure({images,width,height}) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext('2d',{willReadFrequently:true});
  const encode = () => canvas.toDataURL('image/png').split(',')[1];
  const frames = [], files = [];
  for (const encoded of images) {
    const bytes = Uint8Array.from(atob(encoded),letter => letter.charCodeAt(0));
    const bitmap = await createImageBitmap(new Blob([bytes],{type:'image/png'}));
    try {
      if (bitmap.width !== width || bitmap.height !== height) throw new Error('Invalid dimensions');
      context.clearRect(0,0,width,height);
      context.drawImage(bitmap,0,0);
      frames.push(context.getImageData(0,0,width,height));
      // Re-encode both inputs. Never ship filenames, ancillary chunks or trailing data.
      files.push(encode());
    } finally {
      bitmap.close();
    }
  }
  const [left,right] = frames.map(image => new Uint32Array(image.data.buffer));
  const map = frames[0];
  let changed = 0, minX = width, minY = height, maxX = -1, maxY = -1;
  for (let i = 0; i < left.length; i++) {
    const pos = i * 4;
    if (left[i] === right[i]) {
      const pale = 255 - (255 - map.data[pos + 1]) * map.data[pos + 3] / 1020;
      map.data[pos] = map.data[pos + 1] = map.data[pos + 2] = pale;
    } else {
      const x = i % width, y = Math.floor(i / width);
      minX = Math.min(minX,x);
      minY = Math.min(minY,y);
      maxX = Math.max(maxX,x);
      maxY = Math.max(maxY,y);
      changed++;
      map.data[pos] = 215;
      map.data[pos + 1] = 33;
      map.data[pos + 2] = 82;
    }
    map.data[pos + 3] = 255;
  }
  context.putImageData(map,0,0);
  files.push(encode());
  const bounds = changed ? {x:minX,y:minY,width:maxX - minX + 1,height:maxY - minY + 1} : null;
  return {files,changed,bounds};
}

function formatShare(value) {
  if (value > 0 && value < 0.01) return 'below 0.01%';
  if (value > 99.99 && value < 100) return 'above 99.99%';
  return Number(value.toFixed(2)) + '%';
}

function layout(content) {
  return `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Screenshot comparison</title>
<style>
*{box-sizing:border-box}body{overflow-wrap:anywhere;max-width:1280px;margin:auto;padding:3vw;background:#f6f7f9;color:#16181d;font:16px/1.5 system-ui}
h1{font-size:clamp(25px,4vw,46px);margin:0;letter-spacing:-.04em}p{margin:.5rem 0}
div{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr));gap:20px}
figure{margin:20px 0 0;background:white;border-radius:12px;border:1px solid #dce0e6;padding:14px}
img{display:block;max-width:100%;margin:auto;border:1px solid #dce0e6}figcaption{font-weight:650;margin-bottom:12px}
a:focus-visible{outline:3px solid #284eac}.tile{height:260px;object-fit:contain}
b{color:#ae2046}a{color:#284eac}
</style></head>
<body><main>${content}</main></body></html>\n`;
}

function reportHtml(report) {
  const box = report.bounds;
  const region = box ? `Region at (${box.x}, ${box.y}) · ${box.width} × ${box.height} px` : 'Identical pixels';
  const picture = (name,label) => `<figure><figcaption>${label}</figcaption>
<a href="${name}.png"><img alt="${label} at full resolution" src="${name}.png"></a></figure>`;
  return layout(`<p>Anti-Slop · Screenshot comparison · ${report.width} × ${report.height} px</p>
<h1>${report.changed_pixels.toLocaleString('en-US')} of ${report.total_pixels.toLocaleString('en-US')} pixels changed · ${formatShare(report.changed_percent)}</h1>
<p>${region}. Limit ${report.max_changed_pixels} px · <strong>${report.status}</strong> · <a href="report.json">JSON report</a></p>
<p><b>Red marks changed pixels.</b> Select a picture to open it at full size. Check changes in fonts and content before treating them as defects.</p>
<div>${picture('before','Before')}${picture('after','After')}</div>${picture('diff','Pixel changes')}
`);
}

async function compare(browser,before,after,output,maximum = 0) {
  requireCheck(Number.isSafeInteger(maximum) && maximum >= 0,'Use a nonnegative pixel limit.');
  const {width,height} = dimensions(before);
  const other = dimensions(after);
  requireCheck(width === other.width && height === other.height,'Screenshot dimensions differ.');
  const page = await browser.newPage({offline:true,serviceWorkers:'block'});
  try {
    const images = [before,after].map(data => data.toString('base64'));
    const {files,changed,bounds} = await page.evaluate(measure,{images,width,height});
    const total = width * height;
    const report = {version:1,status:changed > maximum ? 'changed' : 'passed',width,height,total_pixels:total,
      changed_pixels:changed,changed_percent:Number((100 * changed / total).toFixed(6)),
      max_changed_pixels:maximum,bounds};
    fs.mkdirSync(output,{mode:0o700});
    const save = (name,data) => fs.writeFileSync(path.join(output,name),data,{flag:'wx'});
    ['before','after','diff'].forEach((name,index) => save(name + '.png',Buffer.from(files[index],'base64')));
    save('index.html',reportHtml(report));
    save('report.json',JSON.stringify(report,null,2) + '\n');
    return report;
  } finally {
    await page.close();
  }
}

async function main(args) {
  let browser;
  try {
    const {positionals,values} = parseArgs({args,allowPositionals:true,options:{
      out:{type:'string'},'max-changed-pixels':{type:'string',default:'0'},
    }});
    requireCheck(positionals.length === 2 && values.out && /^\d+$/.test(values['max-changed-pixels']),
      usage);
    const [before,after] = positionals.map(readPng);
    browser = await launch();
    return await compare(browser,before,after,values.out,Number(values['max-changed-pixels']));
  } finally {
    if (browser) await browser.close();
  }
}

if (require.main === module) {
  main(process.argv.slice(2)).catch(incomplete).then(report => {
    console.log(JSON.stringify(report));
    process.exitCode = {passed:0,changed:1,incomplete:2}[report.status];
  });
}
module.exports = {compare,launch,incomplete,requireCheck,layout,formatShare};
