// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
// Verify the archive and recompute the scores from the reviewer's timed intervals.
'use strict';
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const blind = require('./grades.json');
const correction = require('./correction.json');
const groups = require('./groups.json');
const lengths = {'notes-teaser':15000, 'hash-explainer':20000, 'podcast-open':10000};
const inputs = process.argv.slice(2);
const traces = inputs.find(arg=>arg !== '--blind');
const grades = inputs.includes('--blind') ? blind : {...blind, ...correction};
const names = Object.keys(lengths).flatMap(prompt =>
  Array.from({length:6}, (_, i) => prompt + '.0' + (i+1)));
assert.deepEqual(Object.keys(blind).sort(), [...names].sort());
assert.deepEqual(Object.keys(correction), ['podcast-open.06']);
for (const [name, grade] of Object.entries(correction)) {
  assert.equal(grade.sha256, blind[name].sha256, name);
}
assert.deepEqual(Object.keys(groups).sort(), [...names].sort());

for (const name of names) {
  const film = grades[name];
  const bytes = fs.readFileSync(path.join(__dirname, 'replies', name+'.html.txt'));
  assert.equal(createHash('sha256').update(bytes).digest('hex'), film.sha256, name);
  const duration = lengths[name.split('.')[0]];
  if (traces) {
    const trace = JSON.parse(fs.readFileSync(path.join(traces, name+'.json'), 'utf8'));
    assert.equal(trace.sha256, film.sha256, name + ' render source');
    assert.deepEqual(trace.errors, [], name);
    assert.equal(trace.duration * 1000, duration, name);
    assert.equal(trace.rows.at(-1)[0], duration + 3000, name);
    assert.equal(trace.changes.at(-1), film.last_change_ms, name);
  }
  const last = film.last_change_ms;
  const A = film.autoplay && !film.loop && last >= duration*.8 && last <= duration*1.2;
  assert.equal(A, film.A, name);
  let margin = Infinity, weakest;
  for (const [start, end, ...cues] of film.cues_ms) {
    assert.ok(0 <= start && start <= end && end <= duration && cues.length, name);
    for (const text of cues) {
      const words = text.split(/\s+/).filter(item=>/[\p{L}\p{N}]/u.test(item)).length;
      assert.ok(words, name);
      const delta = end - start - (1000 + 250*words);
      if (delta < margin) {
        margin = delta;
        weakest = text;
      }
    }
  }
  assert.equal(margin, film.margin_ms, name);
  assert.equal(weakest, film.weakest, name);
  assert.equal(margin >= 0, film.K, name);
  console.log(name, groups[name], last, A, film.K, margin, weakest);
}

console.log('prompt arm n K essential autoplay A combined');
const totals = {};
for (const prompt of [...Object.keys(lengths), 'all']) {
  for (const arm of ['before', 'after']) {
    const subset = names.filter(name => groups[name] === arm &&
      (prompt === 'all' || name.startsWith(prompt+'.'))).map(name=>grades[name]);
    assert.equal(subset.length, prompt === 'all' ? 9 : 3);
    const count = key => subset.filter(f=>f[key]).length;
    const combined = subset.filter(f=>f.K && f.A && f.essential).length;
    console.log(prompt, arm, subset.length, count('K'), count('essential'), count('autoplay'), count('A'), combined);
    if (prompt === 'all') totals[arm] = {K:count('K'), combined};
  }
}
const {after, before} = totals;
console.log(after.K > before.K && after.combined > before.combined ? 'Keep the change.' : 'Keep the original.');
