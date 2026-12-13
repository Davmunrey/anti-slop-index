// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
(() => {
'use strict';
const byId = id => document.getElementById(id);
const content = byId('content'), sample = byId('sample');
const shipping = sample && JSON.parse(byId('shipping-replay').textContent);
const choices = {open:'Open', accepted:'Accepted', prefer_a:'Preferred A', prefer_b:'Preferred B', changes:'Changes requested', dismissed:'Dismissed'};
const providers = ['anthropic','azure','baseten','cerebras','cloudflare','cohere','custom','deepinfra','deepseek',
  'digitalocean','fireworks','gemini','groq','huggingface','kimi','litellm','llamacpp','lmstudio','minimax',
  'mistral','nvidia','ollama','ollama-cloud','openai','openai-chat','opencode','opencode-go','opencode-responses',
  'openrouter','sambanova','sglang','together','vercel','vllm','xai','zai'];
const languages = {en:'English', es:'Español', fr:'Français', pt:'Português', de:'Deutsch', it:'Italiano',
  ja:'日本語', zh:'中文', ko:'한국어', hi:'हिन्दी'};
const day = 86400;
const now = () => Math.floor(Date.now()/1000);
const short = sha => sha.slice(0,10);
const plural = (n, term) => n + ' ' + term + (n === 1 ? '' : 's');
const clock = seconds => new Date(seconds*1000).toLocaleString(undefined,{dateStyle:'medium',timeStyle:'short'});
const replay = report => report.scope === 'business-replay';
const uniqueSides = report => replay(report) ? [] :
  report.sides.filter((side, i) => !i || side.head !== report.sides[0].head);
const issues = side => side.files.flatMap(file => file.findings);
const findings = row => uniqueSides(row.report).flatMap(issues);
const hasGap = result => result.limited || result.status === 'incomplete';
const partial = row => hasGap(row.report);
const pageLabel = report => 'Page '+report.page.number+' of '+report.page.count;
const pageTitle = row => row.label+(row.report.page ? ' · '+pageLabel(row.report) : '');
const flagged = row => !replay(row.report) && findings(row).length >= state.settings.threshold;
const owner = () => state.role === 'owner';
let token = '', busy = false, state, page = 'reviews', selected, days = 30, repo = '', mode = '', query = '';

function el(tag, attrs, ...children) {
  const node = document.createElement(tag);
  for (const [k,v] of Object.entries(attrs)) {
    if (k.startsWith('on')) node.addEventListener(k.slice(2), v);
    else if (v !== undefined) node.setAttribute(k, v);
  }
  for (const child of children.flat()) if (child != null) node.append(child);
  return node;
}
const block = (cls,...parts) => el('div',{class:cls},...parts);
const text = (value,cls='') => el('p',{class:cls},value);
const note = value => text(value,'note');
const strong = value => el('strong',{},value);
const mono = value => el('code',{},value);
const button = (label,fn,cls='') => el('button',{type:'button', class:cls, onclick:fn},label);
const field = (label,input) => {
  input.setAttribute('aria-label',label);
  return el('label',{},label,input);
};
const input = attrs => el('input',{required:'',...attrs});
const title = (name,subtitle,...actions) => block('heading',
  block('',el('h1',{},name),text(subtitle,'meta')),block('row',...actions));
function select(options, current, onChange) {
  const node = el('select',{},Object.entries(options).map(([v,label])=>el('option',{value:v},label)));
  node.value = current;
  if (onChange) node.onchange = () => onChange(node.value);
  return node;
}
function form(fn,...parts) {
  return el('form',{autocomplete:'off',onsubmit:event => {
    event.preventDefault();
    run(fn);
  }},...parts);
}
function command(value) {
  return el('pre',{},mono(value));
}
function downloadJSON(name,data) {
  const blob = new Blob([JSON.stringify(data,null,2)],{type:'application/json'});
  const url = URL.createObjectURL(blob);
  el('a',{href:url,download:name}).click();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
}
function message(value='') {
  byId('notice').textContent = value;
  byId('error').hidden = true;
}
async function run(fn) {
  if (busy) return;
  busy = true;
  message();
  content.setAttribute('aria-busy','true');
  try {
    await fn();
  } catch (error) {
    const box = byId('error');
    box.textContent = error.message || 'Check the console connection.';
    box.hidden = false;
    box.scrollIntoView({block:'nearest'});
  } finally {
    busy = false;
    content.removeAttribute('aria-busy');
  }
}
async function api(action, data={}) {
  if (sample) {
    if (action === 'decision') {
      const row = state.reviews.find(r => r.id === data.id);
      row.decision = data.decision;
      row.decided = data.decision === 'open' ? null : now();
    } else if (action === 'settings') state.settings = data;
    return state;
  }
  const response = await fetch('/api/'+action,{method:'POST',mode:'same-origin',credentials:'omit',
    redirect:'error',cache:'no-store',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},
    body:JSON.stringify(data)});
  if (response.status === 401) {
    signOut();
    throw new Error('Access denied. Use an active team key with the required permissions.');
  }
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Request failed. Check your connection and try again.');
  return result;
}
function resetFilter() {
  mode = ''; repo = ''; query = ''; selected = undefined;
}
function signOut() {
  token = ''; state = null; page = 'reviews'; days = 30;
  resetFilter();
  content.replaceChildren();
  byId('team').textContent = byId('role').textContent = '';
  byId('leave').hidden = byId('session').hidden = true;
  byId('login').hidden = false;
  byId('token').value = '';
  byId('token').focus();
  message();
}
async function refresh(next=page) {
  state = await api('state');
  if (repo && !state.reviews.some(row => row.repo === repo)) repo = '';
  if (!sample) byId('login').hidden = true;
  byId('session').hidden = false;
  byId('team').textContent = state.team;
  byId('role').textContent = state.role;
  byId('leave').hidden = !!sample;
  render(next);
}
function render(next) {
  page = next;
  message();
  for (const nav of document.querySelectorAll('nav button')) {
    const name = nav.dataset.page;
    nav.hidden = name === 'access' && (!owner() || !!sample);
    nav.setAttribute('aria-current',name === next ? 'page' : 'false');
  }
  content.replaceChildren();
  ({reviews,analytics,settings,access,upload})[page]();
}
function repoFilter(callback) {
  const options = Object.fromEntries([...new Set(state.reviews.map(r=>r.repo))].sort().map(v=>[v,v]));
  return field('Repository',select({'':'All repositories',...options},repo,v=>{repo=v; callback();}));
}

function reviews() {
  const open = state.reviews.filter(row => row.decision === 'open');
  const controls = [];
  const start = button(sample ? 'Try a local replay' : 'Import report',()=>render('upload'),sample ? '' : 'primary');
  start.id = 'open-upload';
  if (sample) {
    controls.push(start,
      button('Review the €50 example',()=>openInTab(shipping.report,true),'primary'));
  } else {
    controls.push(button('Refresh',()=>run(()=>refresh())));
    if (state.role !== 'viewer') controls.push(start);
  }
  content.append(title('Review queue',open.length+' open · '+open.filter(flagged).length+
    ' at threshold · '+open.filter(partial).length+' with limited or incomplete checks',...controls));
  if (!state.reviews.length) {
    content.append(block('empty',el('h2',{},'No reports yet'),note(state.role === 'viewer'
      ? 'Ask a reviewer to import a comparison.' : 'Import a JSON report from slop-code compare or connect a trusted CI job.')));
    return;
  }
  const search = el('input',{type:'search',placeholder:'Label, commit or file',maxlength:160,value:query});
  const list = block('queue'), details = el('article',{class:'sheet','aria-label':'Selected review'});
  const empty = block('empty',strong('No reviews match these filters.'),button('Clear filters',()=>{
    resetFilter(); render('reviews');
  }));
  function choose(row) {
    selected = row.id;
    for (const item of list.children) item.setAttribute('aria-current',String(item.dataset.id === String(selected)));
    details.replaceChildren();
    review(details,row);
  }
  function update() {
    const needle = query.trim().toLowerCase();
    const rows = state.reviews.filter(row => {
      if (repo && row.repo !== repo) return false;
      if (mode === 'flagged' && !flagged(row) || mode === 'partial' && !partial(row)
          || mode === 'pair' && row.report.sides?.length !== 2 || mode === 'replay' && !replay(row.report)
          || Object.hasOwn(choices,mode) && row.decision !== mode) return false;
      if (replay(row.report)) return [row.label,row.repo,row.report.replay_id,row.report.status]
        .some(value=>value.toLowerCase().includes(needle));
      return !needle || [pageTitle(row),row.repo,row.report.base,...row.report.sides.flatMap(s=>[s.head,...s.files.map(f=>f.file)])]
        .some(value=>value.toLowerCase().includes(needle));
    });
    list.replaceChildren();
    details.hidden = list.hidden = !rows.length;
    empty.hidden = !!rows.length;
    for (const row of rows) {
      const local = replay(row.report);
      const result = local ? row.report.status : plural(findings(row).length,'finding');
      const item = el('button',{'data-id':row.id,onclick:()=>choose(row)},
        el('span',{class:'meta'},row.repo, local ? ' · Replay' : row.report.sides.length === 2 ? ' · Pair' : ''),
        strong(pageTitle(row)), el('span',{class:'meta'},choices[row.decision]+' · ',
          el('span',{class:flagged(row)?'problem':''},result),partial(row)?' · Partial':''));
      list.append(item);
    }
    if (rows.length) choose(rows.find(row=>row.id === selected) || rows[0]);
  }
  search.oninput = () => {query = search.value; update();};
  const filters = {'':'All reviews',...choices,flagged:'At threshold',partial:'Limited or incomplete',
    pair:'Comparisons',replay:'Business replays'};
  content.append(block('filters',field('Search',search),repoFilter(update),
    field('Show',select(filters,mode,v=>{mode=v;update();}))),block('grid',list,details),empty);
  update();
}
function review(panel,row) {
  const report = row.report, sides = uniqueSides(report);
  if (replay(report)) showReplay(panel,row);
  else showComparison(panel,row,sides);
  decisionPanel(panel,row,sides);
}
function showReplay(panel,row) {
  const report = row.report;
  const summary = {
    matched:'The original misses the expected result. The correction matches it.',
    mismatch:'The checker did not reproduce the expected failure and correction. Check the example.',
    incomplete:'At least one prediction is unknown. Check the example in a trusted test.',
  };
  const side = (title,data)=>block('box',el('h3',{},title),text({
    match:'Matches the example',unknown:'Unknown',mismatch:'Does not match the example',
  }[data.result],data.result === 'match' ? '' : 'problem'),...data.findings.map(issue=>note(findingLabel(issue))));
  panel.append(el('h2',{},row.label),note(row.repo+' · '+clock(row.created)+' · Replay '+short(report.replay_id)));
  if (row.demoFee) {
    panel.append(text('Shipping costs €3.99 below €50. A €50 order qualifies for free shipping.'),
      note('Recorded by the checker when this demo was built. The functions below use cents.'),
      block('twins',block('',strong('Original · charges €3.99'),command(shipping.pair.original)),
        block('',strong('Correction · charges €0'),command(shipping.pair.corrected))),
      button('Download shipping pair.json',()=>downloadJSON('pair.json',shipping.pair)));
  }
  panel.append(
    text(summary[report.status]),block('twins',side('Original',report.original),side('Correction',report.corrected)),
    note('One local example. Accepting this record reviews the reproduction only. It cannot count as a proposal choice.'),
    el('details',{},el('summary',{},'Prepare a contribution'),
      note('On the machine with the invented pair, run this command to make a local issue draft. Check it before sharing.'),
      command('slop-code cases --replay pair.json --report')));
}
function showComparison(panel,row,sides) {
  const report = row.report;
  panel.append(el('h2',{},pageTitle(row)),note(row.repo+' · '+clock(row.created)+' · Base '+short(report.base)));
  if (report.page) panel.append(note(report.page.size+' of '+plural(report.page.total,'changed path')+' on this page.'));
  if (partial(row)) panel.append(text('Limited or incomplete checks. Inspect the original report before deciding.','problem'));
  if (report.sides.length === 2) {
    const paths = report.paths;
    if (sides.length === 1) panel.append(note('Identical commits. Counted once.'));
    else {
      const groups = {shared_different:'Different results',left_only:'Only A',right_only:'Only B',
        shared_same:'Same result',unknown:'Unknown'};
      for (const [key,label] of Object.entries(groups)) {
        const names = paths[key];
        if (!names.length) continue;
        panel.append(el('details',{},el('summary',{},label+' · '+plural(names.length,'path')),
          names.map(name=>block('',mono(name)))));
      }
    }
  }
  showExamples(panel,sides,partial(row));
  panel.append(block(sides.length === 2 ? 'twins' : '',sides.map((side,i)=>proposal(side,report,i))));
}
function decisionPanel(panel,row,sides) {
  const report = row.report;
  const decision = block('section',el('h3',{id:'decision-title'},'Team decision · '+choices[row.decision]),
    note((row.decided ? clock(row.decided)+' · ' : '')+'Recorded here only. GitHub stays unchanged.'));
  if (report.page?.count > 1) decision.append(note('This decision applies only to this page. Check calls across pages separately.'));
  if (state.role !== 'viewer') {
    const actions = block('actions');
    const choose = sides.length === 2 ? {prefer_a:'Prefer A',prefer_b:'Prefer B'} : {accepted:'Accept'};
    for (const [value,label] of Object.entries({...choose,changes:'Request changes',dismissed:'Dismiss',open:'Reopen'})) {
      if (value === row.decision) continue;
      actions.append(button(label,()=>run(async()=>{
        const pick = sides[value === 'prefer_b' ? 1 : 0];
        if ((value === 'accepted' || value.startsWith('prefer_')) &&
            (replay(report) ? report.status !== 'matched' : partial(row) || issues(pick).length) &&
            !confirm('This selection has findings or gaps. Record your decision anyway?')) return;
        await api('decision',{id:row.id,decision:value});
        await refresh();
        message('Decision saved for '+pageTitle(row)+' · '+choices[value]);
        // A filter can remove this review. Never move focus to a different decision.
        const target = (selected === row.id && byId('decision-title')) || content.querySelector('h1');
        target.tabIndex = -1;
        target.focus();
      })));
    }
    if (owner() && !sample) actions.append(button('Delete',()=>run(async()=>{
      if (!confirm('Permanently remove this review and its decision from the team?')) return;
      await api('delete',{id:row.id}); await refresh(); message('Review deleted.');
    }),'danger'));
    decision.append(actions);
  }
  panel.append(decision);
}
function showExamples(panel,sides,limited) {
  const results = sides.map(side=>new Map((side.base_examples || []).map(row=>[row.case,row.result])));
  const ids = [...new Set(results.flatMap(side=>[...side.keys()]))].sort((a,b)=>a-b);
  if (!ids.length) return;
  const headings = sides.length === 2 ? ['Proposal A','Proposal B'] : ['Result'];
  const labels = {match:'Match',mismatch:'Mismatch',unknown:'Unknown'};
  const status = (side,id) => labels[side.get(id)] || 'Not checked';
  const failed = ids.filter(id=>results.some(side=>side.get(id) === 'mismatch'));
  const gaps = ids.filter(id=>results.some(side=>!side.has(id) || side.get(id) === 'unknown'));
  const summary = ['Base examples',ids.length];
  if (failed.length) summary.push(failed.length+' with a mismatch');
  if (gaps.length) summary.push(gaps.length+' with a gap');
  const table = el('table',{},el('caption',{},'Static predictions against the base examples'),
    el('thead',{},el('tr',{},['Case',...headings].map(name=>el('th',{scope:'col'},name)))),
    el('tbody',{},ids.map(id=>el('tr',{},el('th',{scope:'row'},String(id)),results.map(side=>
      el('td',{class:side.get(id) === 'mismatch' ? 'problem' : side.get(id) === 'match' ? '' : 'note'},
        status(side,id)))))));
  const box = el('details',{class:'examples'},el('summary',{},summary.join(' · ')),table);
  box.open = ids.length <= 6;
  if (gaps.length) box.append(note('Unknown means the checker could not predict a result. Not checked means the report has no result for that case.'));

  // Only case numbers and fixed labels belong in a draft. Keep report metadata out.
  const draft = el('pre',{'aria-live':'polite','aria-atomic':'true',class:'mono'});
  function prepare(id) {
    const lines = results.map((side,i)=>headings[i]+' · '+status(side,id)+
      (side.get(id) === 'mismatch' ? ' (LOGIC001)' : ''));
    if (limited) lines.push('Limited or incomplete review.');
    draft.textContent = ['Base example '+id,...lines].join('\n');
  }
  const chosen = failed[0] || gaps[0] || ids[0];
  const picker = select(Object.fromEntries(ids.map(id=>[id,'Case '+id])),chosen,id=>prepare(Number(id)));
  prepare(chosen);
  panel.append(box,el('details',{class:'draft'},el('summary',{},'Prepare a report'),
    note('This local draft cannot prove a bug. Nothing is sent or posted.'),
    field('Base example',picker),draft,
    button('Download starter pair.json',downloadExample),
    note('The starter uses an invented discount. Edit pair.json with your own fictional inputs, expected result and two short functions. Keep private code and data out.'),
    command('slop-code cases --replay pair.json --report'),
    note('To review the result here, save the summary and open '+(sample ? 'Try a local replay.' : 'Import report.')),
    command('slop-code cases --replay pair.json --json > result.json')));
}
function downloadExample() {
  downloadJSON('pair.json',{
    version:1,
    example:{file:'sample.py',function:'subtotal',args:[1000,150],expected:850},
    original:'def subtotal(price, discount):\n    return price + discount\n',
    corrected:'def subtotal(price, discount):\n    return price - discount\n',
  });
}
function findingLabel(issue) {
  const label = issue.rule+' · line '+issue.line;
  if (!issue.case) return label;
  return label+' · '+(issue.case_origin ? issue.case_origin+' example ' : 'Example ')+issue.case;
}
function proposal(side,report,index) {
  const count = issues(side).length, hasPair = report.sides.length === 2;
  const name = hasPair ? 'Proposal '+(index ? 'B' : 'A') : 'Review';
  const box = block('box',el('h3',{},name+' · ',mono(short(side.head))),
    text(side.status === 'findings' ? plural(count,'finding') :
      side.status[0].toUpperCase()+side.status.slice(1)+' · '+plural(count,'finding'),
      count || side.status === 'incomplete' ? 'problem' : ''),
    note(plural(side.files.length,'file')+' · '+plural(side.examples,'example')+' checked · '+side.unscanned+' skipped'));
  if (side.limited) box.append(text('Limited checks','problem'));
  const differs = new Set(report.paths.shared_different || []);
  const priority = file => file.status === 'incomplete' ? 0 : file.findings.length ? 1 : differs.has(file.file) ? 2 : 3;
  const files = [...side.files].sort((a,b)=>priority(a)-priority(b));
  const more = el('details',{},el('summary',{},'Show '+(files.length-4)+' more files'));
  files.forEach((f,i)=>{
    const part = block('file',mono(f.file+(f.line ? '#L'+f.line : '')),text(f.summary),
      ...f.findings.map(issue=>text(findingLabel(issue),'problem')),
      text(f.check,'check'));
    if (f.status === 'incomplete' || f.status === 'removed') part.append(text(f.status,'problem'));
    (i < 4 ? box : more).append(part);
  });
  if (files.length > 4) box.append(more);
  const {provider,model,language} = state.settings;
  if (provider && model && !sample && files.length) {
    const extra = ['azure','cloudflare'].includes(provider) ? ' --resource RESOURCE' :
      provider === 'custom' ? ' --endpoint https://your-server.example/v1/chat/completions' : '';
    box.append(el('details',{},el('summary',{},'Preview model review'),
      note('Run locally in this repository. Replace any placeholders. Check the preview before sending.'),
      command('slop-code advise --provider '+provider+' --model '+model+' --language '+language+
        extra+' --base '+report.base+' --head '+side.head)));
  }
  return box;
}

// Reject the input file and extra fields before any upload. The demo has no server.
function validReplay(data) {
  const exact = (obj,keys)=>obj && typeof obj === 'object' && !Array.isArray(obj) &&
    Object.keys(obj).length === keys.length && keys.every(k=>Object.hasOwn(obj,k));
  const validSide = side=>{
    if (!exact(side,['result','status','examples_checked','findings']) || !Array.isArray(side.findings)) return false;
    const hits = side.findings;
    if (side.result === 'unknown') return side.status === 'incomplete' && side.examples_checked === 0 && !hits.length;
    if (side.examples_checked !== 1) return false;
    if (side.result === 'match') return side.status === 'passed' && !hits.length;
    const item = hits[0];
    return side.result === 'mismatch' && side.status === 'findings' && hits.length === 1 &&
      exact(item,['rule','line','case']) && item.rule === 'LOGIC001' && item.case === 1 &&
      Number.isInteger(item.line) && item.line >= 1 && item.line <= 65536;
  };
  if (!exact(data,['version','scope','status','replay_id','original','corrected']) ||
      data.version !== 1 || !replay(data) || typeof data.replay_id !== 'string' ||
      !/^[a-f0-9]{12}4[a-f0-9]{3}[89ab][a-f0-9]{15}$/.test(data.replay_id) ||
      !validSide(data.original) || !validSide(data.corrected)) return false;
  const a = data.original.result, b = data.corrected.result;
  return data.status === (a === 'unknown' || b === 'unknown' ? 'incomplete' :
    a === 'mismatch' && b === 'match' ? 'matched' : 'mismatch');
}
function openInTab(report,demoFee=false) {
  const found = state.reviews.find(row=>row.report.replay_id === report.replay_id);
  if (found) {
    // Both records passed the closed schema. Ignore the order of object keys.
    const same = (a,b)=>a.result === b.result && a.findings[0]?.line === b.findings[0]?.line;
    if (!same(found.report.original,report.original) || !same(found.report.corrected,report.corrected)) {
      throw new Error('This replay ID is already in use. Make a fresh export.');
    }
  }
  resetFilter();
  selected = found ? found.id : state.reviews.length+1;
  if (!found) state.reviews.unshift({id:selected,report,repo:'local/replays',demoFee,
    label:demoFee ? 'Free shipping at €50' : 'Local replay',created:now(),decision:'open',decided:null});
  render('reviews');
  message('Opened locally in this tab.');
  focusReview();
}
function focusReview() {
  const panel = content.querySelector('article');
  if (!panel) return;
  panel.tabIndex = -1;
  panel.focus();
  panel.scrollIntoView();
}
function upload() {
  const name = input({placeholder:'owner/project',maxlength:160,pattern:'[A-Za-z0-9._\\-]+(/[A-Za-z0-9._\\-]+)?'});
  const label = input({placeholder:'PR 123 · Shipping',maxlength:160});
  const file = input({type:'file',accept:'.json,application/json'});
  const help = sample ? 'Results stay in this tab until you reload.' :
    'Choose a Git comparison or a business replay result.';
  content.append(title(sample ? 'Try a local replay' : 'Import report',help,button('Cancel',()=>{
    render('reviews');
    byId('open-upload').focus();
  })),
    block('sheet settings',form(async()=>{
      const selectedFile = file.files[0];
      if (selectedFile.size > 2*1024*1024) throw new Error('Choose a file smaller than 2 MiB.');
      let report;
      try {report = JSON.parse(await selectedFile.text());}
      catch {throw new Error('Choose a valid JSON report.');}
      if (sample || report && typeof report === 'object' &&
          ['scope','replay_id','original','corrected','example'].some(k=>Object.hasOwn(report,k))) {
        if (!validReplay(report)) throw new Error('Choose the result from cases --replay with --json. Keep pair.json private.');
      } else if (!report || !(Array.isArray(report.files) || report.left && report.right)) {
        throw new Error('Choose JSON from slop-code compare or cases --replay.');
      }
      if (sample) return openInTab(report);
      const result = await api('import',{repo:name.value.trim(),label:label.value.trim(),report});
      const exists = state.reviews.some(row => row.id === result.id);
      resetFilter(); selected = result.id;
      await refresh('reviews');
      message(exists ? 'Opened the existing review. No duplicate saved.' : 'Report imported.');
      focusReview();
    },sample ? null : block('twins',field('Repository',name),field('Review label',label)),
    field(sample ? 'Replay result JSON' : 'Comparison or replay JSON',file),
    sample ? note('Open result.json. The file stays in your browser.') :
      note('This sends the selected report to your team server. Check paths, labels and contents first.'),
    el('button',{class:'primary'},sample ? 'Open result' : 'Import JSON')),
    block('section',el('h2',{},'Try a business example'),
      note('Save this invented discount in an empty directory. From there, run the command with the current CLI and choose result.json above.'),
      button('Download starter pair.json',downloadExample),
      command('slop-code cases --replay pair.json --json > result.json'),
      note('Keep the input pair private. The result contains only a random ID, outcomes and finding locations.')),
    sample ? null : block('section',el('h2',{},'Create a report locally'),
      note('Run inside your Git project. Replace main and HEAD with your two revisions.'),
      command('slop-code compare --base main --head HEAD --json > review.json'),
      note('For two proposals, add --against with the second commit. A report can contain findings even when the command exits with code 1.'))));
  (sample ? file : name).focus();
}

function duration(seconds) {
  const minutes = Math.round(seconds/60);
  if (!minutes) return 'Under 1 min';
  if (minutes < 60) return minutes+' min';
  if (minutes >= 1440) return (minutes/1440).toFixed(1)+' days';
  return Math.floor(minutes/60)+' h '+(minutes%60)+' min';
}
function median(rows) {
  const times = rows.filter(r=>r.decided !== null).map(r=>Math.max(0,r.decided-r.created)).sort((a,b)=>a-b);
  if (!times.length) return '—';
  const mid = Math.floor(times.length/2);
  return duration(times.length%2 ? times[mid] : (times[mid]+times[mid-1])/2);
}
function plot(rows,first) {
  const bins = Array.from({length:days},()=>({total:0,alerts:0}));
  for (const row of rows) {
    const bin = bins[Math.floor(row.created/day)-first];
    bin.total++;
    if (flagged(row)) bin.alerts++;
  }
  const max = Math.max(1,...bins.map(bin=>bin.total));
  const iso = n => new Date((first+n)*day*1000).toISOString().slice(0,10);
  const ns = 'http://www.w3.org/2000/svg';
  const chart = block('bars');
  const data = el('details',{},el('summary',{},'Daily counts'));
  bins.forEach(({total,alerts},i)=>{
    const label = iso(i)+' · '+plural(total,'report')+' · '+alerts+' at threshold';
    const column = document.createElementNS(ns,'svg');
    column.setAttribute('viewBox','0 0 1 '+max);
    column.setAttribute('preserveAspectRatio','none');
    column.setAttribute('aria-hidden','true');
    const caption = document.createElementNS(ns,'title');
    caption.textContent = label;
    column.append(caption);
    for (const n of [total,alerts]) {
      const rect = document.createElementNS(ns,'rect');
      rect.setAttribute('x','0'); rect.setAttribute('y',max-n);
      rect.setAttribute('width','1'); rect.setAttribute('height',n);
      column.append(rect);
    }
    column.lastChild.setAttribute('class','flagged');
    chart.append(column);
    data.append(block('line',label));
  });
  return block('sheet',el('h2',{},'Reports by import date'),
    note('Total imports per UTC day. Red marks reports with at least '+plural(state.settings.threshold,'finding')+'.'),
    chart,block('line',el('time',{},iso(0)),el('time',{},iso(days-1))),data);
}
function ranked(heading,counts,empty) {
  const items = Object.entries(counts).sort((a,b)=>b[1]-a[1] || a[0].localeCompare(b[0]));
  const box = block('section',el('h2',{},heading));
  if (!items.length) box.append(note(empty));
  for (const [k,v] of items.slice(0,10)) box.append(block('line',mono(k),strong(v)));
  return box;
}
function choiceButton(row) {
  return button(row.repo+' · '+pageTitle(row)+' · '+choices[row.decision],()=>{
    mode = query = '';
    selected = row.id;
    render('reviews');
    focusReview();
  });
}
function selections(rows) {
  const box = block('section',el('h2',{},'Chosen proposals'));
  const followUp = [], pages = [];
  let total = 0, hits = 0, gaps = 0, ambiguous = 0;
  for (const row of rows) {
    if (row.report.page?.count > 1) {
      if (['accepted','prefer_a','prefer_b'].includes(row.decision)) pages.push(block('line',choiceButton(row)));
      continue;
    }
    const sides = uniqueSides(row.report);
    let side;
    if (row.decision === 'accepted') {
      // An API client can accept a pair without naming a preferred side.
      if (sides.length !== 1) { ambiguous++; continue; }
      side = sides[0];
    } else if (row.decision === 'prefer_a') side = sides[0];
    else if (row.decision === 'prefer_b') side = sides[1];
    else continue;
    total++;
    const count = issues(side).length;
    const gap = hasGap(side);
    if (count) hits++;
    if (gap) gaps++;
    if (count || gap) {
      const open = choiceButton(row);
      open.append(' · '+short(side.head));
      followUp.push(block('line',open,el('span',{},plural(count,'finding')+(gap?' · Coverage gap':''))));
    }
  }
  if (total) {
    box.append(block('line','With findings',strong(hits+' of '+total)),
      block('line','Limited or incomplete checks',strong(gaps+' of '+total)),
      note('Each accepted revision or preferred side counts once. The two counts can overlap. '+
        'These local choices do not confirm a merge.'));
    if (followUp.length) box.append(el('details',{},el('summary',{},'Inspect '+plural(followUp.length,'choice')),followUp));
  } else if (!pages.length) box.append(note('No accepted revision or preferred side in these reports.'));
  if (pages.length) box.append(el('details',{},el('summary',{},'Excluded page choices · '+pages.length),
    note('Each page counts as one report. A decision on a single page covers only that page.'),pages));
  if (ambiguous) box.append(note('Excluded accepted pairs without a preferred side · '+ambiguous));
  return box;
}
function analytics() {
  const last = Math.floor(now()/day), first = last-days+1;
  const all = state.reviews.filter(r=>(!repo || r.repo === repo) && r.created >= first*day && r.created < (last+1)*day);
  const rows = all.filter(row=>!replay(row.report));
  const replays = all.filter(row=>replay(row.report));
  const stat = (name,value) => block('stat',el('span',{class:'meta'},name),strong(String(value)));
  const filters = block('filters',repoFilter(()=>render('analytics')),
    field('Period',select({7:'Last 7 days',30:'Last 30 days',90:'Last 90 days'},days,v=>{
      days=Number(v); render('analytics');
    })));
  const download = button('Export JSON',()=>downloadJSON('anti-slop-reviews.json',{
    team:state.team,threshold:state.settings.threshold,firstDayUTC:first*day,lastDayUTC:last*day,reviews:rows,replays,
  }));
  content.append(title('Review analytics','Git reports and team decisions. One pair counts as one report.',download),filters);
  if (replays.length) content.append(el('details',{},el('summary',{},'Business replays · '+replays.length),
    note('Local examples are separate from all Git metrics. Each new export represents a run.'),
    replays.map(row=>block('line',choiceButton(row),strong(row.report.status)))));
  if (!rows.length) {
    content.append(block('empty',strong(replays.length ? 'No Git reports in this period.' : 'No reports in this period.'),
      note('Try another repository or a longer period.')));
    return;
  }
  const decisions = {}, rules = Object.create(null), files = Object.create(null);
  for (const row of rows) {
    const decision = choices[row.decision];
    decisions[decision] = (decisions[decision] || 0)+1;
    const paths = new Set(), seen = new Set();
    for (const side of uniqueSides(row.report)) {
      for (const file of side.files) {
        if (file.findings.length) paths.add(row.repo+' / '+file.file);
        file.findings.forEach(item=>seen.add(item.rule));
      }
    }
    for (const path of paths) files[path] = (files[path] || 0)+1;
    for (const rule of seen) rules[rule] = (rules[rule] || 0)+1;
  }
  const limited = rows.filter(partial).length;
  const pending = rows.filter(r=>r.decision === 'open');
  content.append(block('stats',stat('Reports',rows.length),stat('Open',pending.length),
    stat('At threshold',rows.filter(flagged).length),stat('Median to decision',median(rows))),
    plot(rows,first),block('twins',ranked('Current decisions',decisions),selections(rows)),
    block('twins',
      ranked('Reports by rule',rules,'No findings in these reports.'),
      ranked('Files with findings',files,'No files flagged.')),
    block('section',el('h2',{},'What to review next'),
      text(pending.length ? 'Oldest open report · '+pageTitle(pending[pending.length-1])+' · '+clock(pending[pending.length-1].created)
        : 'No decisions pending for this selection.'),
      text(limited ? plural(limited,'report')+' with limited or incomplete checks. Check the original diffs.' :
        'No coverage gaps reported in this selection.',limited?'problem':''),
      note('Each rule and path counts once per report. The median measures time from import to the latest decision, excluding open reports. '+
        'These figures cover retained data only. Retention is '+plural(state.settings.retention,'day')+'.')));
}

function settings() {
  const saved = state.settings;
  const limit = input({type:'number',min:1,max:100,value:saved.threshold});
  const retain = input({type:'number',min:1,max:365,value:saved.retention});
  const model = el('input',{maxlength:192,placeholder:'Model ID only',value:saved.model,spellcheck:'false'});
  const provider = select({'':'Offline only',...Object.fromEntries(providers.map(p=>[p,p]))},saved.provider);
  const language = select(languages,saved.language);
  const update = () => {
    model.disabled = language.disabled = !owner() || !provider.value;
    model.required = !!provider.value;
  };
  provider.onchange = update;
  update();
  limit.disabled = retain.disabled = provider.disabled = !owner();
  const submit = form(async()=>{
    if (retain.valueAsNumber < saved.retention && !sample &&
        !confirm('Shortening retention permanently deletes older reports now. Continue?')) return;
    if (provider.value && !/^[a-zA-Z0-9@][a-zA-Z0-9_:/@.+-]{0,191}$/.test(model.value)) {
      throw new Error('Enter a model ID without spaces or credentials.');
    }
    await api('settings',{threshold:limit.valueAsNumber,retention:retain.valueAsNumber,provider:provider.value,
      model:provider.value ? model.value : '',language:language.value});
    await refresh();
    message(sample ? 'Demo settings updated for this tab.' : 'Team settings saved.');
  },el('h2',{},'Queue and retention'),
  note('Highlight reports at or above the finding threshold. Limited and incomplete checks always stay visible.'),
  block('twins',field('Finding threshold',limit),field('Keep reports for (days)',retain)),
  note(sample ? 'Demo reports reset on reload. Retention only applies on your own server.' :
    'From 1 to 365 days. Shortening retention deletes expired reports immediately.'),
  block('section',el('h2',{},'Model preferences'),
    note('Choose a default for local preview commands. Keep provider keys in your shell. This console never sends code to a model.'),
    block('twins',field('Provider',provider),field('Model ID',model)),field('Advice language',language)),
  owner() ? el('button',{class:'primary'},'Save settings') : note('Only an owner can edit these settings.'));
  content.append(title('Team settings',state.team+' · Applies to this team only.'),block('sheet settings',submit));
}

function access() {
  const label = input({maxlength:80,placeholder:'Person or CI job'});
  const role = select({viewer:'Viewer · read reports',reviewer:'Reviewer · import and decide',
    ingest:'Ingest · upload only',owner:'Owner · full team access'},'viewer');
  const secret = block('');
  const create = form(async()=>{
    if (role.value === 'owner' && !confirm('Give this key full control of this team?')) return;
    const result = await api('key',{label:label.value.trim(),role:role.value});
    const key = el('input',{id:'new-key',readonly:'',value:result.key,spellcheck:'false','aria-label':'New team key'});
    secret.replaceChildren(block('section',strong('Save this key now. It appears only once.'),key,
      button('Hide key',()=>secret.replaceChildren())));
    key.select();
    label.value = '';
    state = await api('state');
    showKeys();
  },block('twins',field('Key label',label),field('Role',role)),el('button',{class:'primary'},'Create key'));
  const list = block('section');
  function showKeys() {
    list.replaceChildren(el('h2',{},'Active keys'));
    for (const key of state.keys) {
      list.append(block('line',block('',strong(key.label),note(key.role)), key.current ? 'This session' :
        button('Revoke',()=>run(async()=>{
          if (!confirm('Revoke access for '+key.label+'?')) return;
          await api('revoke',{id:key.id}); await refresh(); message('Access revoked.');
        }),'danger')));
    }
  }
  showKeys();
  content.append(title('Team access','Issue a separate key for each person or job.'),
    block('sheet settings',create,secret,list,block('section',el('h2',{},'Separate teams'),
      note('On the server, create another team with its own keys and review history. Then choose Switch team.'),
      command('slop-console init "Another team"'))));
}

document.querySelectorAll('nav button').forEach(item=>{
  item.onclick = ()=>run(()=>refresh(item.dataset.page));
});
if (sample) {
  const pair = JSON.parse(sample.textContent);
  const stamp = now()-300;
  const make = (id,label,age,decision,minutes,side) => ({id,repo:'example/checkout',label,created:stamp-age,
    decision,decided:minutes ? stamp-age+minutes*60 : null,
    report:side ? {base:pair.base,sides:[side],status:side.status,limited:side.limited,paths:{}} : pair});
  state = {team:'Checkout',role:'owner',settings:{retention:90,threshold:1,provider:'',model:'',language:'en'},
    reviews:[make(3,'Compare two shipping proposals',0,'open',0),
      make(2,'Keep free delivery at €50',day,'accepted',26,pair.sides[1]),
      make(1,'Change the free shipping cutoff',3*day,'changes',48,pair.sides[0])]};
  const followLink = ()=>{
    if (location.hash === '#shipping') run(()=>openInTab(shipping.report,true));
  };
  window.addEventListener('hashchange',followLink);
  run(()=>refresh()).then(followLink);
} else {
  byId('login').hidden = false;
  byId('leave').onclick = () => location.reload();
  byId('signin').onsubmit = event=>{
    event.preventDefault();
    run(async()=>{
      token = byId('token').value.trim();
      byId('token').value = '';
      await refresh();
    });
  };
  window.addEventListener('pagehide',signOut);
}
})();
