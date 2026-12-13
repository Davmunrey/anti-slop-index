// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
// Run on Linux or macOS with Node 18+, npm and Python 3.9+. All npm operations are offline.
'use strict';

const assert = require('node:assert/strict');
const {spawn, spawnSync} = require('node:child_process');
const {once} = require('node:events');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const source = path.resolve(__dirname, '..');
const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'anti-slop-npx-'));
const project = path.join(scratch, 'project with spaces');
const bin = path.join(project, 'node_modules', 'anti-slop-index', 'bin', 'anti-slop.cjs');
const env = {...process.env, npm_config_cache: path.join(scratch, 'cache'),
  npm_config_offline: 'true', npm_config_ignore_scripts: 'true', npm_config_audit: 'false',
  ANTI_SLOP_DB: path.join(scratch, 'console.sqlite3'), PYTHONPATH: project};

function run(command, args, expected = 0, options = {}) {
  const result = spawnSync(command, args, {cwd: project, env, encoding: 'utf8', timeout: 30000, ...options});
  if (result.error) throw result.error;
  assert.equal(result.status, expected, command + ' failed. ' + result.stderr);
  return result.stdout;
}

function pack() {
  const [pkg] = JSON.parse(run('npm', ['pack', '--json', '--pack-destination', scratch], 0, {cwd: source}));
  const files = pkg.files.map(entry => entry.path);
  for (const required of ['bin/anti-slop.cjs', 'NOTICE', 'LICENSE', 'LICENSE-CODE', 'scorer/__init__.py',
    'scorer/console/index.html', 'scorer/console/console.css', 'scorer/console/console.js', 'scorer/console/mark.svg',
    'scorer/rules/writing.json', 'scorer/coding.md', 'scorer/website.md']) {
    assert.ok(files.includes(required), 'Missing from npm tarball: ' + required);
  }
  for (const file of files) {
    assert.match(file, /^(?:package\.json|LICENSE(?:-CODE)?|NOTICE|README\.md|bin\/anti-slop\.cjs|scorer\/(?:[\w]+\.py|(?:coding|website)\.md|rules\/[\w-]+\.json|console\/[\w.-]+\.(?:svg|js|css|html)))$/);
  }
  return 'file:' + path.join(scratch, pkg.filename);
}

function checkTools() {
  const local = path.join(project, 'node_modules', '.bin');
  const trusted = path.join(scratch, 'tools');
  fs.mkdirSync(local, {recursive: true});
  fs.mkdirSync(trusted);
  for (const name of ['python3', 'python', 'ruff']) {
    fs.writeFileSync(path.join(local, name), '#!/bin/sh\nprintf touched > "$TEST_MARKER"\nexit 9\n', {mode: 0o755});
  }
  fs.writeFileSync(path.join(trusted, 'ruff'), '#!/bin/sh\nprintf "[]"\n', {mode: 0o755});
  fs.writeFileSync(path.join(project, 'example.py'), 'print(42)\n');
  const marker = path.join(project, 'shadowed-command');
  const search = [local, trusted, env.PATH].join(path.delimiter);
  run(process.execPath, [bin, 'code', 'verify', 'example.py'], 0,
    {env: {...env, PATH: search, TEST_MARKER: marker}});
  assert.equal(fs.existsSync(marker), false);
}

async function startConsole() {
  const child = spawn(process.execPath, [bin, 'start', '--port', '0'], {env, cwd: project, stdio: ['ignore', 'ignore', 'pipe']});
  const stopped = once(child, 'close');
  try {
    const origin = await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error('Console startup timed out')), 10000);
      child.once('close', () => {
        clearTimeout(timer);
        reject(new Error('Console exited during startup'));
      });
      let log = '';
      child.stderr.on('data', chunk => {
        log += chunk;
        const match = log.match(/http:\/\/127\.0\.0\.1:\d+\//);
        if (match) {
          clearTimeout(timer);
          resolve(match[0]);
        }
      });
    });
    const res = await fetch(origin, {signal: AbortSignal.timeout(5000)});
    assert.equal(res.status, 200);
    assert.match(await res.text(), /console\.js/);
  } finally {
    child.kill('SIGTERM');
    await stopped;
  }
}

async function test() {
  fs.mkdirSync(project);
  fs.writeFileSync(path.join(project, 'package.json'), '{"name":"consumer","private":true}');
  const tarball = pack();
  // A package and a startup hook in the project must not run inside the bundled Python.
  const trap = 'open("shadowed", "w").close()\nraise RuntimeError("loaded project code")\n';
  fs.mkdirSync(path.join(project, 'scorer'));
  for (const file of ['scorer/__init__.py', 'sitecustomize.py', 'json.py']) {
    fs.writeFileSync(path.join(project, file), trap);
  }
  const output = run('npx', ['--offline', '--yes', '--ignore-scripts', tarball, 'score', '--domain', 'writing',
    '--json', '--max-score', '0', '-'], 1, {input: 'In today’s fast-paced world, we write code.'});
  assert.ok(JSON.parse(output)[0].score > 0);
  run('npm', ['install', '--no-save', '--package-lock=false', tarball]);
  const cli = (...args) => run(process.execPath, [bin, ...args]);
  const meta = require(path.resolve(source, 'package.json'));
  assert.equal(cli('--version').trim(), meta.version);
  assert.match(cli('--help'), /anti-slop start/);
  assert.match(cli('console', '--help'), /slop-console/);
  assert.match(cli('push', '--help'), /slop-console push/);
  assert.match(cli('code', 'compare', '--help'), /--against/);
  const replay = JSON.parse(cli('code', 'cases', '--check', '--id', 'discount-example', '--json'));
  assert.equal(replay.scope, 'business-contracts');
  assert.equal(replay.matched, 1);
  assert.equal(replay.cases[0].check.original.findings[0].rule, 'LOGIC001');
  assert.equal(replay.cases[0].check.corrected.status, 'passed');
  const template = cli('code', 'cases', '--template', '--id', 'discount-example');
  const localPair = path.join(project, 'private-pair.json');
  fs.writeFileSync(localPair, template);
  const summary = cli('code', 'cases', '--replay', localPair, '--json');
  assert.doesNotMatch(summary, /private-pair|sample\.py|subtotal|discount/);
  assert.equal(JSON.parse(summary).scope, 'business-replay');
  assert.equal(JSON.parse(summary).status, 'matched');
  assert.equal(cli('web', 'show'), fs.readFileSync(path.join(source, 'scorer/website.md'), 'utf8'));
  assert.equal(cli('code', 'show'), fs.readFileSync(path.join(source, 'scorer/coding.md'), 'utf8'));
  run(process.execPath, [bin, 'code', 'check'], 1);
  cli('code', 'init');
  cli('code', 'check');
  assert.ok(fs.existsSync(path.join(project, 'AGENTS.md')));
  run(process.execPath, [bin, 'code', 'verify'], 2);
  run(process.execPath, [bin, 'score', '--list-rules'], 2, {env: {...env, PATH: project}});
  assert.equal(fs.existsSync(path.join(project, 'shadowed')), false);
  checkTools();
  await startConsole();
  assert.ok(fs.existsSync(env.ANTI_SLOP_DB));
  console.log('Offline npm package, isolated Python, command routing and console passed.');
}

test().finally(() => fs.rmSync(scratch, {recursive: true, force: true})).catch(error => {
  console.error(error);
  process.exitCode = 1;
});
