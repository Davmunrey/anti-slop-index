// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
// Run from a trusted checkout. No target URLs, user input or credentials.
'use strict';
const assert = require('node:assert/strict');
const {spawnSync} = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const root = path.resolve(__dirname, '..');
const python = process.platform === 'win32' ? 'python' : 'python3';
const flags = ['-I', '-B', '-X', 'utf8'];

function run(command, args, {cwd = root, input, timeout = 30000, status = 0, env = process.env} = {}) {
  const result = spawnSync(command, args, {cwd, input, env, timeout, encoding: 'utf8'});
  if (result.error) throw result.error;
  assert.equal(result.status, status, args.join(' ') + ' failed. ' + result.stderr);
  return result.stdout;
}

function quickstart() {
  const cwd = fs.mkdtempSync(path.join(os.tmpdir(), 'cloud review '));
  const launcher = path.join(root, 'bin', 'anti-slop.cjs');
  const cases = (args, status) => run(process.execPath, [launcher, 'code', 'cases', ...args], {cwd, status});
  try {
    const first = cases(['--check', '--id', 'discount-example']);
    assert.match(first, /Original LOGIC001 on line 2/);
    assert.match(first, /Correction no findings/);
    const all = JSON.parse(cases(['--check', '--json']));
    assert.equal(all.status, 'matched');
    assert.equal(all.matched, all.cases.length);
    assert.ok(all.matched >= 12);
    const pair = JSON.parse(cases(['--template', '--id', 'discount-example']));
    const replay = status => {
      fs.writeFileSync(path.join(cwd, 'discount pair.json'), JSON.stringify(pair));
      return JSON.parse(cases(['--replay', 'discount pair.json', '--json'], status));
    };
    const good = replay(0);
    assert.equal(good.original.findings[0].rule, 'LOGIC001');
    assert.equal(good.corrected.status, 'passed');
    pair.corrected = pair.original;
    assert.equal(replay(1).corrected.status, 'findings');
    return {matched: all.matched, rejectedBadCorrection: true};
  } finally {
    fs.rmSync(cwd, {force: true, recursive: true});
  }
}

// Generate and run only our fixed fixtures in an empty project.
function checkGenerated(cwd, filename, signature) {
  const source = `export const free = (${signature}) => n >= 5000;\nexport const zero = () => -0;\n`;
  const cases = [
    {file: filename, function: 'free', args: [4999], expected: false},
    {file: filename, function: 'free', args: [5000], expected: true},
    {file: filename, function: 'zero', args: [], expected: 0},
  ];
  const target = path.join(cwd, filename);
  fs.writeFileSync(target, source);
  fs.writeFileSync(path.join(cwd, 'anti-slop.contracts.json'), JSON.stringify({version: 1, cases}));
  const suite = run(python, ['-B', '-m', 'scorer.generate_tests', filename],
    {cwd, env: {...process.env, PYTHONPATH: root, PYTHONSAFEPATH: '1'}});
  fs.writeFileSync(path.join(cwd, 'suite.test.mjs'), suite);
  const args = ['--test', '--test-reporter=tap', 'suite.test.mjs'];
  assert.match(run(process.execPath, args, {cwd}), /# pass 3\b/);
  fs.writeFileSync(target, source.replace('n >= 5000', 'n > 5000'));
  assert.match(run(process.execPath, args, {cwd, status: 1}), /not ok 2 - Contract case 2/);
  fs.writeFileSync(target, source.replace('n >= 5000', '1'));
  assert.match(run(process.execPath, args, {cwd, status: 1}), /# fail 2\b/);
}

function generatedSuites() {
  const cwd = fs.mkdtempSync(path.join(os.tmpdir(), 'contract tests '));
  try {
    fs.writeFileSync(path.join(cwd, 'package.json'), '{"type":"module"}');
    checkGenerated(cwd, 'fees.js', 'n');
    const typescript = Number(process.versions.node.split('.')[0]) >= 24;
    if (typescript) checkGenerated(cwd, 'fees.ts', 'n: number');
    return {languages: typescript ? ['JS', 'TS'] : ['JS']};
  } finally {
    fs.rmSync(cwd, {force: true, recursive: true});
  }
}

function appDemo() {
  const comment = run(python, [...flags, 'integrations/github-app/app.py', 'demo']);
  assert.match(comment, /PR #7 .*1 file checked .*1 finding/);
  assert.match(comment, /fees\.json:1:14/);
  assert.match(comment, /json-duplicate-key/);
  return {duplicateKey: true};
}

// Execute only these hand-written functions. Send their source and answers to
// the static checker. The TypeScript copy differs only in its annotations.
function crm() {
  const within = (n, limit) => n <= limit;
  const strict = (n, limit) => n < limit;
  const direct = (rows, pro, cap) => pro || rows <= cap;
  const ternary = (rows, pro, cap) => pro ? true : within(rows, cap);
  const guarded = (rows, pro, cap) => { if (pro) return true; return within(rows, cap); };
  const ranged = (rows, pro, cap) => pro || (rows >= 0 && rows <= cap);
  const negated = (rows, pro, cap) => !(!pro && rows > cap);
  const sequential = (rows, pro, cap) => {
    if (!pro && rows > cap) return false;
    if (pro) return true;
    return within(rows, cap);
  };
  const strictGuard = (rows, pro, cap) => {
    if (pro) return true;
    if (!(rows < cap)) return false;
    return true;
  };
  const offByOne = (rows, pro, cap) => pro || rows < cap;
  const brokenGuard = (rows, pro, cap) => { if (pro) return true; return strict(rows, cap); };
  const limits = [2, 100, 999999998, ...Array.from({length: 61}, (_, i) => (i + 1) * 123457)];
  assert.equal(new Set(limits).size, 64);
  const inputs = [];
  for (const cap of limits) {
    for (const rows of [0, cap - 1, cap, cap + 1, 1000000000]) {
      for (const pro of [false, true]) inputs.push([rows, pro, cap]);
    }
  }
  const variants = [direct, ternary, guarded, ranged, negated, sequential, strictGuard, offByOne, brokenGuard];
  const functions = variants.map(fn => {
    const js = `const within = ${within};\nconst strict = ${strict};\nconst canExport = ${fn};`;
    const ts = js.replaceAll('(n, limit)', '(n: number, limit: number): boolean')
      .replace('(rows, pro, cap)', '(rows: number, pro: boolean, cap: number): boolean');
    assert.ok(ts.includes("pro: boolean"));
    return {name: fn.name, js, ts, answers: inputs.map(args => fn(...args))};
  });
  const result = JSON.parse(run(python, [...flags, 'tests/cloud_crm.py'], {input: JSON.stringify({inputs, functions})}));
  const calls = inputs.length * functions.length;
  assert.equal(calls, 5760);
  assert.equal(result.predictions, 2 * calls);
  assert.equal(result.findings, 2 * 3 * limits.length);
  return {limits: limits.length, inputs: inputs.length, nodeCalls: calls, ...result};
}

function invoices() {
  const data = JSON.parse(run(python, [...flags, 'tests/cloud_invoices.py'], {timeout: 60000}));
  assert.equal(data.orders, 2688);
  assert.equal(data.predictions, 13440);
  assert.deepEqual(data.findings, {boundary: 9, beforeDiscount: 45, pickup: 671, clean: 0, equivalent: 0});
  return data;
}

const load = process.argv[2] === '--load';
assert.deepEqual(process.argv.slice(2), load ? ['--load'] : []);
const suite = load ? 'load' : 'smoke';
const report = {
  suite, sha: process.env.GITHUB_SHA || null, prHead: process.env.CLOUD_HEAD_SHA || null,
  platform: process.platform, arch: process.arch, node: process.version, checks: {},
};
const summary = [`### ${suite} on ${report.platform} (${report.arch})`, '',
  '| Check | Time (ms) | Result |', '| --- | ---: | --- |'];

function measure(name, task, describe) {
  const started = performance.now();
  const check = {status: 'failed'};
  report.checks[name] = check;
  try {
    check.data = task();
    check.result = describe(check.data);
    check.status = 'passed';
  } finally {
    check.ms = Math.round(performance.now() - started);
    summary.push(`| ${name} | ${check.ms} | ${check.result || 'Failed'} |`);
  }
}

function stress() {
  measure('Console', () => JSON.parse(run(python, [...flags, 'tests/console_stress.py'], {timeout: 90000})), data => {
    const requests = data.phases.reduce((count, phase) => count + phase.requests, 0);
    const burst = data.phases.find(phase => phase.phase === 'burst');
    assert.equal(requests, 816);
    assert.equal(data.stored, 105);
    assert.ok(data.restart);
    return `${requests} requests, p95 ${burst.latency_ms.p95} ms at ${burst.clients} clients, ${data.stored} recovered`;
  });
  measure('History', () => JSON.parse(run(python, [...flags, '-S', 'tests/console_capacity.py'], {timeout: 90000})),
    data => `${data.reviews} reports, ${data.summary_bytes} bytes, restart read ${data.restart_ms} ms`);
  measure('Viewer', () => JSON.parse(run(process.execPath, ['tests/viewer_stress.cjs'], {timeout: 150000})), data =>
    ['spread', 'concentrated'].map(k => `${k} import p95 ${data[k].milliseconds.import.p95} ms`).join(', '));
}

try {
  if (load) {
    stress();
  } else {
    measure('CLI', quickstart, data => `${data.matched} pairs, bad correction rejected`);
    measure('Generated tests', generatedSuites, data =>
      `${data.languages.join('/')} caught a boundary error and a wrong result type`);
    measure('App', appDemo, () => 'Signed fixture caught a duplicate key');
    measure('CRM', crm, data =>
      `${data.nodeCalls} Node calls, ${data.predictions} JS/TS predictions, ${data.findings} expected findings`);
    measure('Invoices', invoices, data =>
      `${data.orders} orders, ${data.predictions} Python predictions, 725 expected findings, 0 on both controls`);
  }
} finally {
  const json = JSON.stringify(report, null, 2) + '\n';
  if (process.env.GITHUB_ACTIONS === 'true') {
    fs.writeFileSync(path.join(process.env.RUNNER_TEMP, `cloud-${suite}.json`), json, {flag: 'wx'});
    fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, summary.join('\n') + '\n');
  }
  process.stdout.write(json);
}
