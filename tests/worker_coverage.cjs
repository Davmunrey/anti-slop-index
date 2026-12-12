// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
// Run with Node 18 or newer: node tests/worker_coverage.cjs
'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const {Session} = require('node:inspector');
const path = require('node:path');
const {promisify} = require('node:util');
const vm = require('node:vm');

const read = file => fs.readFileSync(path.join(__dirname, '..', file), 'utf8');
const page = read('docs/review/index.html');

function embedded(id) {
  const match = page.match(new RegExp(`<script [^>]*id="${id}"[^>]*>(.*?)</script>`, 's'));
  assert.ok(match, `Missing ${id} in the published editor`);
  return JSON.parse(match[1]);
}

const bundle = embedded('data');
const source = embedded('worker');
const engine = read('scripts/review/score.js');
const worker = read('scripts/review/worker.js');
assert.ok(source === engine + '\n' + worker, 'Rebuild the editor with scripts/build_site.py');

function exercise(send) {
  // Check every label in the shipped catalog against its own rule. Another
  // rule can legitimately trigger on a negative example for this one.
  let checked = 0;
  for (const [area, group] of Object.entries(bundle)) {
    for (const rule of group.rules) {
      for (const [key, expected] of [['should_match', true], ['should_not_match', false]]) {
        assert.ok(rule[key].length, `Missing ${key} for ${rule.id}`);
        for (const text of rule[key]) {
          const result = send(text, area);
          const rows = rule.scored === false ? result.notices : result.findings;
          const hit = rows.find(row => row.id === rule.id);
          assert.equal(Boolean(hit), expected, `${area} ${rule.id} ${key}`);
          if (hit && rule.id === 'P003') {
            assert.ok(hit.examples.length);
            for (const example of hit.examples) assert.equal(example.text, '[redacted]');
          }
          checked++;
        }
      }
    }
  }

  // A masked emoji changes the length of the scoring view. The editor must
  // still be able to select the real phrase in the NFC-normalized textarea.
  const text = '<!-- 🚲 I hope this helps -->\nCafe\u0301. I hope this helps!';
  const draft = send(text);
  const residual = draft.findings.find(row => row.id === 'W004');
  assert.equal(residual.hits, 1);
  const [example] = residual.examples;
  assert.equal(example.line, 2);
  assert.equal(text.normalize('NFC').slice(example.start, example.end), 'I hope this helps');
  const revision = send('Café. [Missing cost]');
  assert.equal(revision.score, 0);
  assert.ok(revision.notices.some(row => row.id === 'W022'));
  assert.equal(send('').size, 0);
  assert.equal(send('太陽 and ไทย').size, 6);

  const repeated = send('I hope this helps.\n'.repeat(24)).findings.find(row => row.id === 'W004');
  assert.equal(repeated.hits, 24);
  assert.equal(repeated.examples.length, 20);
  assert.equal(repeated.examples[19].line, 20);
  // Three weighted hits in 480 words is 6.25 per thousand. Round ties to even.
  assert.equal(send('I hope this helps. ' + 'word '.repeat(476)).score, 6.2);

  // A custom rule set can omit weights. Ties should still sort by rule ID,
  // even when the rules arrive in reverse order.
  const rules = ['W016', 'W015'].map(id => {
    const {weight, ...rule} = bundle.writing.rules.find(item => item.id === id);
    return rule;
  });
  const tied = send(rules.map(rule => rule.should_match[0]).join('\n'), 'writing', {unit: 'words', rules});
  assert.deepEqual(tied.findings.map(row => [row.id, row.weighted]), [['W015', 1], ['W016', 1]]);

  const prose = send('| — | item |\nSales — fell.');
  const dashes = prose.findings.find(row => row.id === 'W021');
  assert.equal(dashes.hits, 1);
  assert.equal(dashes.examples[0].line, 2);
  const code = send('# Loop through the rows\n\nrows = []\n', 'code');
  assert.equal(code.unit, 'lines');
  assert.equal(code.size, 2);
  assert.equal(code.findings.find(row => row.id === 'C001').weighted, 0.8);
  console.log(`Checked ${checked} labeled examples and editor regressions.`);
}

function measure(script) {
  // V8 offsets use UTF-16. Nested blocks override enclosing functions, so
  // an uncalled branch stays uncovered even if the script itself was loaded.
  const mask = new Uint8Array(source.length);
  const ranges = script.functions.flatMap(fn => fn.ranges);
  const length = range => range.endOffset - range.startOffset;
  for (const range of ranges.sort((a, b) => length(b) - length(a))) {
    mask.fill(Number(range.count > 0), range.startOffset, range.endOffset);
  }

  function check(name, file, offset) {
    let covered = 0;
    for (const char of file) {
      if (mask[offset]) covered += Buffer.byteLength(char);
      offset += char.length;
    }
    const total = Buffer.byteLength(file);
    console.log(`${name}: ${covered}/${total} UTF-8 bytes (${(100 * covered / total).toFixed(2)}%)`);
    assert.ok(covered * 10 > total * 9, `${name} must exceed 90% byte coverage`);
  }
  check('score.js', engine, 0);
  check('worker.js', worker, engine.length + 1);
}

async function main() {
  const session = new Session();
  session.connect();
  const post = promisify(session.post.bind(session));
  try {
    await post('Profiler.enable');
    await post('Profiler.startPreciseCoverage', {callCount: true, detailed: true});
    const filename = 'published-review-worker.js';
    const replies = [];
    const self = {postMessage: result => replies.push(structuredClone(result))};
    vm.runInNewContext(source, {self}, {filename});
    exercise((text, domain = 'writing', rules = bundle[domain]) => {
      self.onmessage({data: {text, domain, rules}});
      assert.equal(replies.length, 1, 'Expected one response per job');
      const result = replies.pop();
      assert.equal(result.domain, domain);
      return result;
    });

    const {result} = await post('Profiler.takePreciseCoverage');
    await post('Profiler.stopPreciseCoverage');
    const script = result.find(entry => entry.url === filename);
    assert.ok(script, 'V8 did not report the published worker');
    measure(script);
  } finally {
    session.disconnect();
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
