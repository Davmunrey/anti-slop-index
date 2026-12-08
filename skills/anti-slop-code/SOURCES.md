# Sources for anti-slop-code

The skill is written in our own words. These are the projects whose ideas it draws on, read on 2026-12-07. The full notes, with how many sources back each pattern, are in [research/code.md](../../research/code.md).

| Rules | Idea | Sources |
|---|---|---|
| 1, 3 | Read first, map the reach, state assumptions | multica-ai/andrej-karpathy-skills, DietrichGebert/ponytail, lennney/stop-that-shit, MrZoyo/deslop-GPT |
| 2 | The ladder: does it need to exist, codebase, standard library, installed dependency, minimum | DietrichGebert/ponytail, lennney/stop-that-shit |
| 4, 5, 10 | Smallest complete change, nothing unrequested, clean up only what you orphaned | multica-ai/andrej-karpathy-skills, DietrichGebert/ponytail, lennney/stop-that-shit, tarek-zy/anti-slopware |
| 6, 8 | No single-use abstractions, no clever compaction | multica-ai/andrej-karpathy-skills, DietrichGebert/ponytail, MrZoyo/deslop-GPT, anthropics/claude-plugins-official |
| 7 | Match the codebase | multica-ai/andrej-karpathy-skills, DietrichGebert/ponytail, anthropics/claude-plugins-official |
| 9 | No invented imports or members | scanaislop/aislop, flamehaven01/AI-SLOP-Detector, rsionnach/sloppylint |
| 11, 12 | No hidden failures, narrow handlers, keep the cause | modem-dev/slop-scan, scanaislop/aislop, peteromallet/desloppify, tarek-zy/anti-slopware, anthropics/claude-plugins-official |
| 13 | The never-cut list | DietrichGebert/ponytail, lennney/stop-that-shit |
| 14 | No suppression in place of a fix | dmmulroy/anti-slop, scanaislop/aislop, millionco/deslop-js |
| 15, 16, 17 | Tests gated on risk, independent expected values, no weakening | DietrichGebert/ponytail, MrZoyo/deslop-GPT, tarek-zy/anti-slopware |
| 18, 19 | Comments carry what code cannot; no stubs or vague markers | miqdadbadjuber/anti-slop, scanaislop/aislop, peteromallet/desloppify |
| 20, 21 | Run the proving check, report honestly | obra/superpowers, multica-ai/andrej-karpathy-skills, DietrichGebert/ponytail, MrZoyo/deslop-GPT |
| Review and cleanup | Read-only by default, delete on evidence only | MrZoyo/deslop-GPT, lennney/stop-that-shit, tarek-zy/anti-slopware |

## Where the sources disagree, and what we chose

| Topic | What the sources say, and what we chose |
|---|---|
| Error handling | The Karpathy file says to add none for impossible cases and stops there. Ponytail and stop-that-shit add a list of handling that must stay. We kept the list (rule 13), because without it an agent can remove input validation. |
| Tests | Some sources want a test for every task, others none during cleanup. Ponytail's benchmark found both failures in practice, so rule 15 gates tests on risk. |
| Scope | "Touch only what the task needs" and "fix it properly" meet in ponytail's wording: small in solution, complete in coverage (rule 4). |
| Duplication | Scanners flag duplicates, and rules files ban premature helpers. Rule 6 keeps both: merge only what must change together. |
| Comments | Some reviewers ask for more documentation. We followed the majority: comment the reason, briefly, and do not strip comments that already do that (rule 18). |

## Evidence worth knowing

- Ponytail reports about half the code at unchanged correctness across 39 tasks, by its author's own benchmark.
- deslop-GPT's published evals show that deletion-first rules over-delete: recall of simplifications rose while preservation of behaviour fell. That is why the cleanup section defaults to preserving.
- No source shows that a comment rule or a banned-word rule improves correctness. They improve reading.
- A flat ban on log-and-continue went too far in our [eval run of 2026-12-08](../../evals/results/2026-12-08-sonnet-3runs/README.md): two of three word-count scripts written with the skill dropped their error handling. Rule 11 now bans the failure the caller never hears about, which is what the sources object to. In the [rerun](../../evals/results/2026-12-08-skill-rerun/README.md), all three scripts reported each unreadable file and exited with a failure status.
