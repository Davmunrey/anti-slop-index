// SPDX-License-Identifier: Apache-2.0
'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');
const {review, plan} = require('./check.cjs');
const image = 'sha256:' + 'a'.repeat(64);
const service = path.join(__dirname, 'service.py');
const spec = path.join(__dirname, 'requests.json');
for (const value of [[], [{method:'GET',path:'//remote',status:200}],
  [{method:'GET',path:'/',body:{},status:200}], [{method:'POST',path:'/',status:600}],
  [{method:'POST',path:'/',status:200,unknown:true}]]) {
  assert.throws(() => plan(JSON.stringify(value)));
}
assert.throws(() => review('latest',service,service,spec));
let count = 0;
const removed = [];
function fake(args, input) {
  if (args[0] === 'run') {
    for (const flag of ['--read-only','--network=none','--pull=never','--cap-drop=ALL']) {
      assert.ok(args.includes(flag));
    }
    assert.ok(args[args.indexOf('--mount')+1].endsWith('dst=/service.py,readonly'));
    return '';
  }
  if (args[0] === 'rm') return removed.push(args[2]);
  assert.equal(args[0],'exec');
  const first = count++ === 0;
  return JSON.stringify(JSON.parse(input).map(({status}, i) => ({
    status:i === 2 ? 200 : status,body:i === (first ? 0 : 1) ? false : true
  })));
}
const simulated = review(image, service, service, spec, fake);
assert.deepEqual(simulated.checks.map(x => x.result),['fixed','regression','still-failing','pass']);
assert.equal(simulated.status,'failed');
assert.equal(new Set(removed).size,2);
assert.throws(() => review(image,service,service,spec,(args, input) => {
  if (args[0] === 'exec') return '[]';
  return fake(args,input);
}));
assert.equal(removed.length,3);

// On a Docker runner exercise a real request and the missing equality on each side.
if (process.argv[2]) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(),'runtime-test-'));
  try {
    const broken = path.join(dir,'broken.py');
    fs.writeFileSync(broken,fs.readFileSync(service,'utf8').replace('<= 100','< 100'));
    const regression = review(process.argv[2],service,broken,spec);
    const fixed = review(process.argv[2],broken,service,spec);
    assert.deepEqual(regression.checks.map(x => x.result),['pass','regression','pass','pass']);
    assert.equal(regression.checks[1].head.status,422);
    assert.equal(fixed.checks[1].result,'fixed');
    assert.equal(fixed.checks[1].head.status,201);
    assert.equal(fixed.status,'passed');
    console.log(JSON.stringify({regression,fixed}));
  } finally {
    fs.rmSync(dir,{recursive:true,force:true});
  }
}
