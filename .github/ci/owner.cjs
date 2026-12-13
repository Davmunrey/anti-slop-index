// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
'use strict';
const fs = require('node:fs');
const repo = 'Davmunrey/anti-slop-index';
const owner = user => user?.id === 108531295 && user.login === 'Davmunrey';

function numberFrom(event) {
  const run = event.workflow_run;
  if (run && (run.path !== '.github/workflows/owner-signal.yml' ||
      !['pull_request', 'pull_request_review'].includes(run.event))) throw Error('Unexpected trigger');
  const value = run ? /^Review request ([1-9]\d{0,8})$/.exec(run.display_title)?.[1] : event.inputs?.pull_number;
  if (typeof value !== 'string' || !/^[1-9]\d{0,8}$/.test(value)) throw Error('Invalid PR number');
  return Number(value);
}

function approved(pr, reviews) {
  if (pr.draft) return false;
  if (owner(pr.user)) return true;
  let accepted = false;
  // GitHub returns reviews in submission order. A comment alone is neutral.
  for (const review of reviews) {
    if (!owner(review.user) || ['COMMENTED', 'PENDING'].includes(review.state)) continue;
    accepted = review.state === 'APPROVED' && review.commit_id === pr.head.sha;
  }
  return accepted;
}

async function list(api, path) {
  const items = [];
  for (let page = 1; page <= 50; page++) {
    const rows = await api(path + (path.includes('?') ? '&' : '?') + 'per_page=100&page=' + page);
    if (!Array.isArray(rows)) throw Error('Expected a list');
    items.push(...rows);
    if (rows.length < 100) return items;
  }
  throw Error('Incomplete review data');
}

async function evaluate(n, api) {
  const pr = await api('pulls/' + n);
  if (pr.state !== 'open' || pr.base.ref !== 'main' || pr.base.repo.full_name !== repo) return;
  const sha = pr.head.sha;
  if (!/^[a-f0-9]{40}$/.test(sha)) throw Error('Bad commit');
  const status = (state, description) => api('statuses/' + sha, {
    context: 'Owner approval', state, description,
    target_url: 'https://github.com/' + repo + '/pull/' + n
  });
  await status('pending', 'Checking current reviews for #' + n);
  try {
    // A commit status is shared by all PRs at the same SHA.
    const all = await list(api, 'pulls?state=open&base=main');
    const same = all.filter(item => item.head.sha === sha);
    if (!same.some(item => item.number === n)) throw Error('Head has changed');
    for (const item of same) {
      const reviews = owner(item.user) ? [] : await list(api, 'pulls/' + item.number + '/reviews');
      if (!approved(item, reviews)) {
        await status('failure', 'Waiting for @Davmunrey to approve the latest commit on #' + item.number);
        console.log('Approval outstanding on #' + item.number);
        return;
      }
    }
    const current = await api('pulls/' + n);
    if (current.state !== 'open' || current.draft || current.base.ref !== 'main' ||
        current.user.id !== pr.user.id || current.head.sha !== sha) throw Error('PR changed during check');
    await status('success', owner(current.user) ? 'PR opened by @Davmunrey' : 'Latest commit approved by @Davmunrey');
    console.log('Owner policy passed on #' + n + ' at ' + sha);
  } catch (error) {
    await status('failure', 'Unable to verify owner approval. Recheck the pull request.');
    throw error;
  }
}

async function request(path, data) {
  const response = await fetch('https://api.github.com/repos/' + repo + '/' + path, {
    method: data ? 'POST' : 'GET', redirect: 'error', signal: AbortSignal.timeout(15000),
    headers: {Authorization: 'Bearer ' + process.env.GH_TOKEN, Accept: 'application/vnd.github+json',
      'Content-Type': 'application/json', 'User-Agent': 'anti-slop-owner-review'},
    body: data && JSON.stringify(data)
  });
  if (!response.ok) throw Error('GitHub API status ' + response.status);
  return response.json();
}

module.exports = {numberFrom, approved, evaluate};
if (require.main === module) {
  const event = JSON.parse(fs.readFileSync(process.env.GITHUB_EVENT_PATH, 'utf8'));
  evaluate(numberFrom(event), request).catch(error => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
