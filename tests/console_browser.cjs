// SPDX-License-Identifier: Apache-2.0
// Test packaged assets against the real HTTP service and a fresh database.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {spawn,spawnSync,execFileSync} = require('node:child_process');
const {once} = require('node:events');
const {chromium} = require('playwright-core');
const root = fs.mkdtempSync(path.join(os.tmpdir(),'review-console-'));
const env = {...process.env, ANTI_SLOP_DB:path.join(root,'teams.sqlite3')};
const args = ['-m','scorer.console'];
const init = name => execFileSync('python3',[...args,'init',name],{env,encoding:'utf8'}).trim();
const example = 'examples/console/shipping.json';
const shippingFinding = 'LOGIC001 · line 5 · Base example 3';

function pageReports() {
  const cwd = fs.mkdtempSync(path.join(root,'repo-'));
  const options = {cwd,encoding:'utf8',env:{PATH:process.env.PATH,PYTHONPATH:process.cwd(),GIT_CONFIG_NOSYSTEM:'1',HOME:cwd}};
  const git = (...args)=>execFileSync('git',['-c','user.name=Test','-c','user.email=test@example.invalid',...args],options).trim();
  git('init','--object-format=sha1','-q');
  const commit = (...parents)=>git('commit-tree',git('write-tree'),'-m','Fixture',...parents);
  const base = commit();
  const tail = path.join(cwd,'tail.json');
  fs.writeFileSync(tail,'{}');
  git('add','tail.json');
  const b = commit('-p',base);
  for (let i=0;i<512;i++) fs.writeFileSync(path.join(cwd,'item'+i+'.json'),'{}');
  fs.writeFileSync(tail,'{');
  git('add','*.json');
  const a = commit('-p',base);
  return ['1','2'].map(number=>{
    const result = spawnSync('python3',['-c','from scorer.web import code_main; raise SystemExit(code_main())',
      'compare','--json','--base',base,'--head',a,'--against',b,'--page',number],options);
    assert.equal(result.status,2,result.stderr);
    const report = JSON.parse(result.stdout);
    assert.equal(report.page.number,Number(number));
    return report;
  });
}

async function main() {
  const keys = [init('Shop'),init('Other team')];
  const server = spawn('python3',[...args,'serve','--port','0'],{env});
  let browser;
  try {
    const [chunk] = await once(server.stderr,'data');
    const url = chunk.toString().match(/http:\/\/127\.0\.0\.1:\d+\//)[0];
    browser = await chromium.launch({executablePath:process.env.CHROMIUM || undefined});
    const p = await browser.newPage({viewport:{width:1280,height:840}});
    p.setDefaultTimeout(5000);
    const errors = [];
    p.on('pageerror',err=>errors.push(err.message));
    p.on('console',msg=>{ if (msg.type()==='error' && !msg.text().includes('401')) errors.push(msg.text()); });
    p.on('dialog',d=>d.accept());
    const click = name=>p.getByRole('button',{name,exact:true}).click();
    const label = name=>p.getByLabel(name,{exact:true});
    const see = value=>p.getByText(value,{exact:true}).first().waitFor();
    const table = p.getByRole('table',{name:'Static predictions against the base examples'});
    const cells = ()=>table.locator('tbody tr').evaluateAll(rows=>
      rows.map(row=>Array.from(row.cells,cell=>cell.textContent)));
    const shippingRows = [['2','Match','Match'],['3','Mismatch','Match'],['4','Match','Match']];
    const prepare = p.getByText('Prepare a report',{exact:true});
    const draft = p.locator('.draft pre[aria-live]');
    const checkChoices = async (hits,gaps,total) => {
      await see('Chosen proposals');
      const box = p.getByRole('heading',{name:'Chosen proposals'}).locator('..');
      const counts = await box.locator(':scope > .line strong').allTextContents();
      assert.deepEqual(counts, total ? [hits+' of '+total,gaps+' of '+total] : []);
    };
    const mobile = async () => {
      await p.setViewportSize({width:350,height:775});
      assert(await p.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
    };
    const snapshot = async name=>{
      if (process.env.CONSOLE_SCREENSHOTS) await p.screenshot({path:path.join(process.env.CONSOLE_SCREENSHOTS,name+'.png'),fullPage:true});
    };
    const login = async key=>{
      await p.fill('#token',key);
      await click('Open console');
    };
    const clear = async()=>{
      await click('Switch team');
      await p.waitForSelector('#token');
    };
    await p.goto(url);
    await login('invalid');
    await p.waitForSelector('#error:visible');
    await login(keys[0]);
    await see('No reports yet');
    const upload = async file=>{
      await click('Import report');
      await label('Repository').fill('store/checkout');
      await label('Review label').fill('Review €50');
      await p.setInputFiles('input[type=file]',file);
      await click('Import JSON');
    };
    await upload(example);
    await see('Report imported.');
    await see(shippingFinding);
    assert.deepEqual(await cells(),shippingRows);
    assert.deepEqual(await table.getByRole('columnheader').allInnerTexts(),['Case','Proposal A','Proposal B']);
    assert.deepEqual(await table.getByRole('rowheader').allInnerTexts(),['2','3','4']);
    const requests = [];
    const record = request=>requests.push(request.url());
    p.on('request',record);
    await prepare.focus();
    await p.keyboard.press('Enter');
    await see('slop-code cases --replay pair.json --report');
    assert.equal(await draft.innerText(),'Base example 3\nProposal A · Mismatch (LOGIC001)\nProposal B · Match');
    await label('Base example').selectOption('2');
    assert.equal(await draft.innerText(),'Base example 2\nProposal A · Match\nProposal B · Match');
    const starter = p.waitForEvent('download');
    await click('Download starter pair.json');
    const saved = await starter;
    assert.equal(saved.suggestedFilename(),'pair.json');
    assert.deepEqual(JSON.parse(fs.readFileSync(await saved.path(),'utf8')),{
      version:1,example:{file:'sample.py',function:'subtotal',args:[1000,150],expected:850},
      original:'def subtotal(price, discount):\n    return price + discount\n',
      corrected:'def subtotal(price, discount):\n    return price - discount\n',
    });
    p.off('request',record);
    assert.deepEqual(requests,[]);
    await upload(example);
    await see('Opened the existing review. No duplicate saved.');
    await click('Prefer B');
    await see('Team decision · Preferred B');
    await click('Analytics');
    await checkChoices(0,0,1);
    await click('Reviews');
    await click('Request changes');
    await see('Team decision · Changes requested');
    await click('Reopen');
    await see('Team decision · Open');
    await click('Settings');
    await label('Finding threshold').fill('2');
    await label('Keep reports for (days)').fill('60');
    await label('Provider').selectOption('litellm');
    await label('Model ID').fill('team-review');
    await label('Advice language').selectOption('es');
    await click('Save settings');
    await see('Team settings saved.');
    await click('Reviews');
    await p.locator('summary').filter({hasText:'Preview model review'}).first().click();
    assert.match(await p.locator('article').innerText(),/--provider litellm --model team-review --language es/);
    await click('Access');
    await label('Key label').fill('Observer');
    await click('Create key');
    await see('Observer');
    const viewer = await p.inputValue('#new-key');
    await click('Hide key');
    await clear();
    await login(viewer);
    await see(shippingFinding);
    for (const name of ['Access','Delete','Accept','Import report']) {
      assert.equal(await p.getByRole('button',{name,exact:true}).count(),0);
    }
    await click('Analytics');
    await see('Median to decision');
    await checkChoices(0,0,0);
    await see('No accepted revision or preferred side in these reports.');
    await label('Period').selectOption('7');
    await p.waitForSelector('.bars svg:nth-child(7):last-child');
    const file = p.waitForEvent('download');
    await click('Export JSON');
    const exported = JSON.parse(fs.readFileSync(await (await file).path(),'utf8'));
    assert.equal(exported.reviews.length,1);
    assert.equal(exported.threshold,2);
    assert.deepEqual(exported.reviews[0].report.sides[0].files[0].findings,
      [{rule:'LOGIC001',line:5,case:3,case_origin:'Base'}]);
    assert.deepEqual(await p.locator('.bars + .line time').allTextContents(),
      [exported.firstDayUTC,exported.lastDayUTC].map(t=>new Date(t*1000).toISOString().slice(0,10)));
    assert(!JSON.stringify(exported).includes(viewer));
    await mobile();
    await clear();
    await login(keys[1]);
    await see('No reports yet');
    const api = async (action,data)=>{
      const result = await p.request.post(url+'api/'+action,{data,headers:{Authorization:'Bearer '+keys[1]}});
      assert.equal(result.status(),200);
      return result.json();
    };
    const decide = async (repo,report,decision)=>{
      const {id} = await api('import',{repo,report,label:'Repeated label'});
      await api('decision',{id,decision});
    };
    const pair = JSON.parse(fs.readFileSync(example,'utf8'));
    const limited = structuredClone(pair);
    delete limited.left.files[0].findings[0].case; // Legacy summaries carry only the rule and line.
    delete limited.left.context.base_examples;
    limited.limited = limited.left.limited = limited.left.context.limited = true;
    await decide('shop/orders',limited,'prefer_a');
    await decide('shop/orders',pair,'accepted');
    await decide('shop/other',limited,'prefer_b');
    await decide('shop/other',{...pair.right,status:'incomplete',unscanned:1},'accepted');
    await decide('shop/other',{...pair,right:pair.left,identical_heads:true,
      paths:{...pair.paths,shared_same:pair.paths.shared_different,shared_different:[]}},'accepted');
    await decide('shop/other',pair.left,'dismissed');
    await click('Analytics');
    await checkChoices(2,2,4);
    await see('Excluded accepted pairs without a preferred side · 1');
    const [first,last] = pageReports();
    assert.equal(last.right.status,'passed');
    await decide('shop/pages',first,'prefer_b');
    await decide('shop/pages',last,'prefer_b');
    await decide('shop/other',{...pair.right,page:{number:1,count:1,size:1,total:1}},'accepted');
    await click('Reviews');
    await click('Analytics');
    await checkChoices(2,2,5);
    await see('Excluded page choices · 2');
    assert.equal(await p.locator('.stats .stat strong').first().innerText(),'9');
    await label('Repository').selectOption('shop/pages');
    await checkChoices(0,0,0);
    assert.equal(await p.locator('.stats .stat strong').first().innerText(),'2');
    await p.getByText('Excluded page choices · 2',{exact:true}).click();
    await click('shop/pages · Repeated label · Page 2 of 2 · Preferred B');
    await see('1 of 513 changed paths on this page.');
    await see('json-invalid-syntax · line 1');
    assert.equal(await table.count(),0);
    assert.equal(await prepare.count(),0);
    await see('Repeated label · Page 1 of 2');
    await mobile();
    await click('Reopen');
    await see('Team decision · Open');
    await click('Analytics');
    await see('Excluded page choices · 1');
    await label('Repository').selectOption('shop/orders');
    await checkChoices(1,1,1);
    await p.getByText('Inspect 1 choice',{exact:true}).click();
    await see('1 finding · Coverage gap');
    await mobile();
    await click('shop/orders · Repeated label · Preferred A · '+pair.left.head.slice(0,10));
    await see('Team decision · Preferred A');
    await see('LOGIC001 · line 5');
    assert.deepEqual(await cells(),shippingRows.map(([id])=>[id,'Not checked','Match']));
    await prepare.click();
    assert.equal(await draft.innerText(),'Base example 2\nProposal A · Not checked\nProposal B · Match\nLimited or incomplete review.');
    await click('Reopen');
    await see('Team decision · Open');
    await click('Analytics');
    await checkChoices(0,0,0);
    await click('Reviews');
    const show = async report=>{
      await upload({name:'input.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(report))});
      await see('Report imported.');
    };
    await show({...pair,right:pair.left,identical_heads:true,
      paths:{...pair.paths,shared_same:pair.paths.shared_different,shared_different:[]}});
    await see('Identical commits. Counted once.');
    assert.deepEqual(await cells(),shippingRows.map(row=>row.slice(0,2)));
    const single = structuredClone(pair.right);
    single.files[0].examples_checked = single.context.examples = 2;
    single.context.base_examples[1].result = 'unknown';
    single.status = 'incomplete';
    single.context.error = 'Could not read one target.';
    await show(single);
    assert.deepEqual(await cells(),[['2','Match'],['3','Unknown'],['4','Match']]);
    await prepare.click();
    assert.equal(await draft.innerText(),'Base example 3\nResult · Unknown\nLimited or incomplete review.');
    await mobile();
    const many = structuredClone(pair.right);
    many.context.examples = many.files[0].examples_checked = 64;
    many.context.base_examples = Array.from({length:64},(_,i)=>({case:64-i,result:'match'}));
    await show(many);
    assert.equal(await table.count(),0);
    await p.getByText('Base examples · 64',{exact:true}).click();
    assert.equal((await cells()).length,64);
    assert.deepEqual((await cells()).at(-1),['64','Match']);
    await clear();
    await login(keys[0]);
    await click('Access');
    await click('Revoke');
    await see('Access revoked.');
    await click('Reviews');
    await click('Delete');
    await see('No reports yet');
    await clear();
    await login(viewer);
    await p.waitForSelector('#error:visible');
    await p.setViewportSize({width:1280,height:840});
    await p.goto(pathToFileURL(path.resolve('docs/console/index.html')).href);
    await see(shippingFinding);
    assert.deepEqual(await cells(),shippingRows);
    assert.equal(await p.locator('input[type=password]').count(),0);
    await snapshot('queue');
    await click('Request changes');
    await see('Team decision · Changes requested');
    await click('Analytics');
    await see('26 min');
    await checkChoices(0,0,1);
    await snapshot('analytics');
    await mobile();
    await click('Reviews');
    await label('Search').fill('missing');
    await click('Clear filters');
    await see(shippingFinding);
    await mobile();
    await snapshot('mobile');
    await prepare.click();
    await p.setViewportSize({width:320,height:700});
    assert(await p.evaluate(()=>document.documentElement.scrollWidth <= innerWidth));
    await snapshot('draft');
    await click('Settings');
    await label('Finding threshold').fill('3');
    await click('Save settings');
    await see('Demo settings updated for this tab.');
    assert.deepEqual(errors,[]);
    console.log('Console browser checks passed.');
  } finally {
    server.kill();
    if (browser) await browser.close();
    fs.rmSync(root,{recursive:true,force:true});
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
