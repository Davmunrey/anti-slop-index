// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
'use strict';
const assert = require('node:assert/strict');
const {approved, numberFrom, evaluate} = require('../.github/ci/owner.cjs');
const owner = {id: 108531295, login: 'Davmunrey'};
const other = {id: 23, login: 'guest'};
const sha = 'a'.repeat(40);
const pr = {state: 'open', number: 2, base: {ref: 'main', repo: {full_name: 'Davmunrey/anti-slop-index'}},
  head: {sha}, user: other};
const yes = {user: owner, state: 'APPROVED', commit_id: sha};
const self = {...pr, number: 1, user: owner};
const signal = {path: '.github/workflows/owner-signal.yml', display_title: 'Review request 2', event: 'pull_request_review'};
assert.equal(numberFrom({workflow_run: signal}), 2);
assert.equal(numberFrom({inputs: {pull_number: '14'}}), 14);
for (const override of [{event: 'push'}, {display_title: 'Review request 2/../1'}, {path: 'other'}])
  assert.throws(() => numberFrom({workflow_run: {...signal, ...override}}));
assert(approved(self, []));
assert(!approved({...self, draft: true}, []));
assert(!approved(pr, []));
assert(approved(pr, [yes, {...yes, state: 'COMMENTED'}]));
for (const override of [{state: 'DISMISSED'}, {state: 'CHANGES_REQUESTED'}, {commit_id: 'b'.repeat(40)}])
  assert(!approved(pr, [yes, {...yes, ...override}]));
for (const user of [other, {...owner, id: 2}, {...owner, login: 'copy'}])
  assert(!approved(pr, [{...yes, user}]));

async function check(pull, same, reviews, expected, updated = pull) {
  const states = [];
  let reads = 0;
  const api = async (path, data) => {
    if (path === 'statuses/' + sha) {
      assert.equal(data.context, 'Owner approval');
      states.push(data.state);
      return;
    }
    if (path === 'pulls/' + pull.number) return reads++ ? updated : pull;
    if (path === 'pulls?state=open&base=main&per_page=100&page=1') return same;
    if (path === 'pulls/2/reviews?per_page=100&page=1') return reviews;
    if (path === 'pulls/2/reviews?per_page=100&page=2') return [yes];
    throw Error('Unexpected request');
  };
  if (expected === 'error') await assert.rejects(evaluate(pull.number, api));
  else await evaluate(pull.number, api);
  assert.deepEqual(states, ['pending', expected === 'error' ? 'failure' : expected]);
}
(async () => {
  await check(self, [self], [], 'success');
  await check(self, [self, pr], [], 'failure');
  await check(pr, [pr], [yes], 'success');
  await check(pr, [pr], Array(100).fill({...yes, user: other}), 'success');
  await check(pr, [pr], [yes], 'error', {...pr, head: {sha: 'b'.repeat(40)}});
  await check(pr, [pr], null, 'error');
  await check(pr, [], [], 'error');
})().catch(error => { console.error(error); process.exitCode = 1; });
