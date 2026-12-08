# Sources for anti-slop-shipping

The skill is written in our own words. These are the projects whose ideas it draws on, read on 2026-12-08 through the GitHub API, without running any of their code. The notes on each one, and on the projects we read and left out, are in [research/shipping.md](../../research/shipping.md).

| Rules | Idea | Sources |
|---|---|---|
| 1 | Establish the scope first: journeys, users, data, outside services | fractal-nyc/software-engineering-go-launch-checklist, Taimoorkhan1122/prod-readiness, cyesuta/Code-Guardian-Aegis |
| 2 | Decide what applies, give a reason for each check left out, build nothing to fill a list | fractal-nyc/software-engineering-go-launch-checklist, PinoyFreeCoder/deployment-checklist, oskar-makarov/pipeline-md, Taimoorkhan1122/prod-readiness |
| 3 | Access checked on the server for every route; an ID in the request is not ownership | shieldfy/API-Security-Checklist, boxed-dev/vibe-coding-security, fractal-nyc/software-engineering-go-launch-checklist, oskar-makarov/pipeline-md, addyosmani/agent-skills |
| 4 | Secrets stay on the server and out of the bundle and the repository | PinoyFreeCoder/deployment-checklist, boxed-dev/vibe-coding-security, thedaviddias/Front-End-Checklist, oskar-makarov/pipeline-md, addyosmani/agent-skills |
| 5 | Validate on the server; model output is untrusted input | shieldfy/API-Security-Checklist, PinoyFreeCoder/deployment-checklist, addyosmani/agent-skills, Taimoorkhan1122/prod-readiness, boxed-dev/vibe-coding-security |
| 6 | Limits on sign-in and costly calls; token caps, timeouts and a plan for a provider failure | shieldfy/API-Security-Checklist, PinoyFreeCoder/deployment-checklist, boxed-dev/vibe-coding-security, oskar-makarov/pipeline-md, Taimoorkhan1122/prod-readiness, fractal-nyc/software-engineering-go-launch-checklist |
| 7 | Loading, empty and error states; real error pages; debug off | oskar-makarov/pipeline-md, fractal-nyc/software-engineering-go-launch-checklist, datamade/site-launch-checklist, PinoyFreeCoder/deployment-checklist, shieldfy/API-Security-Checklist, thedaviddias/Front-End-Checklist |
| 8 | Account flows finished: reset, verification, sign-out on the server, deletion that removes data | fractal-nyc/software-engineering-go-launch-checklist, PinoyFreeCoder/deployment-checklist, thedaviddias/Front-End-Checklist, addyosmani/agent-skills |
| 9 | Errors reported, logs without secrets, a health check | mercari/production-readiness-checklist, addyosmani/agent-skills, PinoyFreeCoder/deployment-checklist, kgoralski/microservice-production-readiness-checklist |
| 10 | No demo residue: placeholders, test keys, missing favicon or share image | addyosmani/agent-skills, datamade/site-launch-checklist, thedaviddias/Front-End-Checklist |
| 11 | Checks outside the code go to the owner, and a backup counts once a restore has run | fractal-nyc/software-engineering-go-launch-checklist, mercari/production-readiness-checklist, PinoyFreeCoder/deployment-checklist, kgoralski/microservice-production-readiness-checklist |
| 12 | Legal text needs a person who knows the law; the agent drafts | fractal-nyc/software-engineering-go-launch-checklist, thedaviddias/Front-End-Checklist |
| 13 | Run the journeys, failures included, and try another user's record | addyosmani/agent-skills, fractal-nyc/software-engineering-go-launch-checklist, oskar-makarov/pipeline-md, boxed-dev/vibe-coding-security |
| 14 | Three states with evidence; what does not count as evidence | Taimoorkhan1122/prod-readiness, PinoyFreeCoder/deployment-checklist, fractal-nyc/software-engineering-go-launch-checklist, DG10Labs/ready-to-ship-audit-agent-skill |
| 15 | A verdict that follows from the checks and does not bend to a deadline | PinoyFreeCoder/deployment-checklist, fractal-nyc/software-engineering-go-launch-checklist, Taimoorkhan1122/prod-readiness, addyosmani/agent-skills |
| Overcorrection | Report without editing; no invented risks or numbers | PinoyFreeCoder/deployment-checklist, Taimoorkhan1122/prod-readiness, fractal-nyc/software-engineering-go-launch-checklist |

## Where the sources disagree, and what we chose

| Topic | What the sources say, and what we chose |
|---|---|
| How much process | addyosmani's skill, Mercari's list and the microservice checklist assume feature flags, staged rollouts, on-call rotations and error budgets. pipeline-md starts from a hosted backend and a first month at near zero cost. We kept what both kinds need and made applicability the first decision (rule 2), so a small app is not padded with a large team's machinery. |
| Report or fix | The audits by PinoyFreeCoder, prod-readiness, fractal-nyc and DG10Labs only report. addyosmani's checklist is something to complete. The skill fixes what the task covers while building, and only reports when the question is whether the app is ready. |
| How many grades | The sources use blocker, should and nice, or service levels tied to a target, or pass, fail, unknown and not applicable. We kept three states for a check (rule 14) and three verdicts (rule 15). Each state says what to do next. |
| Bot challenges and unguessable IDs | Three sources ask for a CAPTCHA on public forms, and the API checklist asks for random IDs in place of counters. Neither replaces a server-side ownership check, so the skill asks for limits and that check (rules 3 and 6), and leaves the choice of a challenge to the app. |

## Evidence worth knowing

- None of these projects measures whether its checklist prevents incidents. addyosmani defines two eval cases for launch decisions, one with a sponsor pushing for a go, and publishes no results. prod-readiness and DG10Labs test their own scripts, not the effect of an audit.
- boxed-dev quotes a third-party scan of 5,600 generated apps with over 2,000 critical vulnerabilities. We did not check that study.
- The scorer's [shipping rules](../../scorer/rules/shipping.json) count six of these gaps that a regular expression can see in one file. Most of the skill, such as ownership checks and restored backups, needs the app to be run.
