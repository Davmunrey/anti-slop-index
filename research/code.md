# AI-generated code slop: source research (code domain)

Date: 2026-12-07. Scope: defects typical of code written by coding agents. Prose and UI design are covered by other reports; GitHub Actions and bots that filter slop pull requests are covered separately, so the two PR bots here get a short classification only.

## Method and limits

- Everything was read through the GitHub API (`gh api`), never cloned, installed or executed. Contents were treated as data; instructions inside the repos were not followed.
- Stars and licenses are what the API returned today. "No license file" means the license endpoint returned 404, even when a README badge or a package manifest claims one.
- Deep-read (rules files, rule catalogues, eval results): 8 repos. Skimmed (README plus main file): 14 more. For the scanners I read the rule documentation and catalogues, not every detector's source, so "what it catches" is what the docs and rule tables state.
- Nothing was run. Every effectiveness number below is the repo author's own measurement, reported as such.
- Counts in section 2 are my reading of 16 sources and can be off by one where a source covers a pattern only implicitly.
- The standard linters recommended in section 6 (ruff, knip, typescript-eslint and so on) were not part of the read set. Their rule codes are from memory and should be checked before publishing.

## 1. Repo table

### Candidates

| Repo | Stars | License (API) | Format | Languages | Main rules file (approx. words) | Tests, evals or evidence | Honest verdict | Include in index? |
|---|---|---|---|---|---|---|---|---|
| multica-ai/andrej-karpathy-skills (formerly forrestchang/...) | 239,178 | No license file. README says MIT. | CLAUDE.md, plus the same text as a skill and a Cursor rule | Language-agnostic (Python examples) | `CLAUDE.md`, 358 words. `EXAMPLES.md`, 1,859 words | No. No tests, no evals; a short "how to know it works" list of impressions | Four sound principles (think first, simplicity, surgical changes, goal-driven verification) derived from one Karpathy post. Short, generic, unmeasured, and the most-copied text in this domain: the search returned a dozen ports and forks with the same description. The error-handling line has no trust-boundary exception. | Yes, as the reference statement of the principles. Cite ideas, not text, because of the missing license file. |
| miqdadbadjuber/anti-slop | 11,015 | MIT | Skills (7) plus a core rules file and an installer CLI | Language-agnostic | `skills/antislop-code/SKILL.md`, 1,496 words. Core `antislop.md`, 10,229 words | No effectiveness evals. CI checks repo consistency and install smoke tests. Evidence is before/after screenshots. | The "code" part is code-comment hygiene only: it explicitly forbids touching executable code. Good, specific comment taxonomy with a keep-list. The rest of the repo is UI, copy, accessibility, mobile layout and pixel cloning (40 numbered rules, a mandatory pass/fail report). Heavy machinery around it: install wizard, mode announcements, an "extremely important" wrapper. | Yes for comments only. It belongs mainly in the design and prose indexes. |
| dmmulroy/anti-slop | 6,649 | MIT | Linter rules (Oxlint JS plugin, meant to be vendored), plus an install skill | TypeScript, JavaScript, optional Effect group | `README.md`, 2,432 words. 18 generic and 5 Effect rules in `src/rules` | Yes for the rules: a RuleTester suite per rule and CI. No data on agent output. | Deterministic and well tested, but openly one person's taste. Several rules are far stricter than mainstream TypeScript practice (no `unknown` in signatures, no `typeof` narrowing, no module mocking, no "shape" in names). The author's own README tells readers to prefer cloudflare/oxlint-config. | Yes, as a rule catalogue. Link the Cloudflare config as the maintained option. |
| peteromallet/desloppify | 4,208 | NOASSERTION: custom "Open Source Native License" v0.2 (free internal use, paid tiers for some commercial redistribution). Not OSI. | Harness: Python CLI plus per-agent skill files | 29 claimed. Full depth for TypeScript, Python, C#, C++, Dart, GDScript, Go, Rust | `docs/SKILL.md`, 1,986 words | Large test suite (546 files under test paths). No published measurement that the loop improves code. | The most complete "scan, score, review, triage, fix, rescan" loop, with real anti-gaming design. But the score is 75% LLM opinion, the skill tells the agent to fix things thoroughly rather than minimally, and it tells the agent to open pull requests against the tool's own repo. | Yes, with caveats on license, scope and score-chasing. |
| deterministic-machines/deslop-please | 1,751 | MIT | Linter (Rust binary, tree-sitter) | Rust, TypeScript, JavaScript, Go, Python, Swift | `README.md`, 578 words. 7 lints | End-to-end tests with fixtures and variants. No effectiveness data. Two weeks old. | Narrow and original: structural lints based on Ousterhout's deep modules and narrow interfaces. Nothing else here checks structure this way. Default install is a curl-pipe-shell script. | Yes. Unique coverage of structure. |
| scanaislop/aislop | 814 | MIT | Scanner CLI (wraps formatters and linters, adds its own rules), agent hooks, MCP server, GitHub Action | TypeScript, JavaScript, Python, Go, Rust, Ruby, PHP, C#, C/C++, Java, Scala | `docs/rules.md`, 3,905 words | Tests (vitest). A false-positive benchmark harness over GitHub Trending repos and a written research protocol. Results are not committed. | The broadest deterministic catalogue of AI-specific code patterns. Its own rules are mostly regex over masked source, not full parsing. Telemetry is on by default. The docs frame the project as a route to an enterprise product. | Yes. Best single list of checkable patterns. Note telemetry. |
| MrZoyo/deslop-GPT | 145 | MIT | Skill (deletion-first cleanup) with 5 reference files and an eval corpus | Language-agnostic (evals in Python) | `skills/deslop/SKILL.md`, 2,219 words. References about 6,000 more | Yes, and the most honest in the set: paired delete/preserve cases, destructive mutants, with-skill versus baseline runs, published failures. | Small audience, highest rigour. Unique material on test bloat, verification theatre and closed justification loops. Its own data shows the over-deletion risk of deletion-first skills. | Yes, strongly, despite the star count. |
| peakoss/anti-slop | 897 | AGPL-3.0 | GitHub Action | Language-agnostic (PR metadata) | Not read in depth | Claims 33 checks derived from 130+ reviewed slop PRs | PR gate: scores branch, size, title, description, template, commits, files and contributor history, then labels or closes. It does not inspect code quality. | Not in the code index. Covered by the PR-bot report. |
| flamehaven01/AI-SLOP-Detector | 129 | MIT | Scanner (Python CLI), VS Code extension, MCP server, Claude skill | Python (39 rules), JavaScript/TypeScript (8), Go (6), Rust (4) | `docs/PATTERNS.md`, 6,234 words | Tests, including one that keeps docs and rule registry in sync. "Measurement packets" that the repo itself says are not accuracy benchmarks. | Real ideas: "hollow code" rules (constant-return stubs, ignored parameters, failure reported as success, phantom imports and members) and an agent work order that forbids making findings vanish. Buried in a very large volume of documentation (283 KB changelog, 140 KB release notes, version 3.22 in eleven months). The core Python rule names overlap with sloppylint, which is a month older. | Maybe. Link for Python hollow-code checks, with the caveat. |
| rsionnach/sloppylint | 93 | No license file. `pyproject.toml` says MIT. | Linter (Python CLI) | Python | `README.md`, about 1,100 words | True-positive and false-positive corpora in tests | Earliest statement of two useful ideas: hallucinated imports and cross-language API leakage (`.push()`, `.equals()`, `.length` in Python). Not updated since December 2025. README cites statistics without sources. | No. Stale; a type checker plus a dependency checker covers it. Credit as origin. |
| millionco/deslop-js | 60 | MIT | Analyzer library and CLI | JavaScript, TypeScript | `README.md`, about 2,000 words | Tests and CI. Findings carry confidence tiers. | Solid deterministic analyzer: unused files, exports and dependencies, cycles, duplicate blocks and types, identity wrappers, TypeScript escape hatches. Overlaps heavily with knip. Last pushed June 2026. | Optional. Useful where knip is not used. |
| skew202/antislop | 18 | No license file. `Cargo.toml` says MIT OR Apache-2.0. | Linter (Rust, regex plus tree-sitter), LSP, Action | Many (regex is language-agnostic) | `config/patterns/core.toml` | Benchmarks measure speed only | Word-matching for TODO, "for now", "hopefully", "not implemented". Claims zero false positives, which its own broad patterns contradict. | No. |
| tarek-zy/anti-slopware | 8 | MIT | Plugin with 10 skills | 13 language notes (C, C++, C#, Dart, Go, Java, JavaScript, PHP, Python, Ruby, Rust, shell, SQL) | `skills/anti-slopware/SKILL.md`, 1,265 words. `test-slop` and `error-slop` are separate skills | One worked example with a verify script. No evals. Ten days old. | Almost no adoption, but two of the most careful rule texts read: `test-slop` proves a weak test by breaking the code and showing the test still passes; `error-slop` separates hidden failures from deliberate handling. | Yes for those two skills as references. Flag low adoption. |
| loophalt/mergegate | 6 | MIT | GitHub Action (single-file Python) | Language-agnostic (PR metadata) | Not read in depth | None seen. Four days old. | PR triage: a weighted slop score from seven named signals (huge diff with thin description, no tests, boilerplate description and so on), duplicate-PR detection, AI-disclosure policy. | Not in the code index. Covered by the PR-bot report. |
| anthropics/claude-code | 158,421 | No standard license. `LICENSE.md` reserves all rights under commercial terms. | n/a | n/a | n/a | n/a | The repo no longer ships plugins. `plugins/` holds only a README that points to anthropics/claude-plugins-official. | No. See the next table. |

### Found by extra searches

| Repo | Stars | License (API) | Format | Languages | Main rules file (approx. words) | Tests, evals or evidence | Honest verdict | Include in index? |
|---|---|---|---|---|---|---|---|---|
| DietrichGebert/ponytail | 206,495 | MIT | Rules file mirrored for about ten agents, 6 skills, hooks | Language-agnostic | `AGENTS.md`, 473 words. `skills/ponytail/SKILL.md`, 592 words | Yes. A/B benchmark against no skill: 39 tasks, 5 runs each, hidden checks, mutation checks on the agent's own tests, a robustness audit on weak models. Self-run by the author. | The best-evidenced rules file in this domain and a major miss in the original list. Its core is a six-step ladder for the smallest complete change, with an explicit never-cut list. Short. | Yes. Top entry alongside the Karpathy file. |
| anthropics/claude-plugins-official | 49,365 | Apache-2.0 | Agent definitions inside plugins | Language-agnostic, with TypeScript and React preferences baked in | `code-simplifier`, 433 words. `silent-failure-hunter`, 1,170 words | None | The official simplifier and the review toolkit (comment analyzer, silent-failure hunter, test analyzer, type-design analyzer). Useful as checklists. Two portability problems: the simplifier lists one project's style preferences as standards, and the failure hunter refers to one project's logging functions and error-ID files. | Yes, as official references, with those caveats. |
| lennney/stop-that-shit | 4,213 | MIT | Skill plus enforcing hooks ("Guard") for several agent hosts | Language-agnostic | `SKILL.md`, 1,306 words | Paired good/bad cases and a large hook test suite. Effect on models is stated as one maintainer's anecdote. | Unique focus: unrequested checksums and hardening, scope creep, editing during a read-only review, and repeated verification. Task modes (review, answer, change) with optional file locks enforced by hooks. The guard machinery is itself large. | Yes. |
| obra/superpowers | 334,363 | MIT | Skill library | Language-agnostic | `verification-before-completion`, 580 words. `systematic-debugging` was read on 2026-12-08 for a chat style credit, in [second-sources.md](second-sources.md) | Not assessed | General agent-workflow library, not an anti-slop repo. Its verification skill is the canonical text for "no completion claim without fresh evidence". | Link that one skill only. |
| JayPokale/Chisle | 1,327 | MIT | Rules file | Language-agnostic | `AGENTS.md`, 357 words | Benchmark charts in the README, not examined | Ponytail's ladder almost step for step, combined with terse-prose and token-saving rules. | No. Derivative. |
| modem-dev/slop-scan | 343 | MIT | Scanner CLI | JavaScript, TypeScript | README; about 10 rules, each with its own README | Yes. Pinned benchmark: 9 known AI-built repos against 9 mature repos frozen before 2025. | Small, focused, evidence-minded. Rules target catch-block behaviour, pass-through wrappers and generic casts. Has a delta mode for CI. | Yes, as a JavaScript/TypeScript tool. |
| cloudflare/oxlint-config | 425 | Apache-2.0 | Shared Oxlint config | TypeScript, JavaScript | README head only | Not assessed | Named by dmmulroy as the maintained home for most of his rules. I did not verify which rules it adopted. | Yes, as the maintained alternative, pending that check. |
| ilindaniel/ponytail-lite | 267 | MIT | Single `AGENTS.md` | Language-agnostic | 2.5 KB, not opened | None | A cut-down copy of ponytail. | No. Derivative. |

Also seen and not opened: many single-file ports of the Karpathy text; dabit3/deslop (36 stars, no license); a long tail of zero-to-ten-star "slop linter" repos.

## 2. Consolidated catalogue of code-slop patterns

### Sources counted (16)

Prompt or skill sources: **K** Karpathy CLAUDE.md, **PT** ponytail, **STS** stop-that-shit, **DG** deslop-GPT, **ASW** anti-slopware, **ANT** Anthropic code-simplifier and pr-review-toolkit, **MIQ** miqdadbadjuber antislop-code, **DES** desloppify (detectors and review prompts).

Tools: **OX** dmmulroy/anti-slop, **DP** deslop-please, **AIS** aislop, **FH** flamehaven AI-SLOP-Detector, **SL** sloppylint, **DJ** deslop-js, **XA** skew202/antislop, **SS** slop-scan.

The two PR bots and superpowers are outside the denominator and are named where relevant.

### Highest-consensus patterns

| Rank | Pattern | Count |
|---|---|---|
| 1 | Comments that restate the code | 9/16 |
| 1 | Oversized functions, deep nesting, bloat | 9/16 |
| 1 | Copy-paste duplication | 9/16 |
| 4 | Empty catch or swallowed exception | 8/16 |
| 4 | Catch that returns a default or fakes success | 8/16 |
| 4 | Claiming done without verifying | 8/16 (plus superpowers) |
| 7 | Unused imports, exports, files, dependencies | 7/16 |
| 7 | Changes outside the task (drive-by refactoring) | 7/16 |
| 9 | Single-use abstraction; pass-through wrappers; unrequested features; unreachable code; TODO placeholders; broad catch | 6/16 each |

### Comments

| Pattern | Tiny example | Sources (count) | Checkable? |
|---|---|---|---|
| Restating the code | `i += 1  # increment i` | MIQ, DES, DG, ASW, ANT, AIS, SL, XA, PT (9/16) | CHECKABLE, heuristic. AIS `trivial-comment`, XA and SL do it by matching comment words to the next line. Expect false positives. |
| Decorative banners and separators | `// ======== ROUTES ========` | MIQ, AIS (2/16). DES explicitly exempts section dividers. | CHECKABLE by regex on repeated characters. AIS `narrative-comment`. |
| Step or line-by-line narration | `// Step 1: validate` | MIQ, AIS (2/16) | CHECKABLE by regex. AIS. |
| Comments about the process, not the code (phases, what the agent changed, issue and version history) | `// Phase 2: refactored per review` | AIS, MIQ (2/16) | CHECKABLE by regex. AIS `meta-comment`. |
| Docstrings that echo the signature, or long docstrings on trivial functions | `@param price The price.` | MIQ, DES, AIS, FH (4/16) | Partly CHECKABLE. AIS for JSDoc and C# XML docs. |
| Vague TODO, FIXME, placeholder notes | `// TODO: improve this` | MIQ, DES, AIS, FH, SL, XA (6/16) | CHECKABLE by regex in all four tools. AIS spares a TODO that links an issue. |
| Hedging and deferral | `# should work for now` | XA, SL (2/16) | CHECKABLE by regex. |
| Emoji as decoration | a check-mark or rocket emoji in front of a section label | MIQ (1/16) | CHECKABLE by regex. No tool here does it for code. |
| End-of-block markers | `} // end if` | MIQ (1/16) | CHECKABLE by regex. |
| A paragraph where one line would do | four lines of history around one constraint | MIQ, PT (2/16) | JUDGEMENT. |
| Stale or wrong comments and docs | comment describes behaviour the code no longer has | DES, ANT, ASW, DG (4/16) | JUDGEMENT. |
| Removing or rewriting existing comments as a side effect | deletes a workaround note while fixing something else | K (1/16) | JUDGEMENT. A diff check can flag deleted comment lines. |

### Error handling

| Pattern | Tiny example | Sources (count) | Checkable? |
|---|---|---|---|
| Empty catch, swallowed exception | `except: pass` | DES, AIS, FH, SL, SS, ASW, ANT, DG (8/16) | CHECKABLE. ESLint `no-empty`, ruff `E722` and `S110`, AIS, SS, DES. |
| Log and carry on | `catch (e) { console.error(e) }` then continue | DES, AIS, SS, ASW, ANT (5/16) | CHECKABLE by syntax tree. AIS `swallowed-exception` and `silent-recovery`, SS, DES. |
| Catch returns a default, or failure looks like success | `catch { return [] }` | DES, AIS, FH, SS, ASW, ANT, DG, STS (8/16) | Partly CHECKABLE. DES `catch_return_default`, SS, FH `failure_as_success`, AIS `hidden-fallback`. |
| Catch-everything handlers | `except Exception:`, `throws Exception` | AIS, FH, SL, ASW, ANT, DG (6/16) | CHECKABLE. ruff `BLE001`, AIS per language. |
| Handling for cases that cannot happen; rethrow-only catch; null checks on non-nullable values | `try { return a + b } catch (e) { throw e }` | K, DES, DG, AIS, STS (5/16) | Mostly JUDGEMENT. Rethrow-only is CHECKABLE (ESLint `no-useless-catch`, AIS). Redundant null checks need type information (`no-unnecessary-condition`). |
| Speculative fallbacks and compatibility branches with no real consumer | try the new path, else silently run the old one | DG, STS, AIS, ANT (4/16) | JUDGEMENT. AIS catches a few shapes, such as chained `.get(..., {})`. |
| Cause lost on rethrow; error turned into a string or a generic error | `raise ApiError("failed")` with no `from e` | SS, ASW, DES (3/16) | CHECKABLE. ruff `B904`, SS. |
| Ignored error results | Go `_ = f()`, Rust `.unwrap()` in production, unawaited promise | AIS, FH, ASW (3/16) | CHECKABLE. errcheck, clippy `unwrap_used`, `no-floating-promises`. |
| Verification theatre: checksums, receipts, manifests or validators that nothing independent reads | writes `report.csv.sha256` that no step consumes | DG, STS (2/16) | JUDGEMENT. |
| Re-validating data that was already validated at the boundary | the same type check in every layer | DG, DES, AIS, OX (4/16) | Partly CHECKABLE. AIS `redundant-type-coercion`, OX `no-known-value-widening`. |
| Error strategies that differ module to module | throw here, return null there | DES (1/16) | JUDGEMENT. |

### Abstraction and over-engineering

| Pattern | Tiny example | Sources (count) | Checkable? |
|---|---|---|---|
| Abstraction with one use or one implementation | a strategy interface with a single strategy | K, PT, DG, DES, SL, ANT (6/16). STS implies it. | JUDGEMENT. DES `single_use` gives candidates. |
| Pass-through or identity wrappers, facade and re-export modules | `const getUser = (id) => fetchUser(id)` | DES, DG, AIS, DJ, SS, PT (6/16) | CHECKABLE. AIS `thin-wrapper`, DJ `identityWrappers`, SS, DES `passthrough`. |
| Features, options, config or flexibility nobody asked for | a `notify=False` flag and a cache on a one-line save | K, PT, STS, DG, DES, FH (6/16) | JUDGEMENT. Unused options are CHECKABLE (FH `ignored_parameter`, unused-argument lints). |
| Bloat: long functions, deep nesting, many parameters, huge files | 200 lines where 50 would do | K, DES, AIS, FH, SL, DP, DJ, ASW, ANT (9/16) | CHECKABLE by thresholds, which are arbitrary (80 lines in AIS, 150 in DES). |
| Shallow modules, leaked internals, cycles, tangles | other modules index into a queue's private array | DP, DES, DJ, ASW, AIS (5/16) | CHECKABLE. DP is the only tool with field-leak and shallow-module checks. Cycles: DJ, DES, dependency-cruiser. |
| "utils" and "helpers" dumping grounds | `utils.py` with forty unrelated functions | DES, ASW (2/16) | JUDGEMENT. |
| Rebuilding what the codebase, standard library or an installed dependency already provides; adding a dependency for a few lines | hand-written debounce next to an existing one | PT, STS (2/16) | JUDGEMENT. |
| Clever compaction (the opposite failure) | nested ternaries, dense one-liners | ANT, PT, ASW, OX, DJ (5/16) | CHECKABLE. `no-nested-ternary`, OX `prefer-effect-match`, DJ. |
| Wasteful idioms | `filter().map()` chains, copying the accumulator in `reduce`, string `+=` in a loop | OX, AIS (2/16) | CHECKABLE. OX, `oxc/no-accumulating-spread`, AIS C# rules. |
| Branch ladders that should be a table | six `elif x == ...` in a row | AIS, OX (2/16) | CHECKABLE. AIS. |

### Tests

| Pattern | Tiny example | Sources (count) | Checkable? |
|---|---|---|---|
| Assertions that cannot fail | `assert True`, `expect(1).toBe(1)` | AIS, ASW, DG (3/16) | CHECKABLE for literal cases (AIS `tautological-test`). The general case needs mutation testing, which ASW does by hand. |
| The test checks the mock | assert on the value the test told the mock to return | DG, ASW, OX, SS (4/16) | Partly CHECKABLE. OX bans module mocking outright. SS flags repeated mock setup. |
| Tests of implementation detail | exact call counts, private helpers, harmless ordering | DG, DES, ANT (3/16) | JUDGEMENT. |
| Duplicate tests, one more near-copy per correction, parameter permutations that reach the same branch | 26 tests for one behaviour | DG, ASW (2/16) | JUDGEMENT. Clone detection helps. |
| Expected value computed by the code under test | `assert f(x) == same_formula(x)` | DG, ASW (2/16) | JUDGEMENT. |
| Weakening, skipping or deleting tests to get a green run | `.skip`, a looser assertion, an "or true" after the test command in CI, a regenerated snapshot | ASW, ANT, FH (3/16). Also superpowers. | CHECKABLE on the diff: new skip markers, removed assertions, changed CI test steps. ASW re-runs the old test on the new code. |
| No test for risky new logic | a new parser with no check | PT, K, ANT, DES (4/16). Also mergegate's `no_tests` signal. | Roughly CHECKABLE: source changed and no test changed. |
| Tests nobody asked for, added for symmetry or coverage | a test file for a one-line rename | DG, PT, STS (3/16) | JUDGEMENT. |
| Snapshot overuse | large snapshots hiding a small assertion | DG, DES (2/16) | Partly CHECKABLE (share of snapshot tests). |
| Sleeping or reading the real clock in tests | `sleep(0.1)` then assert | DP, DES (2/16) | CHECKABLE. DP `time-in-test`. |
| Tests the runner never collects; skips for a dependency the test does not use | wrong name prefix, a second test with the same name | ASW, DG (2/16) | CHECKABLE: compare collected tests with test functions in the files, before and after. |
| Fake capability: a dry-run or mock that reports success in production code | falls back to a stub client when the real one fails | DG, ANT (2/16) | JUDGEMENT. |

### Dead and duplicate code

| Pattern | Tiny example | Sources (count) | Checkable? |
|---|---|---|---|
| Unused imports, variables, exports, files, dependencies | an import left after a refactor | DES, AIS, DJ, SL, K, ASW, PT (7/16) | CHECKABLE. knip, ruff `F401` and `F841`, vulture, DJ, AIS. |
| Unreachable code, constant conditions, stale flags | code after `return`, `if (false)` | DES, AIS, FH, DG, DJ, SL (6/16) | CHECKABLE. |
| Stubs and placeholder bodies | `pass`, `...`, `todo!()`, `return 0.1  # TODO` | AIS, FH, SL, XA, DES (5/16) | CHECKABLE. FH has the widest set, including constant-return and return-the-input stubs. |
| Copy-paste blocks, near-identical functions, duplicate types and constants | the same normaliser in three folders | DES, AIS, DJ, FH, SL, SS, DG, ASW, PT (9/16) | CHECKABLE. jscpd (DES wraps it), DJ, AIS `duplicate-block`, FH clone clusters. |
| Debug leftovers | `console.log`, `print`, `dbg!` | DES, AIS, FH, SL (4/16) | CHECKABLE. `no-console`, ruff `T201`, clippy `dbg_macro`. |
| Hardcoded URLs, IDs, magic numbers, path separators | `"https://staging.example.com"` in source | DES, AIS, ASW (3/16) | CHECKABLE by regex, noisy. |

### Types

| Pattern | Tiny example | Sources (count) | Checkable? |
|---|---|---|---|
| `any` | `(data as any).x` | DES, AIS, FH, DJ, OX (5/16) | CHECKABLE. `no-explicit-any`. |
| Double or chained assertions; widen then assert back | `x as unknown as User` | OX, AIS, DJ, DG, SS (5/16) | CHECKABLE. OX has two rules for this. |
| Suppression instead of a fix | `@ts-ignore`, `# noqa`, `# type: ignore`, `#pragma warning disable` | DES, AIS, FH, DJ, DG (5/16) | CHECKABLE. `ban-ts-comment`, ruff `PGH003`, FH grades by how broad the suppression is. |
| Non-null assertion | `user!.name` | DES, AIS, DJ (3/16) | CHECKABLE. |
| `unknown`, `object` or open records used as a lazy contract | `function handle(input: unknown)` | OX, SS (2/16) | CHECKABLE (OX). Contested: see section 3. |
| Ad hoc runtime narrowing instead of parsing at the boundary | `typeof x === "string"` scattered in business code | OX (1/16) | CHECKABLE (OX). Contested. |
| Assertion with no stated invariant | `value as UserId` | OX (1/16) | CHECKABLE (OX requires a marker comment). |
| Duplicate or redundant type declarations | the same interface in four files | AIS, DJ (2/16) | CHECKABLE. |
| Classic Python traps that agents repeat | mutable default argument, star import | FH, SL, AIS, DES (4/16) | CHECKABLE. ruff `B006`, `F403`. Not AI-specific. |

### Dependencies and invented APIs

| Pattern | Tiny example | Sources (count) | Checkable? |
|---|---|---|---|
| Import of a package that is not declared or does not exist | `import fastjsonx` | AIS, FH, SL (3/16). XA claims it. | CHECKABLE. knip `unlisted` and `unresolved`, deptry, AIS `hallucinated-import`, FH `phantom_import`. Also a supply-chain risk. |
| Invented members and other languages' APIs | `items.push(x)` in Python | FH, SL (2/16) | CHECKABLE. A type checker catches most of it; FH `phantom_member` checks installed packages. |
| New dependency for a small job | adds a library for one helper | PT, STS, DG (3/16) | CHECKABLE on the diff (manifest changed). STS can require approval per install command. |
| Unused, duplicated or misclassified dependencies | a runtime dependency used only for types | AIS, DJ, DES (3/16) | CHECKABLE. knip, DJ. |

### Scope of the change

| Pattern | Tiny example | Sources (count) | Checkable? |
|---|---|---|---|
| Edits unrelated to the task | a bug fix that also renames variables and adds docstrings | K, STS, PT, ASW, ANT, DG, MIQ (7/16) | JUDGEMENT. STS hooks can enforce a file list. |
| Ignoring the surrounding style and structure | new error pattern in a codebase that already has one | K, PT, ANT, ASW, DES (5/16) | Formatting is a formatter's job. Conventions are JUDGEMENT. |
| Incomplete change (the opposite failure) | fixes one caller, leaves the shared function and other callers broken | PT, STS, DES (3/16) | JUDGEMENT. |
| Editing when asked only to review or answer | "review this" ends with modified files | STS, DG (2/16) | CHECKABLE by hooks (STS). |
| Deleting existing behaviour that was not understood | removes a legacy-format branch because its test looked redundant | K, DG, FH, PT (4/16) | JUDGEMENT. FH flags a deleted function in its before/after proof. |
| Huge diff, thin description | 1,000 lines, two-sentence PR body | ASW (1/16), plus both PR bots | CHECKABLE on PR metadata. |

### Names

| Pattern | Tiny example | Sources (count) | Checkable? |
|---|---|---|---|
| Generic or numbered names | `data2`, `helper_1`, `processItem` | DES, AIS, FH, ASW, ANT (5/16) | Weakly CHECKABLE by denylist (AIS, FH). Noisy. |
| Type or trust words in names with nothing behind them | `UserShape`, `SafeInput` | OX, DG (2/16) | CHECKABLE (OX, for "shape" only). |

No source lists version-suffix clutter (`_v2`, `_new`, `_old`, `enhanced_`) as its own rule. That is a gap.

### Generated documentation

| Pattern | Tiny example | Sources (count) | Checkable? |
|---|---|---|---|
| Unrequested report, proof or summary files | `CLEANUP_SUMMARY.md` after a small fix | DG, STS (2/16) | CHECKABLE on the diff (new Markdown outside docs). |
| Docs out of step with the code | README lists a script that no longer exists | DES, DG, ASW, ANT (4/16) | Partly CHECKABLE (DES `docs_scripts_drift`). |
| Docstring promises that the body does not keep | "Compute the discount" over `return 0.1` | FH (1/16) | Heuristically CHECKABLE (FH). |
| Invented claims | made-up benchmarks or compliance badges | MIQ core rules (1/16) | JUDGEMENT. |

### Agent behaviour

| Pattern | Tiny example | Sources (count) | Checkable? |
|---|---|---|---|
| Claiming done without running anything | "tests should pass now" | K, PT, STS, DG, ASW, MIQ, FH, DES (8/16), plus superpowers | JUDGEMENT in the prompt. Enforceable with a stop hook or CI that runs the checks. |
| Silent assumptions; no questions, no trade-offs stated | picks CSV export and a file path without saying so | K, STS, PT, ASW (4/16) | JUDGEMENT. |
| Making a finding disappear instead of fixing it | adds a suppression, renames or deletes the function, lowers a threshold | FH, DES, DP, ASW (4/16) | Partly CHECKABLE: new suppressions in the diff; FH's snapshot and prove step; DES counts "won't fix" against the strict score. |
| Not reading before editing; not searching for callers | changes a signature and misses three call sites | PT, STS, DG, K (4/16) | JUDGEMENT. |
| Verification loops and repeated review with no new question | re-runs the same suite, asks another agent to check once more | STS, PT, DG (3/16) | JUDGEMENT. |
| Symptom fix; or the bug kept behind a fallback | patches one caller instead of the shared function | PT, DG (2/16) | JUDGEMENT. |
| Defensive prose in the reply | disclaimers and process notes around a small result | STS, PT (2/16) | Prose domain. |

## 3. Contradictions

**Comments: remove or add.** MIQ and PT want comments cut to the non-obvious reason, in one line (MIQ allows two). ANT's comment analyzer checks accuracy but also asks whether assumptions, side effects and rationale are documented, which pushes toward more comments. DES flags missing comments on complex code. ASW's docs skill adds docstrings in the project's style. OX requires a justification comment on every type assertion. Section dividers are slop for MIQ and AIS and explicitly exempt in DES. Best supported: comment only what the code cannot show, briefly; do not strip existing "why" comments. The length cap and the divider ban are taste.

**Tests: write or do not write.** K turns every task into "write a test, then make it pass". PT requires one small test for non-trivial logic and none for trivial changes. ANT's test analyzer looks for gaps. DG sets the budget for new tests at zero during cleanup, and STS warns against extra verification. PT's benchmark shows both failures are real: without a skill the agent left a test where one was needed in 68% of cases and wrote one where none was needed in 36%. With the skill the first number rose to 98%, and the second also rose, to 45%. Best supported: gate tests on risk (branch, loop, parser, money, security, bug fix), one test that would fail if the logic broke, and no new tests during pure deletion work.

**Defensive code: none or at the boundary.** K says no error handling for impossible scenarios and stops there. PT, STS and Chisle carry an explicit never-cut list: validation at trust boundaries, error handling that prevents data loss, security, accessibility. DES and DG exempt real boundaries. ANT's failure hunter demands logging and user feedback on every error path and so pushes toward more handling. Best supported: validate once where untrusted data enters, let failures surface inside trusted code, and narrow a handler rather than delete it. K's wording is the least safe of the group.

**Scope: surgical or thorough.** K says touch only what the request needs and only mention unrelated dead code. DES tells the agent to do large refactors with equal energy and to fix properly, not minimally. ANT's simplifier refines proactively, though only recently changed code. PT and STS give the reconciling rule: the smallest change that is complete, which includes every caller, test and fixture the change breaks, and may be a large diff. Best supported: PT and STS for ordinary tasks; a broad sweep only when cleanup is the task, behind a tool and a branch.

**Duplication against abstraction.** DES, AIS, DJ, FH and SS flag duplicates and suggest extraction. K, PT and DG ban single-use helpers and premature utilities; DG says a few repeated obvious lines can beat a shared layer; PT merges only copies that must change together. An agent fixing duplicate findings mechanically will produce exactly the wrappers the other rules ban. DP warns against mechanical moves that hide findings.

**Function length.** AIS, DES and FH flag functions over a line count. PT says to split by job and never into helpers that exist only to shorten a function; DG inlines single-use helpers. Line thresholds are a prompt for a human, not an instruction for an agent.

**Short against clear.** PT asks whether it can be one line, with the condition that the reader gets it at a glance. ANT prefers explicit code and bans nested ternaries. ASW says fewer lines is a side effect, not the goal. Agreement exists only on the condition, so the condition has to travel with the rule.

**`unknown` and runtime checks.** OX bans `unknown` in parameters, returns and aliases, bans open records, and bans `typeof` narrowing outside parsers. Mainstream TypeScript advice treats `unknown` as the safe replacement for `any`, and AIS, DES and FH flag only `any`. OX exists because an agent told "no any" moves to `unknown` and casts. Reasonable for a new codebase with schema parsing at the edges, high friction elsewhere.

**Mocks.** OX bans module mocking entirely. DG and ASW accept mocks at real boundaries (network, payment, email, clock) and flag only mocks that the test then asserts on.

**Ask or assume.** K says to stop and ask when unclear, and its examples answer a one-line request with four questions. STS says to resolve ordinary choices from context and ask only when the answer would change the result or is hard to reverse. PT builds the smallest version of a vague request and names what it skipped. Best supported: state the assumption in one line and proceed, and ask only for irreversible or result-changing choices.

**Existing dead code.** K: mention it, do not delete it. PT's review, DES, DJ and ASW: delete it. This is the scope question again; the answer depends on whether cleanup was requested.

**TODO markers.** MIQ, AIS, FH, XA and SL flag them. PT prescribes a marker comment for a known shortcut that names its limit and when to upgrade. AIS spares a TODO with a tracking link. Consistent reading: a marker must name a specific limit or task.

## 4. Positive guidance

What the best sources tell the agent to do, in rough order of the work:

1. **Read first and map the reach.** List every place the change must touch (callers, tests, fixtures, config, exports) and what it could break for users. PT, STS, DG.
2. **State assumptions and say when a simpler option exists.** K. STS adds the limit: ask only when the answer changes the result or is hard to reverse.
3. **Climb a ladder before writing code.** Does it need to exist; is it already in the codebase; standard library or platform; an installed dependency; one readable line; otherwise the minimum. PT (copied by Chisle); STS has a five-step variant.
4. **Make the smallest complete change.** Small in solution, never in coverage of the task. PT, STS.
5. **Match the codebase.** Use existing helpers the way neighbouring code does; keep layers and conventions. K, PT, ANT, ASW.
6. **Keep the never-cut list.** Boundary validation, data-loss handling, security, accessibility, anything requested. PT, STS.
7. **Turn the task into a check and run it.** K (reproduce the bug with a test, then fix), PT (one test or assert for non-trivial logic), superpowers (name the command that proves the claim, run it, read the output, then speak).
8. **Clean up only what you orphaned.** K.
9. **Report honestly.** End with what was skipped or not checked and any risk (PT); report checks actually run, skips, and uncertainty left untouched (DG); never claim completion with an open blocker (STS).

For cleanup work specifically:

- Default to a read-only audit; edit only when told to apply. DG, ASW, STS.
- Record a baseline, change one kind of thing at a time, re-run, revert on failure. ASW.
- Grade each candidate by evidence: delete at high confidence, leave medium until the question is answered, preserve low by default (security, persistence, concurrency, compatibility). DG.
- Not finding a caller is missing evidence, not proof. DG, STS.
- Prove a weak test by breaking the code. ASW.
- Fix a finding or reject it with evidence; never hide it. FH, DP.

Who does this best: **PT** for the everyday rules (shortest, measured, has the never-cut list). **K** for the plainest statement of the four principles. **DG** for cleanup discipline and test bloat. **ASW** (`test-slop`, `error-slop`) for the clearest "not slop" lists. **STS** for task modes and unrequested hardening. **superpowers** for the verification gate.

## 5. Evidence and warnings

### Data found (all self-reported)

- **Ponytail** (October 2026 run; 39 tasks, 5 runs, 3 arms, 585 headless sessions, shell disabled). Against no skill: lines of code −53%, cost −26%, time −41%. Hidden correctness and security checks: 96.7% against 95.6%, so no gain and no loss. A test where logic needs one: 68% to 98%. Injected bugs caught overall: 46% to 66%. Per existing test, the no-skill tests caught more (77% against 69%). Tests where none was needed: 36% to 45%.
- **Ponytail robustness audit** (June 2026). On 12 edge-case traps with two small models, parity with baseline. One measured regression: under the "use the standard library" pressure some models picked an email parser as a validator. Eight rewrites of the skill text did not fix it and none shipped.
- **deslop-GPT micro pilot** (16 paired cases, one run each). Simplification recall 5/8 to 8/8. Behaviour preservation 4/8 to 2/8. Full pass 9/16 to 10/16. Tokens +63%. The skill deleted an empty-input rejection contract in two cases.
- **deslop-GPT mini-repo pilot.** 2/3 to 3/3, and the authors state the gain was a grader false negative.
- **deslop-GPT follow-up on a small model.** 12 of 15 runs passed. In two of three runs the model deleted a supported legacy branch with high confidence, against an explicit rule in the skill.
- **slop-scan.** Known AI-built repos score a median 6.9 times the mature cohort on its blended metric. Nine repos per side, chosen by the author; a correlation, not a detector accuracy figure.
- **aislop.** A harness and protocol for false-positive review exist. No results are in the repo. It cites SlopCodeBench as the origin of some Python rules; I did not verify that.
- **peakoss.** Claims its checks come from 130+ reviewed slop PRs. No data in the README.
- **No evidence at all:** K (popularity only), MIQ code skill (screenshots), DES (a score, not an outcome study), ANT agents, XA (speed only), STS on model behaviour (states it is one person's observation).

### Warnings

1. **Deletion-first rules over-delete.** deslop-GPT's own numbers show preservation falling as recall rises, and a written rule failing on a smaller model. Pair any "delete" rule with a preserve-by-default list and a read-only default.
2. **"No error handling for impossible cases" needs its exception.** Without the boundary list, an agent can remove input validation. Use PT's or STS's wording.
3. **Brevity pressure can pick the wrong primitive.** PT's email case. A ladder that says "standard library first" needs "and it must be correct on edge cases", which PT added.
4. **Thresholds and duplicate detectors steer agents into new slop.** Line limits produce pointless helpers; duplicate findings produce premature abstractions. Give agents these findings as questions.
5. **Comment-stripping can remove knowledge.** MIQ limits its skill to comments and lists what must stay. Any comment rule needs that keep-list.
6. **Banning markers makes them vanish, not the work.** FH's proof step treats a deleted TODO with no other change as unresolved. A regex linter cannot tell.
7. **Score-driven loops invite gaming and sprawl.** DES is 75% LLM opinion, asks for maximal effort, and tells the agent to follow tool output over its own analysis and to open PRs upstream. Run it on a branch, and do not adopt its instructions as general agent rules.
8. **Regex scanners are noisy.** XA's generic "not implemented" pattern will hit legitimate strings and messages. AIS's wrapper, naming and comment rules are regex-based. SL and FH flag every TODO. Start these as warnings, or gate only on new findings (SS `delta`, AIS baseline).
9. **OX is deliberately extreme.** Turning all 18 rules to error on an existing TypeScript codebase will produce a large backlog. The author recommends the Cloudflare config.
10. **Always-on skills cost tokens and attention.** deslop-GPT measured +38% to +63% tokens per call. PT measured a saving, because less code was written. Keep always-on text short; load long material on demand.
11. **Operational cautions.** aislop sends telemetry unless disabled. deslop-please and XA default to curl-pipe-shell installs. DES has a non-standard license. K, SL and XA have no license file.
12. **Derivative and inflated material.** Chisle and ponytail-lite restate ponytail. A dozen repos restate K. FH's core Python rules mirror SL's, and its documentation volume is out of proportion to its adoption. Star counts track virality: the two files above 200k stars are both under 600 words.

## 6. Rules versus tools

### Better solved by a prompt or skill

- Scope: surgical but complete; no unrequested features, options or files.
- Whether an abstraction, fallback, validation or test earns its place.
- Reusing what exists (codebase, standard library, installed dependency).
- Stating assumptions; asking only when it matters.
- Verification theatre and speculative compatibility.
- Test quality beyond literal tautologies: oracle independence, implementation coupling, redundancy.
- Honest reporting of what was run and what was skipped.
- The keep-lists: which comments, handlers and checks must survive.

### Better solved by a deterministic tool

- Unused code, imports, exports, files and dependencies.
- Undeclared or unresolvable imports and invented members.
- Empty catch, log-only catch, catch returning a literal, catch-all handlers, rethrow without cause.
- `any`, double assertions, suppression directives, non-null assertions.
- Stubs and placeholder bodies; debug prints; unreachable code.
- Duplicate blocks; import cycles.
- Restating, banner and narration comments (heuristic).
- Tautological assertions; sleeps in tests.

### Needs both, or a hook

- **Done without verifying:** the rule in the prompt, plus a stop hook or CI job that runs tests and linters.
- **Weakened tests and new suppressions:** a diff check for skip markers, removed assertions, changed CI test steps and new ignore comments.
- **Review-only tasks:** task mode in the prompt, enforced by write-blocking hooks (STS).
- **New dependencies:** a rule, plus a diff check on the manifest.

### Tools worth linking, by language

Starred items were not part of this research's read set; verify rule codes before publishing.

| Language | Tools |
|---|---|
| TypeScript, JavaScript | typescript-eslint strict type-checked* or Oxlint with cloudflare/oxlint-config (dmmulroy/anti-slop as the stricter rule source); knip* for unused and unlisted code and dependencies; slop-scan for catch-block and wrapper patterns with a CI delta; jscpd* for duplication. deslop-js as an alternative to knip. |
| Python | ruff* (`F401`, `F841`, `E722`, `BLE001`, `S110`, `B006`, `B904`, `T201`, `ARG`, `ERA001`, `PGH003`, `C901`); pyright or mypy* for invented members; deptry* for undeclared and unused dependencies; vulture* for dead code. AI-SLOP-Detector for stub and failure-as-success rules that the others lack. |
| Go | golangci-lint* with errcheck, staticcheck, unused, gocyclo and dupl; `deadcode`* from the Go tools. |
| Rust | clippy* with `unwrap_used`, `todo`, `unimplemented`, `dbg_macro`; cargo-machete* for unused dependencies. |
| Any | aislop as a single entry point with AI-specific rules (disable telemetry if required); deslop-please for module structure; desloppify when a scored cleanup loop on a branch is wanted. |

## 7. Proposal: the rules I would keep

Ranked by consensus across sources times impact on the result. Tool-enforceable ones are marked.

1. Do not say a task is done until you have run the check that proves it, and report what you ran and what you did not.
2. Never hide a failure: no empty catch, no log-and-continue, no default returned from a catch, no success reported after an error. (tool)
3. Change only what the task needs, and finish all of it: every caller, test and fixture your change affects.
4. Build nothing that was not asked for: no extra features, options, config, files or "for later" code.
5. Before writing code, check whether it needs to exist, then the codebase, the standard library and installed dependencies, in that order.
6. Add no abstraction, wrapper or interface for a single use or a single implementation. (partly tool)
7. Keep validation at trust boundaries, handling that prevents data loss, security and accessibility. Add no handling for cases that cannot occur inside trusted code.
8. Catch only the specific errors you can handle, and keep the original cause when you rethrow. (tool)
9. Write a comment only for what the code cannot show, and keep it short. Leave existing comments alone unless they are wrong. (partly tool)
10. Give non-trivial logic one test that would fail if the logic broke. Give trivial changes none.
11. Never weaken, skip or delete a test to make a run pass, and never bend a test to fit the code. (diff check)
12. Remove what your change orphaned. Report unrelated dead code instead of deleting it, unless cleanup is the task. (tool for the first half)
13. Do not import or call anything you have not confirmed exists in the project's dependencies. (tool)
14. Match the surrounding code: its helpers, patterns, naming, error style and structure.
15. Do not silence a checker to get past it: no `any`, double casts, ignore comments or disabled rules without a stated reason. (tool)
16. Leave no stubs, placeholder returns, vague TODOs or debug output in delivered code. (tool)
17. State your assumptions in a line and proceed. Ask only when the answer changes the result or is hard to reverse.
18. Read the code you will touch and search for callers before you edit.
19. Add no fallback, compatibility branch, retry, checksum or validator unless a real consumer or requirement needs it.
20. Fix the root cause once in the shared code. Do not keep the bug behind a fallback.
21. Do not copy code, and do not extract a helper only to remove a duplicate or shorten a function. Merge only what must change together.
22. Assert on behaviour through a public seam, with an expected value that does not come from the code under test.
23. Prefer the short solution only when a reader gets it at a glance. No nested ternaries or dense one-liners. (tool)
24. When asked to review or answer, do not edit. (hook)
25. During cleanup, delete only on positive evidence. Not finding a caller is not proof, and a test may be the only specification of a behaviour.
