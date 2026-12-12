// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
// A downloaded editor has no sibling pages. Keep its header links usable
// without making any requests until the reader chooses to follow one.
if (location.protocol === 'file:') {
  const canonical = document.querySelector('link[rel="canonical"]').href;
  for (const link of document.querySelectorAll('.mast a[href^="../"]')) {
    link.href = new URL(link.getAttribute('href'), canonical).href;
  }
}

const $ = id => document.getElementById(id);
const bundle = JSON.parse($('data').textContent);
const editor = $('draft'), marks = $('marks'), domain = $('domain');
const all = Object.entries(bundle).flatMap(([area, group]) =>
  group.rules.map(rule => ({...rule, area})));
const byId = new Map(all.map(rule => [rule.id, rule]));
let tab = 'hits', current = null, baseline = null, saved = null;
let worker, timer, timeout, demo = true;
const draftLimit = 100000;
let fileRequest = 0;
const t = key => labels[key];
const display = rule => [rule.title, rule.why];
const findings = result => result ? result.findings.concat(result.notices) : [];
const number = n => n.toLocaleString('en', {minimumFractionDigits:1, maximumFractionDigits:1});
const count = (n, unit) => n + ' ' + t(n === 1 ? unit.slice(0, -1) : unit);

function node(tag, value, cls) {
  const el = document.createElement(tag);
  if (value !== undefined) el.textContent = value;
  if (cls) el.className = cls;
  return el;
}

function areaName(area) {
  if (area.startsWith('writing') && area !== 'writing-any') {
    const code = area.split('-')[1] || 'en';
    const name = typeof Intl.DisplayNames === 'function'
      ? new Intl.DisplayNames('en', {type:'language'}).of(code) : code;
    return t('writing') + ' · ' + name;
  }
  return labels[area] ? t(area) : area;
}

function loadDomains() {
  const selected = 'writing';
  domain.replaceChildren();
  const names = Object.keys(bundle).map(area => [area, areaName(area)]);
  names.sort(([a,x],[b,y]) => Number(b.startsWith('writing')) - Number(a.startsWith('writing'))
    || x.localeCompare(y,'en'));
  for (const [area, name] of names) domain.add(new Option(name, area));
  domain.value = selected;
}

function syncMarks() {
  marks.style.width = editor.clientWidth + 'px';
  marks.scrollTop = editor.scrollTop;
  marks.scrollLeft = editor.scrollLeft;
}

function underline() {
  const text = editor.value;
  const ranges = findings(current).flatMap(row => row.examples).sort((a,b) => a.start-b.start);
  let pos = 0;
  marks.replaceChildren();
  for (const {start,end} of ranges) {
    if (end <= pos) continue;
    if (start > pos) marks.append(text.slice(pos,start));
    marks.append(node('mark', text.slice(Math.max(start,pos),end)));
    pos = end;
  }
  marks.append(text.slice(pos) + (text.endsWith('\n') ? '\n' : ''));
  syncMarks();
}

function focusHit(example) {
  editor.focus();
  editor.setSelectionRange(example.start, example.end);
  // Selection alone does not scroll a textarea in every browser.
  const text = document.createTreeWalker(marks, NodeFilter.SHOW_TEXT);
  let offset = example.start;
  while (text.nextNode()) {
    if (offset < text.currentNode.length) {
      const cursor = new Range();
      cursor.setStart(text.currentNode, offset);
      cursor.collapse(true);
      editor.scrollTop += cursor.getBoundingClientRect().top - editor.getBoundingClientRect().top
        - editor.clientHeight / 3;
      syncMarks();
      break;
    }
    offset -= text.currentNode.length;
  }
}

function ruleRow(rule, hit, suffix) {
  const [title, why] = display(rule);
  const el = node('details'), summary = node('summary'), body = node('div', undefined, 'body');
  el.dataset.id = rule.id;
  summary.append(node('span', rule.id, 'id'), node('span', title), node('span', suffix, 'qty'));
  el.append(summary,body);
  for (const example of hit?.examples || []) {
    const btn = node('button', 'L' + example.line + ' · ' + example.text, 'text-action');
    btn.dir = 'auto';
    btn.onclick = () => focusHit(example);
    body.append(btn);
  }
  body.append(node('p', why));
  for (const [key, value] of [['match',rule.should_match[0]], ['pass',rule.should_not_match[0]]]) {
    const p = node('p', t(key) + ' · ');
    const quote = node('code', value);
    quote.dir = 'auto';
    p.append(quote);
    body.append(p);
  }
  const weights = rule.scored === false ? t('notice')
    : t('weight') + ' ' + (rule.weight ?? 1) + ' · ' + t('allowance') + ' ' + (rule.allowance || 0);
  const unit = bundle[rule.area].unit;
  body.append(node('p', rule.scored === false ? weights :
    weights + ' / ' + (unit === 'words' ? '1000' : '100') + ' ' + t(unit), 'small'));
  body.append(node('p', t('sources') + ' · ' + rule.sources.join(', '), 'small'));
  const anchor = node('a', t('ruleLink') + ' ' + rule.id, 'text-action');
  anchor.href = '#' + rule.id;
  const copy = node('button', 'Copy rule link', 'text-action');
  copy.onclick = async () => {
    const url = 'https://davmunrey.github.io/anti-slop-index/review/#' + rule.id;
    try {
      await navigator.clipboard.writeText(url);
      copy.textContent = 'Link copied';
    } catch { window.prompt('Copy the public link to this rule', url); }
  };
  const links = node('div', undefined, 'rule-links');
  links.append(anchor,copy);
  body.append(links);
  return el;
}

function showRows() {
  const list = $('list');
  const opened = new Set(Array.from(list.querySelectorAll('details[open]'), el => el.dataset.id));
  const top = list.scrollTop;
  const rows = document.createDocumentFragment();
  const hits = new Map(findings(current).map(row => [row.id, row]));
  $('searchBox').hidden = tab !== 'catalog';
  for (const id of ['hits','diff','catalog']) $(id).setAttribute('aria-pressed', id === tab);
  if (tab === 'catalog') {
    const q = $('search').value.trim().toLowerCase();
    const filtered = all.filter(rule => [rule.id, rule.title, display(rule)[0], rule.area,
      ...rule.sources].some(value => value.toLowerCase().includes(q)));
    $('nRules').textContent = filtered.length + ' / ' + all.length;
    for (const rule of filtered) rows.append(ruleRow(rule, hits.get(rule.id), rule.area));
  } else if (current && tab === 'diff' && saved) {
    const old = new Map(findings(saved).map(row => [row.id,row.hits]));
    for (const id of new Set([...old.keys(), ...hits.keys()])) {
      const a = old.get(id) || 0, b = hits.get(id)?.hits || 0;
      if (a !== b) rows.append(ruleRow(byId.get(id), hits.get(id), a + ' → ' + b));
    }
    if (!rows.childNodes.length) rows.append(node('p', t('noChange')));
  } else if (current) {
    for (const hit of hits.values()) {
      const prefix = hit.weighted === undefined ? t('notice') + ' · ' : '';
      rows.append(ruleRow(byId.get(hit.id), hit, prefix + count(hit.hits,'hits')));
    }
    if (!hits.size) rows.append(node('p', t(editor.value.trim() ? 'none' : 'empty')));
  }
  rows.querySelectorAll('details').forEach(el => el.open = opened.has(el.dataset.id));
  list.replaceChildren(rows);
  list.scrollTop = top;
}

function render(status = '') {
  $('summary').textContent = current ? t('score') + ' ' + number(current.score)
    + ' · ' + count(findings(current).reduce((n,f) => n + f.hits,0),'hits') : status;
  $('count').textContent = current ? count(current.size,current.unit) : '';
  $('quickScore').textContent = current ? t('score') + ' ' + number(current.score) : '';
  $('delta').hidden = !saved || !current;
  $('delta').textContent = saved && current
    ? t('score') + ' ' + number(saved.score) + ' → ' + number(current.score) +
      ' · ' + saved.size + ' → ' + count(current.size,current.unit) : '';
  $('pin').hidden = baseline !== null;
  $('pin').disabled = !current || !editor.value.trim();
  $('card').disabled = $('export').disabled = !current;
  for (const id of ['diff','restore','drop']) $(id).hidden = baseline === null;
  underline();
  showRows();
}

function cancel() {
  clearTimeout(timer);
  clearTimeout(timeout);
  if (worker) worker.terminate();
  worker = null;
}

function failed(key) {
  cancel();
  $('alert').textContent = t(key);
  current = null;
  render();
}

// Avoid changing the textarea value while typing. Map NFC offsets back to the
// original string when a paste contains decomposed accents or Hangul jamo.
function originalOffsets(result, original) {
  if (original.normalize('NFC') === original) return;
  // Walk the two strings in canonical decomposition units. Only hits need
  // a mapping, so even a long draft never allocates one entry per character.
  const text = original.normalize('NFC');
  const offsets = findings(result).flatMap(row => row.examples.flatMap(example =>
    ['start','end'].map(key => ({example,key,at:example[key]})))).sort((a,b) => a.at-b.at);
  let i = 0, j = 0, target = 0, length = 0;
  for (const {example,key,at} of offsets) {
    target += text.slice(i,at).normalize('NFD').length;
    i = at;
    while (length < target && j < original.length) {
      const part = String.fromCodePoint(original.codePointAt(j));
      length += part.normalize('NFD').length;
      j += part.length;
    }
    example[key] = j;
  }
}

function check(delay = 0) {
  cancel();
  // Input, rule changes and loading another draft supersede a pending file read.
  fileRequest++;
  $('fileAlert').textContent = '';
  resetPreview();
  // Keep the draft and its highlight layer in the same typeface.
  editor.parentElement.classList.toggle('source', bundle[domain.value].unit === 'lines');
  current = null;
  $('alert').textContent = '';
  if (editor.value.length > draftLimit) return failed('large');
  // A new task supersedes the last one. Disable export until its result arrives.
  $('pin').disabled = $('card').disabled = $('export').disabled = true;
  $('summary').textContent = t('wait');
  $('count').textContent = $('quickScore').textContent = '';
  $('delta').hidden = true;
  marks.replaceChildren();
  $('list').replaceChildren();
  timer = setTimeout(() => {
    const area = domain.value, draft = editor.value;
    const source = JSON.parse($('worker').textContent);
    const url = URL.createObjectURL(new Blob([source], {type:'text/javascript'}));
    try {
      const job = worker = new Worker(url);
      const send = text => job.postMessage({text,domain:area,rules:bundle[area]});
      let first = baseline !== null && saved?.domain !== area;
      job.onmessage = ({data}) => {
        if (worker !== job) return;
        if (first) {
          saved = data;
          first = false;
          send(draft);
          return;
        }
        cancel();
        originalOffsets(data, draft);
        current = data;
        render();
      };
      job.onerror = () => { if (worker === job) failed('error'); };
      timeout = setTimeout(() => failed('slow'), 5000);
      send(first ? baseline : draft);
    } catch { failed('error'); }
    finally { URL.revokeObjectURL(url); }
  },delay);
}

function edit(value, isDemo = false) {
  demo = isDemo;
  editor.value = value;
  editor.scrollTop = 0;
  tab = 'hits';
  check();
}

// Decode bytes strictly. TextDecoder removes the optional UTF-8 BOM, and the
// textarea uses LF line endings. Count exactly what the editor will receive.
async function openDraft(files) {
  const request = ++fileRequest;
  const alert = $('fileAlert');
  alert.textContent = '';
  const reject = key => { if (fileRequest === request) alert.textContent = t(key); };
  if (files.length !== 1 || !/\.(md|mdx|txt)$/i.test(files[0].name)) return reject('fileType');
  const file = files[0];
  // Three bytes per UTF-16 unit is the largest possible UTF-8 encoding, plus BOM.
  if (file.size > 3 * draftLimit + 3) return reject('fileLarge');
  let bytes, text;
  try {
    bytes = await file.arrayBuffer();
  } catch { return reject('fileRead'); }
  if (request !== fileRequest) return;
  try {
    text = new TextDecoder('utf-8', {fatal:true}).decode(bytes).replace(/\r\n?/g, '\n');
  } catch { return reject('fileEncoding'); }
  if (/[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f-\x9f]/.test(text)) return reject('fileEncoding');
  if (text.length > draftLimit) return reject('fileLarge');
  if (!text.trim()) return reject('fileEmpty');
  if (editor.value && !demo && !confirm(t('replaceFile'))) return;
  edit(text);
}

const picker = $('localFile');
$('openFile').onclick = () => picker.click();
picker.onchange = () => {
  const files = Array.from(picker.files);
  picker.value = ''; // Release the filename and allow selecting the same file again.
  if (files.length) openDraft(files);
};

// Keep native text drops. Prevent a file dropped outside the draft from navigating away.
for (const type of ['dragover', 'drop']) {
  document.addEventListener(type, event => {
    const transfer = event.dataTransfer;
    if (!transfer?.types.includes('Files')) return;
    event.preventDefault();
    const target = event.target === editor;
    if (type === 'dragover') {
      transfer.dropEffect = target ? 'copy' : 'none';
      editor.parentElement.classList.toggle('drop-target', target);
    } else {
      editor.parentElement.classList.remove('drop-target');
      if (target) openDraft(Array.from(transfer.files));
    }
  });
}
editor.ondragleave = () => editor.parentElement.classList.remove('drop-target');

function exampleText() {
  return samples[domain.value]?.draft || bundle[domain.value].rules.slice(0,3)
    .map(rule => rule.should_match[0]).join('\n\n');
}

// The preview is read-only. Never put its content in the textarea, baseline or reports.
function availableEdit() {
  const sample = samples[domain.value];
  return demo && baseline === null && editor.value === sample?.draft ? sample : null;
}

function resetPreview() {
  const available = !!availableEdit();
  $('sample').hidden = available;
  $('previewEdit').hidden = !available;
  $('previewEdit').textContent = 'Show edit';
  $('previewEdit').setAttribute('aria-expanded', 'false');
  $('revision').hidden = true;
}

$('previewEdit').onclick = () => {
  const sample = availableEdit();
  if (!sample || !$('revision').hidden) return resetPreview();
  $('revisionStats').textContent = sample.comparison;
  $('revisionText').textContent = sample.revision;
  $('revisionNote').textContent = sample.note;
  $('revision').hidden = false;
  $('previewEdit').textContent = 'Hide edit';
  $('previewEdit').setAttribute('aria-expanded', 'true');
};

$('sample').onclick = () => {
  if (!editor.value || demo || confirm(t('replace'))) edit(exampleText(), true);
};
$('clear').onclick = () => {
  if (!editor.value || demo || confirm(t('discard'))) {
    edit('');
    editor.focus();
  }
};
$('pin').onclick = () => {
  demo = false;
  baseline = editor.value;
  saved = current;
  resetPreview();
  render();
};
$('restore').onclick = () => {
  if (editor.value === baseline || confirm(t('overwrite'))) edit(baseline);
};
$('drop').onclick = () => {
  if (!confirm(t('dropConfirm'))) return;
  saved = baseline = null;
  if (tab === 'diff') tab = 'hits';
  check();
};
$('card').onclick = () => openCard(current, saved);
$('export').onclick = () => {
  function report(result) {
    if (!result) return null;
    return {domain:result.domain,unit:result.unit,size:result.size,score:result.score,
      weighted_hits:result.weighted_hits,
      rules:findings(result).map(row => ({id:row.id,hits:row.hits,weighted:row.weighted ?? null}))};
  }
  const data = {baseline:report(saved),draft:report(current)};
  const link = node('a');
  link.href = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)], {type:'application/json'}));
  link.download = 'anti-slop-review.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href),1000);
};
for (const id of ['hits','diff','catalog']) $(id).onclick = () => {
  tab = id;
  $('list').scrollTop = 0;
  showRows();
  if (tab === 'catalog') $('search').focus();
};
$('search').oninput = () => { $('list').scrollTop = 0; showRows(); };
domain.onchange = () => {
  tab = 'hits';
  if (demo) edit(exampleText(), true);
  else check();
};
editor.oninput = () => {
  demo = false;
  if (tab === 'catalog') tab = 'hits';
  check(220);
};
editor.onclick = () => {
  if (!current || editor.selectionStart !== editor.selectionEnd) return;
  const at = editor.selectionStart;
  const hit = findings(current).find(row =>
    row.examples.some(item => item.start <= at && at < item.end));
  if (!hit) return;
  tab = 'hits';
  showRows();
  const selected = $('list').querySelector('[data-id="' + hit.id + '"]');
  for (const row of $('list').children) row.open = row === selected;
  selected.scrollIntoView({block:'nearest'});
};
editor.onscroll = syncMarks;
window.addEventListener('resize', syncMarks);
if (typeof ResizeObserver !== 'undefined') new ResizeObserver(syncMarks).observe(editor);
window.addEventListener('pagehide', () => {
  cancel();
  fileRequest++;
  picker.value = '';
  $('fileAlert').textContent = '';
  editor.value = '';
  baseline = saved = current = null;
  $('search').value = '';
  demo = false;
  tab = 'hits';
  resetPreview();
  render();
});
window.addEventListener('pageshow', event => { if (event.persisted) check(); });
function findRule() {
  const id = location.hash.slice(1).toUpperCase();
  if (!byId.has(id)) return;
  tab = 'catalog';
  $('search').value = id;
  showRows();
  const selected = $('list').querySelector('[data-id="' + id + '"]');
  selected.open = true;
  selected.querySelector('summary').focus();
}

// The landing page can ask for one of the bundled examples. Never pass draft text.
if (window.parent !== window && location.protocol !== 'file:' && window.frameElement?.closest('#preview')) {
  document.documentElement.classList.add('embedded');
  for (const link of document.querySelectorAll('a[href^="https:"]')) {
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
  }
  window.addEventListener('message', event => {
    if (event.source !== window.parent || event.origin !== location.origin) return;
    const area = event.data?.example;
    if (typeof area !== 'string' || !Object.hasOwnProperty.call(samples, area)) return;
    if (editor.value && !demo && !confirm(t('replace'))) return;
    domain.value = area;
    edit(samples[area].draft, true);
    editor.focus();
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || event.defaultPrevented || document.querySelector('dialog[open]')) return;
    event.preventDefault();
    window.parent.postMessage({closeEditor:true}, location.origin);
  });
}

loadDomains();
const requested = byId.get(location.hash.slice(1).toUpperCase());
const demoArea = location.hash.startsWith('#demo-') ? location.hash.slice(6) : '';
if (Object.hasOwnProperty.call(samples, demoArea)) domain.value = demoArea;
if (requested) domain.value = requested.area;
edit(requested ? requested.should_match[0] : location.hash === '#blank' ? '' : exampleText(),
     location.hash !== '#blank');
if (location.hash === '#blank') editor.focus();
window.addEventListener('hashchange', findRule);
findRule();
