// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
// Inspection aid. Runs of text at peak opacity can include motion or clipping.
// Check the timeline, message boundaries and render before assigning a grade.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
for (const input of process.argv.slice(2)) {
  const {duration, rows, changes, errors} = JSON.parse(fs.readFileSync(input, 'utf8'));
  const samples = new Map();
  console.log(path.basename(input), 'last change', changes.at(-1), errors);
  for (const [ms, items] of rows) {
    if (ms > duration*1000) break;
    for (const [text, opacity] of items) {
      if (!samples.has(text)) samples.set(text, new Map());
      const series = samples.get(text);
      series.set(ms, Math.max(opacity, series.get(ms)||0));
    }
  }
  for (const [text, series] of samples) {
    const words = text.split(/\s+/).filter(item=>/[\p{L}\p{N}]/u.test(item)).length;
    if (!words) continue;
    const peak = Math.max(...series.values());
    const spans = [];
    for (const [ms, opacity] of series) {
      if (opacity !== peak) continue;
      if (spans.length && spans.at(-1)[1] + 50 === ms) spans.at(-1)[1] = ms;
      else spans.push([ms,ms]);
    }
    const longest = Math.max(...spans.map(([a,b])=>b-a));
    console.log(text, 'target', 1000+words*250, 'ms, peak', peak, 'longest sample span', longest,
      'ms, first spans', spans.slice(0,4));
  }
}
