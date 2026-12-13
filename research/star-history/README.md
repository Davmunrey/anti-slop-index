# Catalog star history

The initial file contains 482 recorded star totals for the 348 GitHub repositories in the [catalog at 520d22a](https://github.com/Davmunrey/anti-slop-index/tree/520d22a5996b43d17c9657849158378e86ccdc6a/index). Of these, 215 repositories have one date, 132 have two and one has three.

| Date recorded | Repositories observed |
| --- | ---: |
| 2026-12-07 | 133 |
| 2026-12-08 | 287 |
| 2026-12-12 | 59 |
| 2026-12-13 | 3 |

## How to reproduce the selection

Walk the first-parent history of `main` through the commit above, oldest first. Compare the JSON entries under `index/*/*.json` with the previous tree. Count only new or changed observations of the repository, `stats.checked` and `stats.stars`. An edit to a description or license does not count as another check. Pull requests [#1](https://github.com/Davmunrey/anti-slop-index/pull/1) and [#2](https://github.com/Davmunrey/anti-slop-index/pull/2) supplied dated GitHub Actions refreshes merged into this history.

Use the name from the current catalog, matching case-insensitively. Several entries can describe folders within the same repository. They share its stars. Skip the web-only entry, repositories removed from the catalog and any observation without an explicit date and a nonnegative integer count. The current catalog has no bot-owned entries.

Keep the last recorded observation per repository and date. Of 543 eligible file observations, 56 repository-date pairs had more than one count. The last commit resolved 55 of them. One case remained ambiguous. On December 7 the [design entry](https://github.com/Davmunrey/anti-slop-index/blob/0d1ad2bd5262719ea06b41e6f07026b4937054c6/index/design/anthropics--skills--frontend-design.json) for `anthropics/skills` recorded 205,471 stars and the [slides entry](https://github.com/Davmunrey/anti-slop-index/blob/0d1ad2bd5262719ea06b41e6f07026b4937054c6/index/slides/anthropics--skills--pptx.json) recorded 205,473 in the same commit. The snapshot omits that repository on that date.

Read each date as the catalog's `stats.checked` calendar date. The original entries omit time and zone. The three December 13 checks were committed at 00:08 +01:00, still December 12 UTC. Counts on consecutive dates can be less than 24 hours apart. Leave gaps empty. Compare totals only for repositories present on both requested dates. The December 12 and 13 sets have no shared repositories.

## Source commits

Each row counts the observations retained from the linked tree after resolving later updates.

| Date recorded | Commit | Retained |
| --- | --- | ---: |
| 2026-12-07 | [`0d1ad2b`](https://github.com/Davmunrey/anti-slop-index/commit/0d1ad2bd5262719ea06b41e6f07026b4937054c6) | 133 |
| 2026-12-08 | [`94afaf0`](https://github.com/Davmunrey/anti-slop-index/commit/94afaf034e692f90eb727ad8752900136065f0e6) | 79 |
| 2026-12-08 | [`0e31d3e`](https://github.com/Davmunrey/anti-slop-index/commit/0e31d3eef13e28bb53e9ee56d539f1ec5ffed7e8) | 53 |
| 2026-12-08 | [`b80bc93`](https://github.com/Davmunrey/anti-slop-index/commit/b80bc93be9ad6eb1dea93942a1809ab6817f002b) | 3 |
| 2026-12-08 | [`42c6213`](https://github.com/Davmunrey/anti-slop-index/commit/42c62133e77ca80fd9dfa70b4e4e515a13ef9c2a) | 1 |
| 2026-12-08 | [`584c80e`](https://github.com/Davmunrey/anti-slop-index/commit/584c80ec86bb484bab9b817c82ccfe73e30619e7) | 12 |
| 2026-12-08 | [`725333c`](https://github.com/Davmunrey/anti-slop-index/commit/725333c388f8c6485459ccecf5ab5638d69dba4c) | 67 |
| 2026-12-08 | [`0534e7a`](https://github.com/Davmunrey/anti-slop-index/commit/0534e7a7d7924235513854c0994edddd23ee4f46) | 22 |
| 2026-12-08 | [`140a79e`](https://github.com/Davmunrey/anti-slop-index/commit/140a79e3273b77c46b42597880699bc293608a65) | 50 |
| 2026-12-12 | [`da8654b`](https://github.com/Davmunrey/anti-slop-index/commit/da8654b117fa4c25cede40e5fb6a51386c670c89) | 47 |
| 2026-12-12 | [`06e1d0e`](https://github.com/Davmunrey/anti-slop-index/commit/06e1d0ec7f5ef6502efb3bd7a427ecb23bd7f9ce) | 12 |
| 2026-12-13 | [`bb34790`](https://github.com/Davmunrey/anti-slop-index/commit/bb34790e62abbdbb39724e7622aac37c219e81b5) | 3 |

## Daily snapshots

[GitHub Actions](../../.github/workflows/stars.yml) collects one total for each public repository at 03:41 UTC. The schedule can run late. A separate job publishes two JSON files on the `star-history` data branch. [History](https://github.com/Davmunrey/anti-slop-index/blob/star-history/history.json) covers the last 60 calendar days. [Trends](https://github.com/Davmunrey/anti-slop-index/blob/star-history/trends.json) compares the most recent date with dates 1, 7 and 30 days earlier. Missing observations give `null`. Counts are net changes. A total alone cannot identify individual stars gained or removed.

A read-only token collects public totals. This job never reads team consoles, review reports, local model usage or GitHub user lists. The publisher checks the previous commit before updating the data branch. A failed run leaves the previous data in place.
