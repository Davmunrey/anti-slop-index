// SPDX-License-Identifier: Apache-2.0
'use strict';

const $ = id => document.getElementById(id);
const limit = 2 * 1024 * 1024;
const groups = {
  shared_different:'Different results', shared_same:'Same result', left_only:'Only in A',
  right_only:'Only in B', unknown:'Comparison unavailable',
};
const states = ['incomplete','findings','limited','passed','unchanged'];
const locations = ['definition','caller','original','test'];

function requireValid(value) {
  if (!value) throw new Error('Invalid comparison');
}

function shape(value, required, optional = '') {
  requireValid(value && typeof value === 'object' && !Array.isArray(value));
  const keys = Object.keys(value);
  const allowed = (required + ' ' + optional).trim().split(' ');
  requireValid(required.split(' ').every(k => keys.includes(k)) && keys.every(k => allowed.includes(k)));
}

function count(n, max = 1e9, min = 0) {
  requireValid(Number.isSafeInteger(n) && n >= min && n <= max);
}

function list(items,max) {
  requireValid(Array.isArray(items) && items.length <= max);
}

function text(s,max = 512) {
  requireValid(typeof s === 'string' && s.length <= max && s.trim() &&
    !/[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}<>]|:\/\//u.test(s) &&
    !/(?:asi_|gh[pousr]_|github_pat_|xox[baprs]-|[rs]k_live_|AKIA|sk-|gsk_|hf_|AIza|Bearer )[-\w.]{12,}/i.test(s));
}

function path(s) {
  text(s);
  requireValid(new TextEncoder().encode(s).length <= 512 && !/[:=\\]/.test(s) &&
    s.split('/').every(part => part && part !== '.' && part !== '..'));
}

function oid(s) {
  requireValid(typeof s === 'string' && /^[a-f0-9]{40}$/.test(s));
}

function issue(item) {
  shape(item,'rule line column problem fix reference','name scope case definition caller original test');
  text(item.rule,134);
  requireValid(/^[A-Za-z][A-Za-z0-9_-]*(?:\([a-z0-9-]+\))?$/.test(item.rule));
  count(item.line,1e9,1);
  count(item.column,1e9,1);
  text(item.problem);
  text(item.fix);
  if ('name' in item) text(item.name,160);
  if ('case' in item) count(item.case,128,1);
  if ('scope' in item) requireValid(['changed','unknown','context'].includes(item.scope));
  const ref = item.reference;
  requireValid(ref === null || (typeof ref === 'string' && ref.length <= 512 &&
    /^https:\/\/(?:docs\.astral\.sh\/ruff\/rules|oxc\.rs\/docs\/guide\/usage\/linter\/rules)\/[a-z0-9./-]+$/.test(ref)));
  for (const key of locations) {
    if (!(key in item)) continue;
    const loc = item[key];
    shape(loc,'file line','column');
    path(loc.file);
    count(loc.line,1e9,1);
    if ('column' in loc) count(loc.column,1e9,1);
  }
}

function change(item,section = false) {
  shape(item,section ? 'summary check old_start new_start added removed' : 'status summary check',
    section ? 'line' : 'added removed line hunks sections sections_omitted');
  text(item.summary,160);
  text(item.check,240);
  if ('line' in item) count(item.line,1e9,1);
  if (section || 'added' in item || 'removed' in item) {
    count(item.added,2048);
    count(item.removed,2048);
  }
  if (section) {
    count(item.old_start);
    count(item.new_start);
    return;
  }
  requireValid(['added','modified','mode','removed'].includes(item.status));
  if ('hunks' in item) count(item.hunks,2048);
  if ('sections' in item || 'sections_omitted' in item || item.hunks > 1) {
    list(item.sections,32);
    count(item.sections_omitted === undefined ? 0 : item.sections_omitted,2048);
    requireValid(item.hunks === item.sections.length + (item.sections_omitted || 0));
    item.sections.forEach(part => change(part,true));
  }
}

function file(item) {
  shape(item,'file tool status findings change',
    'examples_checked assertions_checked calls_checked duplicates_limited calls_limited checks advice level reason next_step bytes_read read_complete sha256');
  path(item.file);
  text(item.tool,120);
  change(item.change);
  list(item.findings,4096);
  item.findings.forEach(issue);
  requireValid(['passed','findings','removed','incomplete'].includes(item.status));
  requireValid((item.status === 'removed') === (item.change.status === 'removed'));
  requireValid(item.status === 'incomplete' || (item.status === 'findings') === Boolean(item.findings.length));
  if ('level' in item) requireValid(['text','binary'].includes(item.level));
  if ('reason' in item) text(item.reason);
  if ('next_step' in item) text(item.next_step);
  if ('read_complete' in item) requireValid(item.read_complete === true);
  if ('sha256' in item) requireValid(typeof item.sha256 === 'string' && /^[0-9a-f]{64}$/.test(item.sha256));
  for (const key of ['calls_limited','duplicates_limited']) {
    if (key in item) requireValid(typeof item[key] === 'boolean');
  }
  for (const key of ['bytes_read','examples_checked','assertions_checked','calls_checked']) {
    if (key in item) count(item[key]);
  }
  if ('checks' in item) {
    list(item.checks,16);
    item.checks.forEach(check => text(check,120));
  }
  if ('advice' in item) {
    list(item.advice,64);
    item.advice.forEach(issue);
  }
}

function context(c) {
  const keys = 'read eligible calls limited';
  shape(c,keys + ' assertions examples removed_examples','error typescript unparsed sampled base_examples');
  if ('typescript' in c) shape(c.typescript,keys);
  for (const group of c.typescript ? [c,c.typescript] : [c]) {
    count(group.eligible,100000);
    count(group.read,group.eligible);
    count(group.calls);
    requireValid(typeof group.limited === 'boolean' && (group.limited || group.read === group.eligible));
  }
  count(c.examples,128);
  count(c.removed_examples,64);
  count(c.assertions);
  if ('error' in c) text(c.error);
  if ('sampled' in c) requireValid(typeof c.sampled === 'boolean' && c.limited);
  if ('unparsed' in c) {
    list(c.unparsed,2048);
    requireValid(c.limited);
    c.unparsed.forEach(path);
  }
}

function checkExamples(data) {
  const rows = data.context.base_examples;
  if (rows === undefined) return;
  list(rows,64);
  const outcomes = new Map();
  let checked = 0;
  for (const row of rows) {
    shape(row,'case result');
    count(row.case,64,1);
    requireValid(!outcomes.has(row.case) && ['match','mismatch','unknown'].includes(row.result));
    if (row.result === 'unknown') requireValid(data.status === 'incomplete');
    else checked++;
    outcomes.set(row.case,row.result);
  }
  // Proposed examples can reuse base case numbers. They describe a different policy.
  const failures = new Set();
  for (const item of data.files) {
    for (const issue of item.findings) {
      if (issue.rule !== 'LOGIC001') continue;
      count(issue.case,64,1);
      if (issue.problem.startsWith('Proposed example ' + issue.case + ' ')) continue;
      requireValid(issue.problem.startsWith('Base example ' + issue.case + ' ') &&
        outcomes.get(issue.case) === 'mismatch');
      failures.add(issue.case);
    }
  }
  requireValid(checked <= data.context.examples &&
    rows.every(row => row.result !== 'mismatch' || failures.has(row.case)));
}

// scorer/impact.py reports each reachable file once, before its dependents.
function checkImpact(graph,items,unscanned) {
  shape(graph,'roots eligible scanned unresolved limited traces omitted');
  list(graph.roots,items.size);
  const roots = new Set(graph.roots);
  requireValid(roots.size === graph.roots.length);
  const modulePath = /\.(?:py|[cm]?[jt]s|[jt]sx)$/;
  for (const root of roots) requireValid(items.has(root) && modulePath.test(root));
  count(graph.eligible,roots.size ? 100000 : 0);
  count(graph.scanned,Math.min(graph.eligible,512));
  list(graph.traces,Math.min(graph.scanned,40));
  count(graph.omitted,graph.scanned - graph.traces.length);
  const reachable = graph.traces.length + graph.omitted;
  count(graph.unresolved,graph.eligible ? 4096 - reachable : 0);
  requireValid(graph.limited === Boolean(unscanned || graph.omitted || graph.unresolved ||
    graph.scanned < graph.eligible));

  const edges = new Map();
  for (const trace of graph.traces) {
    list(trace,5);
    requireValid(trace.length >= 2);
    shape(trace[0],'file');
    const root = trace[0].file;
    requireValid(roots.has(root));
    for (let i = 1; i < trace.length; i++) {
      const step = trace[i];
      shape(step,'file line');
      path(step.file);
      count(step.line,1e9,1);
      requireValid(!items.has(step.file) && modulePath.test(step.file) &&
        step.file.endsWith('.py') === root.endsWith('.py'));
      const from = trace[i-1].file;
      const prior = edges.get(step.file);
      if (i === trace.length - 1) {
        requireValid(!prior);
        edges.set(step.file,{from,line:step.line});
      } else {
        // A shared prefix must follow the same imports, so it cannot form a cycle.
        requireValid(prior?.from === from && prior.line === step.line);
      }
    }
  }
  requireValid(!graph.omitted || graph.traces.length === 40 || graph.traces.some(trace => trace.length === 5));
}

function checkPage(data,sides,shown) {
  const page = data.page;
  shape(page,'number count size total');
  count(page.total,sides.length === 2 ? 300000 : 200000);
  requireValid(page.count === Math.max(1,Math.ceil(page.total / 512)));
  count(page.number,page.count,1);
  requireValid(page.size === Math.min(512,page.total - (page.number - 1) * 512));
  const omitted = page.total - page.size;
  requireValid(!omitted || data.status === 'incomplete');
  const unavailable = sides.some(s => s.error);
  requireValid(shown <= page.size && (unavailable || shown === page.size));
  for (const s of sides) if (!s.error) requireValid(s.unscanned <= omitted);
  requireValid(unavailable || sides.reduce((n,s) => n + s.unscanned,0) >= omitted);
}

function partial(item) {
  return item && Boolean(item.level || item.calls_limited || item.duplicates_limited ||
    item.status === 'removed' || item.status === 'incomplete' || item.change.sections_omitted);
}

// Reconcile the counters with the actual review. Never trust a top-level pass flag.
function side(data,base,single) {
  const keys = 'base head status limited files';
  oid(data.head);
  requireValid(data.base === base);
  list(data.files,512);
  if ('error' in data) {
    shape(data,keys + ' error');
    text(data.error);
    requireValid(data.status === 'incomplete' && data.limited === true && !data.files.length);
    return new Map();
  }
  shape(data,keys + ' context unscanned removed incomplete_count finding_count',single ? 'page impact' : 'impact');
  const c = data.context;
  context(c);
  count(data.unscanned,200000 - data.files.length);
  requireValid(data.head !== base || !(data.files.length || data.unscanned));
  const items = new Map();
  let findings = 0, missing = 0, removed = 0, examples = 0;
  let limited = Boolean(c.limited || c.typescript?.limited || c.removed_examples);
  for (const item of data.files) {
    file(item);
    requireValid(!items.has(item.file));
    items.set(item.file,item);
    findings += item.findings.length;
    removed += Number(item.status === 'removed');
    missing += Number(item.status === 'incomplete');
    examples += item.examples_checked || 0;
    limited ||= Boolean(item.level || item.calls_limited || item.duplicates_limited || removed);
  }
  count(findings,4096);
  requireValid(data.finding_count === findings && data.incomplete_count === missing &&
    data.removed === removed && data.limited === limited && examples === c.examples);
  const status = missing || data.unscanned || c.error ? 'incomplete' : findings ? 'findings' :
    !items.size ? 'unchanged' : limited ? 'limited' : 'passed';
  requireValid(data.status === status);
  checkExamples(data);
  if ('impact' in data) checkImpact(data.impact,items,data.unscanned);
  return items;
}

function validate(data) {
  oid(data.base);
  const pair = !('head' in data);
  const sides = pair ? [data.left,data.right] : [data];
  const maps = sides.map(s => side(s,data.base,!pair));
  const names = new Set(maps.flatMap(m => [...m.keys()]));
  const labels = new Map();
  if (pair) {
    shape(data,'base status limited identical_heads left right paths','page');
    shape(data.paths,Object.keys(groups).join(' '));
    const same = data.left.head === data.right.head;
    requireValid(data.identical_heads === same && (!same || JSON.stringify(data.left) === JSON.stringify(data.right)));
    for (const [group,paths] of Object.entries(data.paths)) {
      list(paths,names.size);
      for (const name of paths) {
        requireValid(names.has(name) && !labels.has(name));
        const [a,b] = maps.map(m => m.get(name));
        if (a && b) {
          requireValid(['shared_same','shared_different','unknown'].includes(group));
          if (same) requireValid(group === 'shared_same');
          if (group === 'shared_same') requireValid(a.change.status === b.change.status);
          if (group === 'shared_different') requireValid(a.status !== 'removed' || b.status !== 'removed');
        } else {
          const other = a ? data.right : data.left;
          requireValid(group === (other.error || other.unscanned ? 'unknown' : a ? 'left_only' : 'right_only'));
        }
        labels.set(name,group);
      }
    }
    const status = data.paths.unknown.length ? 'incomplete' : states.find(state => sides.some(s => s.status === state));
    requireValid(labels.size === names.size && data.status === status &&
      data.limited === (status === 'incomplete' || sides.some(s => s.limited)));
    if (same) { sides.pop(); maps.pop(); }
  }
  if ('page' in data) checkPage(data,sides,names.size);
  const rows = [...names].map(name => {
    const items = maps.map(m => m.get(name));
    const findings = items.some(item => item?.findings.length);
    const group = labels.get(name);
    const gap = group === 'unknown' || items.some(partial);
    const terms = [name,...items.flatMap(item => item ? item.findings.map(i => i.rule) : [])];
    return {name,items,group,findings,gap,terms:terms.join(' ').toLowerCase()};
  });
  rows.sort((a,b) => b.findings - a.findings || b.gap - a.gap);
  return {data,sides,rows};
}

// JSON.parse accepts duplicate fields. Reject them before using any metadata.
function parse(bytes) {
  const raw = new TextDecoder('utf-8',{fatal:true}).decode(bytes);
  const data = JSON.parse(raw);
  const stack = [];
  for (const match of raw.matchAll(/"(?:[^"\\]|\\.)*"(?:\s*:)?|[{}[\]]/g)) {
    const token = match[0];
    if (token === '{' || token === '[') {
      requireValid(stack.length < 12);
      stack.push(new Set());
    } else if (token === '}' || token === ']') stack.pop();
    else {
      requireValid(token.length <= 3200);
      if (token.endsWith(':')) {
        const key = JSON.parse(token.slice(0,-1));
        const keys = stack[stack.length-1];
        requireValid(!keys.has(key));
        keys.add(key);
      }
    }
  }
  return validate(data);
}

function add(parent,tag,content,style) {
  const node = document.createElement(tag);
  if (content !== undefined) node.textContent = content;
  if (style) node.className = style;
  parent.append(node);
  return node;
}

const quantity = (n,unit) => n + ' ' + unit + (n === 1 ? '' : 's');
const styleFor = status => ({findings:'bad',incomplete:'partial',limited:'partial',passed:'good'})[status] || '';
const labelFor = status => ({findings:'Findings',incomplete:'Incomplete',limited:'Limited',passed:'Passed',unchanged:'Unchanged',removed:'Removed'})[status];
const letter = index => index ? 'B' : 'A';
let model, results, current, generation = 0;

function showImpact(card,graph,unscanned) {
  const panel = add(card,'details');
  add(panel,'summary','Import impact · ' + quantity(graph.traces.length,'potential dependent') + ' shown');
  add(panel,'p',quantity(graph.roots.length,'changed module') + ' · ' + graph.scanned + ' of ' +
    quantity(graph.eligible,'unchanged file') + ' scanned','muted');
  if (graph.traces.length) {
    add(panel,'p','Each file after an arrow imports the previous file at the line shown.','muted');
    for (const trace of graph.traces) {
      add(panel,'code',trace.map(step => step.file + (step.line ? ':' + step.line : '')).join(' ← '));
    }
  }
  if (graph.limited) {
    const reasons = ['Partial import graph'];
    if (unscanned) reasons.push(quantity(unscanned,'changed file') + ' outside this review');
    if (graph.scanned < graph.eligible) reasons.push(quantity(graph.eligible - graph.scanned,'unchanged file') + ' skipped');
    if (graph.unresolved) reasons.push(quantity(graph.unresolved,'unresolved reference'));
    if (graph.omitted) reasons.push(quantity(graph.omitted,'path') + ' omitted');
    add(card,'p',reasons.join(' · '),'warning');
  }
}

function head(data,index) {
  const card = add($('heads'),'section',undefined,'head');
  const row = add(card,'div',undefined,'row');
  add(row,'span',letter(index),'letter');
  add(row,'h2',model.sides.length > 1 ? 'Proposal ' + letter(index) : 'Reviewed revision');
  add(row,'code',data.head.slice(0,8));
  add(row,'span',labelFor(data.status),'tag ' + styleFor(data.status));
  const stats = add(card,'div',undefined,'row facts');
  if (data.error) {
    add(stats,'span','Revision unavailable');
    return;
  }
  for (const [amount,unit] of [[data.files.length,'file'],[data.finding_count,'finding'],[data.context.examples,'example']]) {
    const stat = add(stats,'span');
    add(stat,'b',amount);
    stat.append(unit + (amount === 1 ? '' : 's'));
  }
  if (data.impact) showImpact(card,data.impact,data.unscanned);
}

function warnings() {
  const gaps = $('gaps');
  const messages = [];
  if (model.data.page?.count > 1) messages.push('Check calls across pages using the same commit IDs.');
  model.sides.forEach((side,i) => {
    const parts = [];
    if (side.error) parts.push('revision unavailable');
    if (side.unscanned) parts.push(quantity(side.unscanned,'file') + ' not scanned');
    if (side.incomplete_count) parts.push(quantity(side.incomplete_count,'incomplete file'));
    if (side.removed) parts.push(quantity(side.removed,'deleted file'));
    const c = side.context;
    if (c?.error) parts.push('repository checks incomplete');
    if (c?.removed_examples) parts.push(quantity(c.removed_examples,'removed example'));
    if (c?.limited || c?.typescript?.limited) parts.push('limited caller context');
    if (side.files.some(item => item.level || item.calls_limited || item.duplicates_limited)) parts.push('partial file checks');
    if (side.files.some(item => item.change.sections_omitted)) parts.push('some diff sections omitted');
    if (parts.length) messages.push((model.sides.length > 1 ? 'Proposal ' + letter(i) + ' · ' : '') + parts.join(', '));
  });
  const unknown = model.data.paths?.unknown.length;
  if (unknown) messages.push(quantity(unknown,'path') + ' with unknown overlap');
  gaps.hidden = !messages.length;
  if (messages.length) {
    add(gaps,'strong','Coverage gaps · Verify these changes manually');
    for (const message of messages) add(gaps,'p',message);
  }
}

function showExamples(demo) {
  const panel = $('examples');
  const sides = model.sides.map(s => new Map((s.context?.base_examples || []).map(row => [row.case,row.result])));
  const ids = [...new Set(sides.flatMap(s => [...s.keys()]))].sort((a,b) => a - b);
  if (!ids.length) return;
  panel.hidden = false;
  panel.open = ids.length <= 6;
  const failures = ids.filter(id => sides.some(s => s.get(id) === 'mismatch')).length;
  add(panel,'summary','Base examples · ' + ids.length + (failures ? ' · ' + failures + ' with a mismatch' : ''));
  const table = add(panel,'table');
  add(table,'caption',demo ? 'Predicted results for €49.99 (case 2), €50 (case 3) and €50.01 (case 4).' :
    'Predicted results for cases in the base revision of anti-slop.contracts.json.');
  const header = add(add(table,'thead'),'tr');
  add(header,'th','Case').scope = 'col';
  sides.forEach((s,i) => {
    add(header,'th',sides.length > 1 ? 'Proposal ' + letter(i) : 'Result').scope = 'col';
  });
  const body = add(table,'tbody');
  const labels = {match:'Match',mismatch:'Mismatch',unknown:'Unknown'};
  const styles = {match:'good',mismatch:'bad',unknown:'partial'};
  for (const id of ids) {
    const row = add(body,'tr');
    add(row,'th',String(id)).scope = 'row';
    for (const side of sides) {
      const result = side.get(id);
      add(row,'td',labels[result] || 'Not checked',styles[result] || 'muted');
    }
  }
}

function evidence(parent,finding,advice = false) {
  const box = add(parent,'div',undefined,'evidence ' + (advice ? 'partial' : 'bad'));
  add(box,'div',(advice ? 'Suggestion · ' : '') + finding.rule + ' · line ' + finding.line,'rule');
  add(box,'p',finding.problem);
  add(box,'p',finding.fix);
  for (const key of locations) {
    const loc = finding[key];
    if (loc) add(box,'div',key + ' · ' + loc.file + ' · line ' + loc.line,'rule');
  }
}

// A single path can contain the entire 4,096-finding budget on each side.
// Keep all findings searchable while mounting only one range per proposal.
function showFindings(cell,findings,index) {
  const size = 50;
  if (findings.length <= size) {
    findings.forEach(f => evidence(cell,f));
    return;
  }
  const label = add(cell,'label','Findings','row check');
  const picker = add(label,'select');
  const subject = model.sides.length > 1 ? ' for proposal ' + letter(index) : '';
  picker.setAttribute('aria-label','Finding range' + subject);
  for (let start = 0; start < findings.length; start += size) {
    const end = Math.min(start + size,findings.length);
    add(picker,'option',(start + 1) + '–' + end + ' of ' + findings.length);
  }
  const query = $('search').value.toLowerCase().trim();
  const match = query ? findings.findIndex(f => f.rule.toLowerCase().includes(query)) : -1;
  if (match >= 0) picker.selectedIndex = Math.floor(match / size);
  const rows = add(cell,'div');
  picker.onchange = () => {
    const start = picker.selectedIndex * size;
    rows.replaceChildren();
    findings.slice(start,start + size).forEach(f => evidence(rows,f));
  };
  picker.onchange();
}

function pane(grid,item,index,unknown) {
  const cell = add(grid,'section',undefined,'pane');
  const row = add(cell,'div',undefined,'row');
  add(row,'h3',model.sides.length > 1 ? 'Proposal ' + letter(index) : 'Review');
  if (!item) {
    add(cell,'p',unknown ? 'No result available for this path.' : 'No change to this path.','summary');
    return;
  }
  const c = item.change;
  add(row,'span',c.status + (c.line ? ' · line ' + c.line : ''));
  if ('added' in c) {
    add(row,'span','+' + c.added,'plus');
    add(row,'span','−' + c.removed,'minus');
  }
  add(cell,'p',c.summary,'summary');
  const checks = [item.tool,...(item.checks || [])];
  for (const [key,label] of [['examples_checked','example'],['calls_checked','call'],['assertions_checked','assertion']]) {
    if (item[key]) checks.push(quantity(item[key],label) + ' checked');
  }
  add(cell,'p',checks.join(' · '),'muted');
  if (partial(item)) {
    const box = add(cell,'div',undefined,'evidence partial');
    add(box,'strong',item.status === 'incomplete' ? 'Incomplete review' : 'Limited coverage');
    if (item.reason) add(box,'p',item.reason);
    if (item.next_step) add(box,'p',item.next_step);
    if (item.level) add(box,'p',item.level === 'binary' ? 'Only binary metadata checked.' : 'Text checks only.');
    if (item.calls_limited || item.duplicates_limited) add(box,'p','Some calls or duplicates were outside the review.');
    if (c.sections_omitted) add(box,'p',quantity(c.sections_omitted,'section') + ' omitted.');
  }
  if (!item.findings.length && !partial(item)) {
    const box = add(cell,'div',undefined,'evidence good');
    add(box,'strong','No findings reported');
    add(box,'p','Check the behavior with a regression test before merging.');
  }
  showFindings(cell,item.findings,index);
  for (const hint of item.advice || []) evidence(cell,hint,true);
  const check = add(cell,'div',undefined,'check');
  add(check,'h4','What to test');
  add(check,'p',c.check);
  if (c.sections?.length) {
    const details = add(cell,'details');
    add(details,'summary',quantity(c.sections.length,'diff section'));
    for (const part of c.sections) {
      add(details,'code','−' + part.old_start + ' +' + part.new_start);
      add(details,'p',part.summary + ' ' + part.check);
    }
  }
}

function select(index) {
  current = index;
  $('paths').selectedIndex = index;
  $('prev').disabled = index <= 0;
  $('next').disabled = index >= results.length - 1;
  const detail = $('detail');
  detail.replaceChildren();
  const chosen = results[index];
  if (!chosen) {
    add(detail,'p',model.rows.length ? 'No matches. Change the search or filter.' : 'No changed files available to display.','empty');
    return;
  }
  const title = add(detail,'div',undefined,'row file');
  add(title,'span',chosen.name);
  if (chosen.group) add(title,'span',groups[chosen.group],'tag');
  const grid = add(detail,'div',undefined,'columns');
  chosen.items.forEach((item,i) => pane(grid,item,i,chosen.group === 'unknown'));
}

function filter() {
  if (!model) return;
  const query = $('search').value.toLowerCase().trim();
  const mode = $('filter').value;
  results = model.rows.filter(row => row.terms.includes(query) && (mode === 'all' ||
    mode === 'findings' && row.findings || mode === 'limited' && row.gap ||
    mode === 'different' && row.group === 'shared_different' || mode === 'only' && row.group?.endsWith('_only')));
  $('count').textContent = results.length + ' of ' + model.rows.length;
  $('chooser').hidden = results.length < 2;
  $('paths').replaceChildren();
  results.forEach(row => add($('paths'),'option',row.name));
  select(0);
}

function clear() {
  generation++;
  model = results = null;
  for (const id of ['detail','paths','heads','gaps','examples','revision','error','count']) $(id).replaceChildren();
  $('examples').hidden = true;
  $('file').value = $('search').value = '';
  $('filter').value = 'all';
  $('review').hidden = $('error').hidden = $('clear').hidden = true;
  $('demo').hidden = false;
  $('source').textContent = 'Local review';
  $('title').textContent = 'Open a comparison';
  $('subtitle').textContent = 'Choose a JSON report from slop-code compare or drop one here. Up to 2 MiB.';
}

function render(report,demo = false) {
  model = report;
  const pair = model.sides.length === 2;
  $('source').textContent = demo ? 'Example report' : 'Local report';
  $('revision').textContent = 'Base ' + model.data.base.slice(0,8);
  const page = model.data.page;
  if (page) $('revision').append(' · Page ' + page.number + ' of ' + page.count);
  $('title').textContent = demo ? 'Free shipping at €50' : pair ? 'Compare proposals' : 'Review changes';
  $('subtitle').textContent = demo ? 'Both proposals edit the shipping rule. Only A fails the example at exactly €50.' :
    model.data.identical_heads ? 'Identical revisions. Showing the review once.' :
    pair && model.data.status === 'incomplete' ? 'Only reviewed paths are shown. Some differences may be missing.' :
    pair ? quantity(model.data.paths.shared_different.length,'shared path') + ' with different results. Check both versions below.' :
    'Review the changes, findings and suggested tests for this revision.';
  $('demo').hidden = demo;
  $('review').hidden = $('clear').hidden = false;
  for (const option of $('filter').options) option.disabled = !pair && ['different','only'].includes(option.value);
  warnings();
  model.sides.forEach(head);
  showExamples(demo);
  filter();
}

async function openFiles(files) {
  const file = files[0];
  const single = files.length === 1;
  clear();
  const ticket = generation;
  try {
    requireValid(single && file.size > 0 && file.size <= limit);
    const bytes = await file.arrayBuffer();
    if (ticket === generation) render(parse(bytes));
  } catch {
    if (ticket !== generation) return;
    clear();
    $('error').textContent = 'Could not open this report. Choose one valid slop-code compare --json file up to 2 MiB.';
    $('error').hidden = false;
  }
}

$('open').onclick = () => $('file').click();
$('file').onchange = event => openFiles(event.target.files);
$('clear').onclick = clear;
$('search').oninput = filter;
$('filter').onchange = filter;
$('paths').onchange = () => select($('paths').selectedIndex);
$('prev').onclick = () => select(current - 1);
$('next').onclick = () => select(current + 1);
window.addEventListener('dragover',event => event.preventDefault());
window.addEventListener('pagehide',clear);

// Check the encoded dimensions before asking the browser to allocate a bitmap.
function jpegSize(view) {
  let pos = 2;
  while (pos < view.byteLength) {
    if (view.getUint8(pos++) !== 0xff) break;
    while (view.getUint8(pos) === 0xff) pos++;
    const marker = view.getUint8(pos++);
    const size = view.getUint16(pos);
    if (size < 2 || pos + size > view.byteLength || marker === 0xda || marker === 0xd9) break;
    if ([0xc0,0xc1,0xc2].includes(marker) && size >= 8) {
      return [view.getUint16(pos + 5),view.getUint16(pos + 3)];
    }
    pos += size;
  }
  throw new Error('Missing JPEG frame');
}

function imageSize(bytes,type) {
  const view = new DataView(bytes);
  const word = pos => view.getUint32(pos);
  if (type === 'image/png' && word(0) === 0x89504e47 && word(4) === 0x0d0a1a0a &&
      word(8) === 13 && word(12) === 0x49484452) {
    return [word(16),word(20)];
  }
  if (type === 'image/jpeg' && view.getUint16(0) === 0xffd8) return jpegSize(view);
  if (type === 'image/webp' && word(0) === 0x52494646 && word(8) === 0x57454250) {
    const chunk = word(12);
    if (chunk === 0x56503858 && !(view.getUint8(20) & 2)) { // VP8X, single frame
      return [1 + (view.getUint32(23,true) >>> 8),1 + (view.getUint32(26,true) >>> 8)];
    }
    if (chunk === 0x5650384c && view.getUint8(20) === 0x2f) { // VP8L
      const bits = view.getUint32(21,true);
      return [1 + (bits & 0x3fff),1 + ((bits >>> 14) & 0x3fff)];
    }
    if (chunk === 0x56503820 && (word(22) & 0xffffff) === 0x9d012a) { // VP8
      return [view.getUint16(26,true) & 0x3fff,view.getUint16(28,true) & 0x3fff];
    }
  }
  throw new Error('Unsupported image');
}

function pixelDiff(before,after) {
  const map = new ImageData(before.width,before.height);
  const left = new Uint32Array(before.data.buffer);
  const right = new Uint32Array(after.data.buffer);
  let changed = 0;
  for (let i = 0; i < left.length; i++) {
    const offset = i * 4;
    if (left[i] !== right[i]) {
      changed++;
      map.data[offset] = 215;
      map.data[offset + 1] = 33;
      map.data[offset + 2] = 82;
    } else {
      const pale = 255 - (255 - before.data[offset + 1]) * before.data[offset + 3] / 1020;
      map.data[offset] = map.data[offset + 1] = map.data[offset + 2] = pale;
    }
    map.data[offset + 3] = 255;
  }
  const percent = changed * 100 / left.length;
  const rate = percent > 0 && percent < 0.01 ? '<0.01' :
    percent > 99.99 && percent < 100 ? '>99.99' : percent.toFixed(2);
  return {map,summary:changed.toLocaleString('en-US') + ' of ' + left.length.toLocaleString('en-US') +
    ' pixels changed · ' + rate + '%'};
}

function setupScreenshots() {
  const panel = $('screenshots'), canvas = $('pixels'), guide = $('guide');
  const before = $('before'), after = $('after'), slider = $('divider'), diff = $('diff');
  const status = $('shot-status');
  const slots = new Map();
  let map;

  function resetView() {
    map = null;
    canvas.width = canvas.height = 0;
    canvas.removeAttribute('aria-label');
    $('preview').hidden = diff.hidden = true;
    diff.setAttribute('aria-pressed','false');
    slider.value = '50';
    status.textContent = '';
    status.className = '';
  }

  function discard() {
    slots.clear();
    before.value = after.value = '';
    resetView();
  }

  function draw() {
    if (!map) return;
    const highlights = diff.getAttribute('aria-pressed') === 'true';
    const split = Math.round(canvas.width * slider.valueAsNumber / 100);
    const context = canvas.getContext('2d');
    $('split').hidden = highlights;
    guide.setAttribute('visibility',highlights || !split || split === canvas.width ? 'hidden' : 'visible');
    if (highlights) {
      context.putImageData(map,0,0);
      canvas.setAttribute('aria-label','Changed pixels in red over a faded screenshot');
      return;
    }
    const position = slider.value + '%';
    const label = position + ' before, ' + (100 - slider.valueAsNumber) + '% after';
    slider.setAttribute('aria-valuetext',label);
    canvas.setAttribute('aria-label','Screenshot split, ' + label);
    for (const line of guide.children) {
      line.setAttribute('x1',position);
      line.setAttribute('x2',position);
    }
    if (split) context.putImageData(slots.get(before).pixels,0,0,0,0,split,canvas.height);
    if (split < canvas.width) context.putImageData(slots.get(after).pixels,0,0,split,0,canvas.width - split,canvas.height);
  }

  function compare() {
    const left = slots.get(before)?.pixels, right = slots.get(after)?.pixels;
    if (!left || !right) {
      status.textContent = 'Choose the ' + (left ? 'After' : 'Before') + ' screenshot to compare.';
      return;
    }
    if (left.width !== right.width || left.height !== right.height) {
      status.className = 'minus';
      status.textContent = 'Sizes differ. Before is ' + left.width + ' × ' + left.height +
        ' and After is ' + right.width + ' × ' + right.height + '. Choose matching dimensions.';
      return;
    }
    const result = pixelDiff(left,right);
    map = result.map;
    canvas.width = left.width;
    canvas.height = left.height;
    status.textContent = result.summary;
    diff.hidden = $('preview').hidden = false;
    draw();
  }

  async function load(input) {
    resetView();
    const file = input.files[0];
    const slot = {};
    slots.set(input,slot);
    if (!file) return;
    status.textContent = 'Reading screenshot…';
    let message = 'Choose a valid PNG, JPEG or WebP screenshot.';
    try {
      if (file.size > 8 * 1024 * 1024) {
        message = 'Choose a screenshot up to 8 MiB.';
        throw new Error();
      }
      const bytes = await file.arrayBuffer();
      if (slots.get(input) !== slot) return;
      const [width,height] = imageSize(bytes,file.type);
      if (!width || !height || width > 4096 || height > 4096 || width * height > 4000000) {
        message = 'Use at most 4 million pixels and 4,096 px per side.';
        throw new Error();
      }
      const bitmap = await createImageBitmap(new Blob([bytes],{type:file.type}));
      const surface = document.createElement('canvas');
      try {
        if (slots.get(input) !== slot) return;
        if (!(bitmap.width === width && bitmap.height === height ||
              bitmap.width === height && bitmap.height === width)) throw new Error();
        surface.width = bitmap.width;
        surface.height = bitmap.height;
        const context = surface.getContext('2d');
        context.drawImage(bitmap,0,0);
        slot.pixels = context.getImageData(0,0,surface.width,surface.height);
      } finally {
        bitmap.close();
        surface.width = surface.height = 0;
      }
      compare();
    } catch {
      if (slots.get(input) !== slot) return;
      slots.delete(input);
      input.value = '';
      resetView();
      status.className = 'minus';
      status.textContent = message;
    }
  }

  // A dropped screenshot should never replace the active JSON report.
  window.addEventListener('drop',event => {
    event.preventDefault();
    const files = event.dataTransfer.files;
    if (!files.length) return;
    if (!files[0].type.startsWith('image/')) {
      openFiles(files);
      return;
    }
    panel.open = true;
    const target = event.target.closest?.('label')?.control;
    const input = target === before || target === after ? target : before.files.length ? after : before;
    input.focus();
    if (files.length > 2) {
      discard();
      status.textContent = 'Choose at most two screenshots.';
      return;
    }
    const inputs = files.length === 2 ? [before,after] : [input];
    inputs.forEach((field,index) => {
      const transfer = new DataTransfer();
      transfer.items.add(files[index]);
      field.files = transfer.files;
      load(field);
    });
  });
  before.onchange = () => load(before);
  after.onchange = () => load(after);
  slider.oninput = draw;
  canvas.onpointerdown = event => {
    if (!event.isPrimary || event.button !== 0 || $('split').hidden) return;
    canvas.setPointerCapture(event.pointerId);
    drag(event);
  };
  function drag(event) {
    if (!canvas.hasPointerCapture(event.pointerId) || !map || $('split').hidden) return;
    const rect = canvas.getBoundingClientRect();
    slider.value = Math.round(100 * (event.clientX - rect.left) / rect.width);
    draw();
  }
  canvas.onpointermove = drag;
  diff.onclick = () => {
    diff.setAttribute('aria-pressed',String(diff.getAttribute('aria-pressed') !== 'true'));
    draw();
  };
  $('remove-shots').onclick = discard;
  panel.ontoggle = () => { if (!panel.open) discard(); };
  $('clear').addEventListener('click',discard);
  window.addEventListener('pagehide',discard);
  const reveal = () => {
    if (location.hash === '#screenshots') {
      panel.open = true;
      panel.querySelector('summary').focus();
    }
  };
  window.addEventListener('hashchange',reveal);
  reveal();
}

setupScreenshots();

// Bundled copy of examples/console/shipping.json for offline viewing.
const example = {
  "base": "452353459df57afb57450209e79a896b752cf245",
  "status": "findings",
  "limited": false,
  "identical_heads": false,
  "paths": {
    "shared_different": [
      "examples/pr-review/checkout/shipping.ts"
    ],
    "shared_same": [],
    "left_only": [],
    "right_only": [],
    "unknown": []
  },
  "left": {
    "base": "452353459df57afb57450209e79a896b752cf245",
    "head": "d8aafa025456493389ac5db1ff181ab4a6fffb5d",
    "status": "findings",
    "limited": false,
    "context": {
      "read": 0,
      "eligible": 0,
      "calls": 0,
      "assertions": 0,
      "examples": 3,
      "removed_examples": 0,
      "limited": false,
      "typescript": {
        "read": 1,
        "eligible": 1,
        "calls": 0,
        "limited": false
      },
      "base_examples": [
        {
          "case": 2,
          "result": "match"
        },
        {
          "case": 3,
          "result": "mismatch"
        },
        {
          "case": 4,
          "result": "match"
        }
      ]
    },
    "files": [
      {
        "file": "examples/pr-review/checkout/shipping.ts",
        "tool": "oxlint",
        "status": "findings",
        "findings": [
          {
            "rule": "LOGIC001",
            "name": "business-example",
            "line": 5,
            "column": 3,
            "problem": "Base example 3 returns the opposite Boolean result.",
            "fix": "Compare the expression with the expected result and test both sides of the boundary.",
            "reference": null,
            "case": 3
          }
        ],
        "checks": [
          "Tree-sitter literal returns"
        ],
        "examples_checked": 3,
        "change": {
          "status": "modified",
          "summary": "A comparison now excludes equality.",
          "check": "Test one value below the threshold, one at it and one above it.",
          "added": 1,
          "removed": 1,
          "line": 5,
          "hunks": 1
        }
      }
    ],
    "removed": 0,
    "unscanned": 0,
    "incomplete_count": 0,
    "finding_count": 1
  },
  "right": {
    "base": "452353459df57afb57450209e79a896b752cf245",
    "head": "68977b91450831bfa1f76c990b5d6ecc5aea22c7",
    "status": "passed",
    "limited": false,
    "context": {
      "read": 0,
      "eligible": 0,
      "calls": 0,
      "assertions": 0,
      "examples": 3,
      "removed_examples": 0,
      "limited": false,
      "typescript": {
        "read": 1,
        "eligible": 1,
        "calls": 0,
        "limited": false
      },
      "base_examples": [
        {
          "case": 2,
          "result": "match"
        },
        {
          "case": 3,
          "result": "match"
        },
        {
          "case": 4,
          "result": "match"
        }
      ]
    },
    "files": [
      {
        "file": "examples/pr-review/checkout/shipping.ts",
        "tool": "oxlint",
        "status": "passed",
        "findings": [],
        "checks": [
          "Tree-sitter literal returns"
        ],
        "examples_checked": 3,
        "change": {
          "status": "modified",
          "summary": "Changed a source file.",
          "check": "Compare the affected behavior on a normal input and a failing one.",
          "added": 1,
          "removed": 0,
          "hunks": 1
        }
      }
    ],
    "removed": 0,
    "unscanned": 0,
    "incomplete_count": 0,
    "finding_count": 0
  }
};
$('demo').onclick = () => {
  clear();
  render(validate(example),true);
};
$('demo').click();
