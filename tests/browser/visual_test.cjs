// SPDX-License-Identifier: Apache-2.0
// Exercise the real Chrome decoder, static HTML renderer and CLI exit codes.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const os = require('node:os');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {spawnSync,execFileSync} = require('node:child_process');
const {compare,launch} = require('./visual_compare.cjs');
const {capture,checkedPages,readPage} = require('./visual_pr.cjs');

const size = {width:10,height:8};
const blank = '<!doctype html><style>body{margin:0;background:#fff}</style><body>';
const marks = '<div style="width:1px;height:1px;background:white;box-shadow:1px 1px red,8px 6px blue"></div>';

async function checkIsolation(browser,before) {
  let requests = 0;
  const server = http.createServer((request,response) => {
    requests++;
    response.end();
  });
  await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
  try {
    const remote = 'http://127.0.0.1:' + server.address().port;
    const inert = blank + '<script>document.body.style.background="black"</script>' +
      '<img style="opacity:0" src="' + remote + '/image"><iframe hidden src="' + remote + '/frame"></iframe>';
    assert.deepEqual(await capture(browser,inert,size),before);
    assert.equal(requests,0);
  } finally {
    server.close();
  }
}

function cli(...args) {
  const script = path.join(__dirname,'visual_compare.cjs');
  const result = spawnSync(process.execPath,[script,...args],{encoding:'utf8',timeout:30000});
  assert.equal(result.stderr,'');
  assert(!result.error);
  return [result.status,JSON.parse(result.stdout)];
}

async function checkOutput(browser,folder,expected) {
  const files = fs.readdirSync(folder).sort();
  assert.deepEqual(files,['after.png','before.png','diff.png','index.html','report.json']);
  for (const name of files) {
    const bytes = fs.readFileSync(path.join(folder,name));
    assert(!bytes.includes('private-source'));
    assert(!bytes.includes('private-chunk'));
  }
  assert.deepEqual(JSON.parse(fs.readFileSync(path.join(folder,'report.json'),'utf8')),expected);
  const page = await browser.newPage({offline:true,viewport:{width:320,height:680}});
  try {
    const errors = [];
    page.on('console',message => { if (message.type() === 'error') errors.push(message.text()); });
    await page.goto(pathToFileURL(path.join(folder,'index.html')).href);
    assert.deepEqual(await page.evaluate(() => Array.from(document.images,image => image.naturalWidth)),[10,10,10]);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert.equal(await page.locator('script').count(),0);
    const marked = await page.evaluate(async encoded => {
      const bytes = Uint8Array.from(atob(encoded),letter => letter.charCodeAt(0));
      const bitmap = await createImageBitmap(new Blob([bytes],{type:'image/png'}));
      const canvas = new OffscreenCanvas(bitmap.width,bitmap.height);
      const context = canvas.getContext('2d');
      context.drawImage(bitmap,0,0);
      bitmap.close();
      const data = context.getImageData(0,0,canvas.width,canvas.height).data;
      const red = [];
      for (let i = 0; i < data.length; i += 4) {
        if (data[i] === 215 && data[i + 1] === 33 && data[i + 2] === 82) red.push(i / 4);
      }
      return red;
    },fs.readFileSync(path.join(folder,'diff.png')).toString('base64'));
    assert.deepEqual(marked,[11,68]);
    assert.deepEqual(errors,[]);
  } finally {
    await page.close();
  }
}

async function main() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(),'visual-test-'));
  const browser = await launch();
  try {
    const before = await capture(browser,blank,size);
    const after = await capture(browser,blank + marks,size);
    await checkIsolation(browser,before);
    const left = path.join(root,'private-source.png'), right = path.join(root,'after.png');
    fs.writeFileSync(left,Buffer.concat([before,Buffer.from('private-chunk')]));
    fs.writeFileSync(right,after);
    const folder = path.join(root,'visual');
    const changed = {version:1,status:'changed',width:10,height:8,total_pixels:80,
      changed_pixels:2,changed_percent:2.5,max_changed_pixels:0,bounds:{x:1,y:1,width:8,height:6}};
    assert.deepEqual(cli(left,right,'--out',folder),[1,changed]);
    await checkOutput(browser,folder,changed);
    assert.deepEqual(cli(left,right,'--out',folder + '-allowed','--max-changed-pixels','2'),
      [0,{...changed,max_changed_pixels:2,status:'passed'}]);
    const same = await compare(browser,before,before,path.join(root,'same'));
    assert.deepEqual(same,{...changed,status:'passed',changed_pixels:0,changed_percent:0,bounds:null});
    for (const args of [[left,right,'--out',folder],[left,right,'--out',folder,'--max-changed-pixels','-1'],
      [left,path.join(root,'missing.png'),'--out',folder]]) {
      const [code,message] = cli(...args);
      assert.equal(code,2);
      assert.equal(message.status,'incomplete');
      assert(!JSON.stringify(message).includes(root));
    }
    await checkOutput(browser,folder,changed);
    const small = await capture(browser,blank,{width:9,height:8});
    const invalid = path.join(root,'invalid');
    await assert.rejects(compare(browser,before,small,invalid),/dimensions differ/);
    await assert.rejects(compare(browser,before,Buffer.from('<svg></svg>'),invalid),/Expected a PNG/);
    const big = Buffer.from(before);
    big.writeUInt32BE(2001,16);
    big.writeUInt32BE(2000,20);
    await assert.rejects(compare(browser,big,big,invalid),/4 million/);
    await assert.rejects(compare(browser,Buffer.alloc(8 * 1024 * 1024 + 1),before,invalid),/8 MiB/);
    const animated = Buffer.from(before);
    animated.write('acTL',37);
    await assert.rejects(compare(browser,animated,animated,invalid),/still PNG/);
    await assert.rejects(compare(browser,before.subarray(0,33),before,invalid));
    await assert.rejects(compare(browser,before,before,invalid,3.5),/nonnegative/);
    assert(!fs.existsSync(invalid));
    const file = 'docs/index.html';
    const sha = execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim();
    assert(readPage(sha,file).toString('utf8').includes('<!doctype html>'));
    assert.throws(() => readPage(sha,'docs/missing/index.html'),/nonempty/);
    assert.throws(() => readPage('HEAD',file),/commit/);
    assert.deepEqual(checkedPages([file,'docs/skills/index.html']),[file,'docs/skills/index.html']);
    for (const pages of [[],[file,file],['../private'],['docs/../index.html'],['https://example.invalid/']]) {
      assert.throws(() => checkedPages(pages),/static index/);
    }
    console.log('Visual checks passed for pixel counts, bounds, exit codes, clean reports and static captures.');
  } finally {
    await browser.close();
    fs.rmSync(root,{recursive:true,force:true});
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
