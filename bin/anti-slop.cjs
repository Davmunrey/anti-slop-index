#!/usr/bin/env node
// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
'use strict';

const {spawn, spawnSync} = require('node:child_process');
const {existsSync, realpathSync} = require('node:fs');
const {constants} = require('node:os');
const path = require('node:path');

const root = path.dirname(path.dirname(realpathSync(__filename)));
const win = process.platform === 'win32';
// Keep npx's project-local executables out of both interpreter and linter lookup.
const normalize = dir => win ? path.resolve(dir).toLowerCase() : path.resolve(dir);
const blocked = new Set([normalize(process.cwd())]);
for (let dir = process.cwd(); ; dir = path.dirname(dir)) {
  blocked.add(normalize(path.join(dir, 'node_modules', '.bin')));
  if (dir === path.dirname(dir)) break;
}
const paths = (process.env.PATH || '').split(path.delimiter).filter(dir =>
  path.isAbsolute(dir) && !blocked.has(normalize(dir))
);
const env = {...process.env};
for (const name of Object.keys(env)) {
  if (/^(PATH|PYLAUNCHER_ALLOW_INSTALL|PYTHON_MANAGER_AUTOMATIC_INSTALL)$/i.test(name)) delete env[name];
}
env.PATH = paths.join(path.delimiter);
env.PYTHON_MANAGER_AUTOMATIC_INSTALL = 'false';

function python() {
  const candidates = win ? ['py.exe', 'python.exe', 'python3.exe'] : ['python3', 'python'];
  for (const name of candidates) {
    for (const dir of paths) {
      const file = path.join(dir, name);
      if (!existsSync(file)) continue;
      const flags = ['-I', '-B', '-X', 'utf8'];
      if (name === 'py.exe') flags.unshift('-3');
      const probe = spawnSync(file, [...flags, '-c', 'import sys; sys.exit(sys.version_info < (3, 9))'],
        {env, stdio: 'ignore', timeout: 5000});
      if (probe.status === 0) return {file, flags};
    }
  }
}

// Only the bundled package is added to Python's isolated module search path.
// Pass every user argument as data and leave relative paths in the caller's project.
const bootstrap = [
  'import runpy, sys',
  'sys.path.insert(0, sys.argv.pop(1))',
  'command = sys.argv.pop(1)',
  'if command == "code":',
  '    from scorer.web import code_main',
  '    sys.exit(code_main())',
  'modules = {"console": "scorer.console", "web": "scorer.web", "score": "scorer.slop_score"}',
  'runpy.run_module(modules[command], run_name="__main__", alter_sys=True)',
].join('\n');

function main(args) {
  if (!args.length || ['-h', '--help'].includes(args[0])) {
    console.log([
      'Anti-Slop Index  ·  Requires local Python 3.9 or newer',
      '  anti-slop start                Start a personal review console',
      '  anti-slop console --help       Show team, server and upload commands',
      '  anti-slop code --help          Review code and compare commits',
      '  anti-slop web --help           Install or check web instructions',
      '  anti-slop score --help         Score files or standard input',
      'Console commands also work directly. For example, anti-slop push --help.',
    ].join('\n'));
    return;
  }
  if (args[0] === '--version' || args[0] === '-v') {
    console.log(require(path.join(root, 'package.json')).version);
    return;
  }
  const runtime = python();
  if (!runtime) {
    console.error('Anti-Slop requires Python 3.9 or newer on PATH. Install Python and retry.');
    process.exitCode = 2;
    return;
  }
  const command = ['code', 'web', 'score', 'console'].includes(args[0]) ? args.shift() : 'console';
  const child = spawn(runtime.file, [...runtime.flags, '-c', bootstrap, root, command, ...args],
    {env, stdio: 'inherit'});
  for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP']) {
    process.once(signal, () => child.kill(signal));
  }
  child.once('error', () => {
    console.error('Anti-Slop could not start Python.');
    process.exitCode = 2;
  });
  child.once('exit', (code, signal) => {
    process.exitCode = code ?? (128 + constants.signals[signal]);
  });
}

main(process.argv.slice(2));
