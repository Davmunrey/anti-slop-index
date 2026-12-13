// SPDX-License-Identifier: Apache-2.0
// Compare two single-file Python services with a separate loopback client.
// The host only sees status codes, check outcomes and source digests.
'use strict';
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const crypto = require('node:crypto');
const {spawnSync} = require('node:child_process');

function requireInput(ok) {
  if (!ok) throw new Error('incomplete');
}

function read(file) {
  const stat = fs.lstatSync(file);
  requireInput(stat.isFile() && stat.size > 0 && stat.size <= 65536);
  return fs.readFileSync(file);
}

function plan(data) {
  const requests = JSON.parse(data);
  requireInput(Array.isArray(requests) && requests.length > 0 && requests.length <= 16);
  for (const r of requests) {
    requireInput(r && ['GET', 'POST'].includes(r.method) && Number.isInteger(r.status) &&
      r.status >= 200 && r.status <= 599 && typeof r.path === 'string' &&
      /^\/[a-zA-Z0-9._/-]{0,255}$/.test(r.path) && !r.path.startsWith('//') &&
      Object.keys(r).every(key => ['method','path','body','status','json'].includes(key)) &&
      (r.body === undefined || r.method === 'POST'));
  }
  return requests;
}

function docker(args, input) {
  const run = spawnSync('docker', args, {input, timeout: 15000, killSignal:'SIGKILL',
    maxBuffer: 65536, encoding:'utf8', windowsHide:true});
  if (run.error || run.status !== 0) throw new Error('Docker operation failed');
  return run.stdout.trim();
}

function probe(image, source, requests, call) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'anti-slop-runtime-'));
  const name = 'asi-proof-' + crypto.randomBytes(16).toString('hex');
  try {
    const file = path.resolve(dir, 'service.py');
    requireInput(!file.includes(','));
    fs.writeFileSync(file, source, {flag:'wx'});
    fs.chmodSync(file, 0o444);
    const client = read(path.join(__dirname, 'client.py')).toString('utf8');
    try {
      call(['run', '-d', '--rm', '--name', name, '--pull=never', '--network=none',
        '--user=10001:10001', '--read-only', '--no-healthcheck', '--cap-drop=ALL',
        '--security-opt=no-new-privileges', '--cpus=1', '--memory=192m', '--memory-swap=192m',
        '--pids-limit=32', '--log-driver=none', '--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=16m',
        '--mount', 'type=bind,src=' + file + ',dst=/service.py,readonly',
        '--entrypoint', 'python', image, '-ISB', '-c',
        "import runpy, signal; signal.alarm(40); runpy.run_path('/service.py', run_name='__main__')"]);
      const output = call(['exec', '-i', '--user=10002:10002', name, 'python', '-ISB', '-c', client],
        JSON.stringify(requests));
      const rows = JSON.parse(output);
      requireInput(Array.isArray(rows) && rows.length === requests.length);
      return rows.map(({status, body}, i) => {
        requireInput(Number.isInteger(status) && status >= 200 && status <= 599 && typeof body === 'boolean');
        return {status, body, pass:status === requests[i].status && body};
      });
    } finally {
      call(['rm', '-f', name]);
    }
  } finally {
    fs.rmSync(dir, {recursive:true, force:true});
  }
}

function review(image, before, after, spec, call = docker) {
  requireInput(/^sha256:[a-f0-9]{64}$/.test(image));
  const requests = plan(read(spec));
  const files = [read(before), read(after)];
  const [base, head] = files.map(file => probe(image, file, requests, call));
  const checks = requests.map((r, i) => ({
    case:i+1, expected:r.status, check_json:Object.hasOwn(r, 'json'), base:base[i], head:head[i],
    result:base[i].pass ? (head[i].pass ? 'pass' : 'regression') : (head[i].pass ? 'fixed' : 'still-failing')
  }));
  const [base_sha256, head_sha256] = files.map(data => crypto.createHash('sha256').update(data).digest('hex'));
  return {version:1, status:head.every(x => x.pass) ? 'passed' : 'failed', image, base_sha256, head_sha256, checks};
}

if (require.main === module) {
  let result;
  try {
    requireInput(process.argv.length === 6);
    result = review(...process.argv.slice(2));
    process.exitCode = result.status === 'passed' ? 0 : 1;
  } catch {
    result = {version:1, status:'incomplete', next:'Check the local image ID, Docker, the request file and both services on port 8080.'};
    process.exitCode = 2;
  }
  console.log(JSON.stringify(result, null, 2));
}
module.exports = {plan, review};
