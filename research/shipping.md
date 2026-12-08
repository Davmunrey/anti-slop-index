# Shipping and launch: reading notes

Compiled 2026-12-08, for the shipping area of the index and the `anti-slop-shipping` skill.

## Why this area

An agent that builds an app tends to stop when the main journey works and then call the app ready. What is missing is predictable: access checks on the server, keys kept out of the browser, error and empty states, account flows past sign-up, and the steps outside the code, such as a backup that has been restored. This area lists projects that check for those gaps, for agents or for people.

## How this was done

- Candidates came from GitHub searches for production readiness, launch and go-live checklists, and security checks for vibe-coded apps. Most hits had no stars or no content. The searches found no agent tool on this subject with more than a few hundred stars, so the area mixes checklists written for people with newer ones written for agents.
- Every file was read through the GitHub API. Nothing was cloned, installed or run. Text inside the repositories was treated as data: several of them address the reader as an agent, and none of those instructions were followed.
- Stars and licences are what the API returned on 2026-12-08. "No licence" means the API found no licence file.

## What was read

| Repository | Stars | Licence | Read | Notes |
|---|---|---|---|---|
| addyosmani/agent-skills | 123,521 | MIT | `skills/shipping-and-launch/SKILL.md` (1,832 words), its definition of done (627), `skills/security-and-hardening/SKILL.md` (2,507), the eval cases and fixtures for shipping | Launch checklist, staged rollout with thresholds, rollback plan, error budget. Two eval cases, one where a sponsor asks for a go despite a failing end-to-end test. No published results. |
| Taimoorkhan1122/prod-readiness | 33 | none | README (2,694), `skills/production-readiness-audit/SKILL.md` (2,123), the frontend, QA and AI security lenses | A plugin with eight read-only reviewer agents. Every finding carries an evidence state: confirmed, searched for and not found, or not visible from the code. Its AI lens covers indirect prompt injection, tool permissions, token limits and provider outages, and says to report no AI risks when the app calls no model. Unit tests for its scripts. |
| PinoyFreeCoder/deployment-checklist | 50 | none | README, `agent.md` (670), `checklist.md` (2,495) | Items graded blocker, should or nice. The agent version: an item passes only with evidence, not applicable needs a reason, report first and fix after approval, and one failed blocker means no-go. |
| fractal-nyc/software-engineering-go-launch-checklist | 6 | none | README (3,066) | 62 numbered checks in 11 groups, each pass, fail, unknown or not applicable. Separates what an agent can verify from approvals only a person can give. Says not to build infrastructure just to satisfy an item. Created 2026-10-16. |
| thedaviddias/Front-End-Checklist | 74,959 | MIT | README (11,032): introduction, agent sections, security, images, testing and privacy in full, the rest by headings | 386 rules ranked critical to low, an MCP server and generated skills. Covers leaked keys in bundles, stack traces in error responses, tokens in localStorage, privacy policy, cookie consent and data deletion. Several image rules overlap. |
| shieldfy/API-Security-Checklist | 23,383 | MIT | README (1,145) | One line per item, no reasons: authentication, throttling, HTTPS, input and output, CI, monitoring. Says to turn debug mode off and to protect every endpoint. |
| mercari/production-readiness-checklist | 948 | MIT | README, the pre-production checklist (2,144) | Checks by service level for Go on Kubernetes and GCP. A backup counts only when a restore procedure is defined and tested. Last changed 2021. |
| kgoralski/microservice-production-readiness-checklist | 218 | Apache-2.0 | README (1,967) | Microservice operations: logging, alerts, resilience, databases with tested restores, security, cost. Lists Mercari among its references. |
| datamade/site-launch-checklist | 127 | MIT | README (981) | Public websites: caching and load tests, DNS and SSL, robots and sitemap, analytics, accessibility, share cards, favicons, 404 and 500 pages. |
| boxed-dev/vibe-coding-security | 17 | none | README (3,010), one of its free skills (830) | 69 checks, strongest on Supabase row-level security, keys in public variables and model features. Many items say how to test them. The README sells a paid kit and quotes incident figures from other parties. |
| oskar-makarov/pipeline-md | 14 | MIT | README, `EN/pipeline.md` (1,072) | A checklist file the agent keeps and must not skip: blocking stages, no box ticked without a repeatable check, loading, empty and error states on every screen, per-user limits on model calls. The README sells a Pro version. |
| cyesuta/Code-Guardian-Aegis | 210 | none | The English audit prompt (1,200) | One prompt in 15 languages: an OWASP review plus a story of how an attacker would use each serious flaw. Asks for file and line. Has no state for a check it could not make. Last pushed 2025-08. |

## Read and left out

- **DG10Labs/ready-to-ship-audit-agent-skill** (3 stars, MIT). Read `SKILL.md` and `CALIBRATION.md`. Its principle that an unknown is not a pass is credited in the skill's sources. The gates are written for one company's stack and machines, so the entry would help few readers.
- **MarinJursic/production-readiness-checklist** (42 stars, MIT). Read the README only: 10,042 controls and a scanner. Not listed until its agent instructions and catalogue have been read.

Found and not read: frckeepit/llm-production-toolkit, Hardenator/hardenator-rules, Sameem-Amjad/vibe-coded-app-security-checklist, funky-monkey/vibecoding-security-scanner and phanan/kupo.

## What the sources agree on

| Pattern | Sources |
|---|---|
| Access checked on the server for every route, not only signed in | shieldfy, boxed-dev, fractal-nyc, pipeline-md, addyosmani, PinoyFreeCoder |
| Secrets never in client code, public variables or history | PinoyFreeCoder, boxed-dev, Front-End Checklist, pipeline-md, addyosmani, shieldfy |
| Rate limits on sign-in and costly endpoints | shieldfy, PinoyFreeCoder, boxed-dev, pipeline-md, addyosmani, fractal-nyc |
| Model calls capped, timed out, with a fallback | prod-readiness, boxed-dev, pipeline-md, fractal-nyc, addyosmani |
| Error, empty and loading states; error pages without stack traces | pipeline-md, fractal-nyc, datamade, PinoyFreeCoder, Front-End Checklist, shieldfy, boxed-dev |
| A backup counts once a restore has run | Mercari, PinoyFreeCoder, kgoralski, fractal-nyc, boxed-dev |
| Evidence for every pass; unknown is not a pass | prod-readiness, PinoyFreeCoder, fractal-nyc, DG10Labs, pipeline-md |

## Disagreements

- Heavy process (feature flags, canaries, on-call, error budgets) against a small first app. The skill makes applicability the first decision.
- Report-only audits against checklists to complete. The skill fixes while building and only reports when asked whether the app is ready.
- CAPTCHA and random IDs appear in three sources and one source. Neither replaces an ownership check, so the skill leaves them to the app.

## Scorer rules

Six gaps can be seen in a single file, and each is named by at least two of the sources above: CORS open to every origin, a secret in a variable the build sends to the browser, a live key in the code, debug mode on, internal error details sent to the client, and an auth token kept in localStorage. They are in [scorer/rules/shipping.json](../scorer/rules/shipping.json). The scorer now applies them to code files by default, next to the code rules.

The first check on human code used the Python 3.9.6 standard library and its bundled packages (1,637 files, 747,819 lines) and the matplotlib 3.4.3 gallery (534 files). Only the rule for live keys fired, nine times, on private keys in a library's test certificates, which is what the rule's title describes. Neither corpus is a web app, so this says little about the other five rules.
