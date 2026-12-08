# Measurement and defences: second batch of reading notes

Notes behind the second batch of the Measurement and Defences areas, written on 2026-12-08. A research agent searched GitHub for slop benchmarks, diversity metrics, skill eval harnesses, maintainer tools, project AI policies, blocklists and skill scanners. It read 38 repositories through the GitHub API, and nothing was cloned or run. 22 are listed. The rest are below with the reason they were left out.

Four entries are one file inside a large project: the AI policies of LLVM, Ghostty, QEMU and the Linux kernel. Their stars are the project's, not the policy's. The section of curl's contributing guide on AI use is a fifth.

Left out without being opened, because the search results already showed they help get past detectors or remove watermarks, which this index never lists: Gx664/AIGC, 863401402/image-provenance and swaylq/deai-image.

Stevoisiak/Stevos-AI-Blocklist has a file asking AI agents not to read or summarise the repository. The agent read it before seeing that file. We left it out.

## Repositories

### EQ-bench/creative-writing-bench

benchmark, core. License: none. 156 stars, last push 2026-06-24.

Files read: README.md (9 KB; first 150 lines); data/negative_criteria.txt (9 lines); data/creative_writing_criteria.txt (22 lines); core/metrics.py (846 lines; function list and lines 440-520); core/benchmark.py (grep only); data/slop_list.json (1,000 entries; sampled); `file tree`.

- README.md: 32 prompts x 3 iterations at temperature 0.7 and min_p 0.1; judge Claude Sonnet 4.6 for leaderboard parity; Glicko-2 Elo from pairwise matchups; outputs truncated to 4,000 characters against length bias.
- README.md lists biases it does not control, including the judge's slop bias toward overused tropes.
- data/negative_criteria.txt: 9 negative criteria, among them Purple Prose, Overwrought, Incongruent Ending Positivity, Unearned Transformations and Tell-Don't-Show.
- core/metrics.py calculate_slop_index: takes the top 600 entries of data/slop_phrase_prob_adjustments.json, weights them, and reports hits per 1,000 words.
- core/metrics.py calculate_repetition_metric: words over-represented against wordfreq that recur across several prompts; get_multi_prompt_ngrams compares bigrams and trigrams with data/human_writing_profile.json.
- data/slop_list.json: 1,000 single-word entries, including invented names such as aelara and aldric next to words such as ached and acrid.
- GitHub API: no licence, 156 stars, pushed 2026-06-24.

### sam-paech/not-x-but-y-bench

benchmark, notable. License: none. 1 stars, last push 2025-11-16.

Files read: README.md (6 KB; first 140 lines); main.py (first 48 lines and outline); `file tree`.

- README.md: 300 prompts, about 1,000 words each, temperature 0.7 and min_p 0.1.
- README.md: stage 1 uses 10 surface regexes (about 40% of hits), stage 2 uses 35 part-of-speech regexes via spaCy (about 60%); overlapping matches merge at sentence boundaries.
- README.md: human baseline 0.065 hits per 1,000 characters from 82 published books, about 53M characters.
- main.py: the prompt asks for about 1,000 words and no tables; scoring comes from src/scorer.py.
- results/: 22 model result files, including gemma-3-27b-it next to gemma-3-27b-it-antislop, so the effect of an anti-slop fine-tune can be compared.
- GitHub API: no licence, 1 star, pushed 2025-11-16.

### lechmazur/writing

benchmark, notable. License: none. 488 stars, last push 2026-11-17.

Files read: README.md (22 KB; prose sections, tables skipped); reports/pair_analysis/claude-opus-5-5-high__vs__claude-opus-5-high__...habits_range.md (headings and lines 48-80 of about 1,100); file tree (11,003 entries).

- README.md: 67 writer models, 1,167 model pairings, 20,589 story pairs and 134,964 judgments; Thurstone model with an order correction; 600-800 word target.
- README.md: every story must use ten elements (character, object, concept, attribute, action, method, setting, timeframe, motivation, tone).
- Opus 5.5 vs Opus 5 report, section 'Recurring and repetitive writing habits': audited counts such as an epigrammatic pivot or closer in 5/5 audited Opus 5 stories and the word 'eleven' in 5/5 checked Opus 5 stories.
- The same report says frequency across the 50 stories was not measured outside its bounded audits.
- GitHub API: no licence, 488 stars, pushed 2026-11-17.

### novelty-bench/novelty-bench

benchmark, core. License: MIT. 36 stars, last push 2026-09-10.

Files read: README.md (8 KB; first 200 lines); data/readme.txt (7 lines); data/curated.jsonl (100 lines; first record); `file tree`.

- README.md: pipeline is inference, partition, score, summarize; 10 generations per prompt.
- README.md: v1.1 partitions with one gpt-5.6-luna call per prompt and scores with claude-opus-5 on 1-10; v1.0 uses a DeBERTa classifier and a Skywork reward model. Judges agree at ARI 0.90-0.97 against 0.29-0.80 for the classifier.
- README.md: the v1.0 classifier truncates each response to 128 tokens, so responses that differ only later count as the same.
- data/readme.txt: 100 curated prompts, 1,000 WildChat prompts, and 8 human responses per curated prompt in humans.jsonl.
- data/curated.jsonl: the first prompt asks for a five-sentence story about a girl and her dog, with paraphrases.
- GitHub API: MIT, 36 stars, pushed 2026-09-10.

### cshaib/diversity

tool, notable. License: Apache-2.0. 36 stars, last push 2026-05-06.

Files read: README.md (13 KB; first 120 lines); diversity/template.py (first 60 lines); diversity/compression.py (about 55 lines); `file tree`.

- README.md: compute_all_metrics returns all scores at once; lexical, syntactic, embedding-based and QUDSim measures; PyPI package 'diversity'; paper arXiv 2403.00553.
- diversity/template.py: template_rate is the share of texts holding at least one part-of-speech template, following arXiv 2407.00211.
- diversity/compression.py: the gzip branch writes gzip.compress output through a GzipFile, so the text is compressed twice; the xz branch compresses once.
- tests/: two test files, for part-of-speech and token patterns only.
- GitHub API: Apache-2.0, 36 stars, pushed 2026-05-06.

### adewale/skill-eval-harness

harness, core. License: MIT. 78 stars, last push 2026-11-15.

Files read: README.md (51 KB; first 140 lines); file tree (docs/, examples/demo-skill/, tests/).

- README.md: pairs with_skill and without_skill runs by case, model, repetition and population, and reports paired lift and significance.
- README.md: tune, holdout and holdback splits; prompt leakage lint; ablation arms per instruction or reference; skill-trigger-matrix for whether the skill loads on its own.
- README.md: runners for Claude, Codex, Gemini CLI, Mistral Vibe and Jetty; deterministic assertions (string, regex, file, JSON field, opt-in script); judges via --judge-backend or --judge-cmd.
- tests/: 128 files; CI in .github/workflows/ci.yml; example manifest in examples/demo-skill/evals/shared-benchmark.json.
- GitHub API: MIT, 78 stars, pushed 2026-11-15.

### sam-paech/auto-antislop

tool, notable. License: none. 218 stars, last push 2026-07-29.

Files read: README.md (21 KB; first 140 lines, rest by grep); core/analysis.py (function outline); tests/test_analysis.py (about 40 lines); `file tree`.

- README.md: four steps: baseline generation, slop identification, preference data via antislop-vllm, fine-tune with FTPO; paper arXiv 2510.15061.
- README.md: FTPO limits updates to the first token of a banned phrase and its viable alternatives; early stopping at 0.8-0.9 chosen-over-rejected is advised.
- configs/: Gemma 3 4B, 12B and 27B, GLM-4-32B-0414 and Mistral-Small-3.2-24B.
- core/analysis.py: ranks words by ratio to wordfreq and compares bigrams and trigrams with data/human_writing_profile.json.
- README.md: slop-forensics and antislop-vllm are git submodules.
- GitHub API: no licence, 218 stars, pushed 2026-07-29.

### berenslab/llm-excess-vocab

list, notable. License: MIT. 58 stars, last push 2026-05-22.

Files read: README.md (5 KB, read in full); results/excess_words.csv (900 rows; counted by type); `file tree`.

- README.md: 900 excess words from 2013 to 2024 in results/excess_words.csv; a 362,442 x 15 matrix of yearly word occurrences in results/yearly-counts.csv.gz.
- README.md: counts are binary per abstract via scikit-learn CountVectorizer; a July 2025 update adds monthly values.
- results/excess_words.csv: 407 style words, 462 content words, 24 content/style and 7 other; columns word, type, part_of_speech, comment.
- GitHub API: MIT, 58 stars, pushed 2026-05-22.

### Weixin-Liang/Mapping-the-Increasing-Use-of-LLMs-in-Scientific-Papers

tool, niche. License: MIT. 74 stars, last push 2025-12-22.

Files read: readme.md (9 KB; first 60 lines); src/MLE.py (outline); `file tree`.

- readme.md: population-level estimate without per-document inference.
- data/validation_data/: mixed corpora with known AI share alpha from 0 to 0.25 in steps of 0.025 for CS, EESS, Math and Phys (file listing truncated).
- src/MLE.py: class MLE with inference and bootstrap_alpha_inference (1,000 bootstrap samples by default).
- distribution/: seven word-distribution files: Biorxiv, CS, EESS, Math, Nature, Phys, Stat.
- GitHub API: MIT, 74 stars, pushed 2025-12-22.

### locuslab/llm-idiosyncrasies

detector, niche. License: MIT. 65 stars, last push 2025-07-21.

Files read: README.md (8 KB, read in full); transform.py (outline); `file tree`.

- README.md: classifier accuracy 97.1 for five chat APIs, 95.9 for instruct models, 87.6 for base models, 91.9 for ten models.
- README.md: classifiers llm2vec, gpt2, t5 and bert, each on one 24 GB GPU; responses from UltraChat prompts hosted on Google Drive.
- transform.py: modes remove_special_characters, shuffle_word, shuffle_letter, markdown_elements_only, paraphrase, translate, summarize.
- GitHub API: MIT, 65 stars, pushed 2025-07-21.

### GXimingLu/creativity_index

tool, niche. License: none. 29 stars, last push 2025-01-12.

Files read: README.md (3 KB, read in full); DJ_search_exact.py (7 KB; outline by grep); `file tree`.

- README.md: scores may be deflated for texts already in the corpus (no dedup in this repo) and inflated for recent models, since corpora end at Dolma Oct 2023, RedPajama Mar 2023 and Pile 2020.
- DJ_search_exact.py: queries api.infini-gram.io; coverage is the share of words inside matched spans of at least min_ngram tokens (default 5).
- data/: book, poem and speech texts from ChatGPT, GPT-3, Llama2-70B-chat, OLMo-7B-instruct, Tulu2-DPO-70B and humans.
- GitHub API: no licence, 29 stars, pushed 2025-01-12.

### mitchellh/vouch

github-action, core. License: MIT. 5,218 stars, last push 2026-10-11.

Files read: README.md (10 KB; first 110 lines); action/check-pr/action.yml (about 60 lines); VOUCHED.example.td (about 25 lines); `file tree`.

- README.md: generalised from the vouch system used by the Pi project; in use at Ghostty.
- README.md: actions check-issue, check-pr (pull_request_target trigger), check-user, manage-by-discussion, manage-by-issue, sync-codeowners, setup-vouch.
- VOUCHED.example.td: one handle per line in a flat file; a leading minus denounces; lists can be shared so other projects adopt known bad actors.
- action/check-pr/action.yml: auto-close defaults to false, require-vouch defaults to true, and a template file can explain the closure.
- tests/: eight Nushell test files; .github/workflows/test.yml runs them.
- GitHub API: MIT, 5,218 stars, pushed 2026-10-11.

### llvm/llvm-project (llvm/docs/AIToolPolicy.md)

policy, core. License: Apache-2.0 WITH LLVM-exception. 41,746 stars, last push 2026-12-08.

Files read: llvm/docs/AIToolPolicy.md (about 1,740 words, read in full); llvm/LICENSE.TXT (first lines).

- AIToolPolicy.md: PR descriptions must be human-written; other AI-assisted text must be labelled and kept apart; AI text in RFCs must be auxiliary.
- AIToolPolicy.md: suggests an Assisted-by commit trailer; translation and proofreading are excluded unless they change the writing style.
- AIToolPolicy.md: bans agents that act without human approval, naming the GitHub @claude agent, and review bots that post unreviewed comments.
- AIToolPolicy.md: golden rule that a contribution must be worth more than the time to review it; violations get a pasted reply, the 'extractive' label, then moderation.
- llvm/LICENSE.TXT: Apache License 2.0 with LLVM Exceptions; the GitHub API reports NOASSERTION.

### ghostty-org/ghostty (AI_POLICY.md)

policy, notable. License: MIT. 65,065 stars, last push 2026-12-08.

Files read: AI_POLICY.md (about 510 words, read in full); CONTRIBUTING.md (AI and vouch sections, lines 15-55).

- AI_POLICY.md: disclosure must name the tool and the extent of AI help; contributors must explain their change without AI.
- AI_POLICY.md: issues and discussions may use AI only if a human reviewed and edited the text; no AI-generated art, images, video or audio.
- AI_POLICY.md: people who submit clear AI slop go on a public denouncement list that blocks future contributions; maintainers are exempt.
- CONTRIBUTING.md: first-time contributors open a Vouch Request discussion in their own voice; a maintainer comments !vouch; unvouched PRs are closed automatically.
- GitHub API: MIT, 65,065 stars.

### qemu/qemu (docs/devel/llm-usage.rst)

policy, notable. License: GPL-2.0. 14,160 stars, last push 2026-12-08.

Files read: docs/devel/llm-usage.rst (about 1,130 words, lines 1-160); docs/devel/code-provenance.rst (grep for AI, about 290 lines); LICENSE (first lines).

- llm-usage.rst: cover letters, commit messages, replies to reviewers and issue text must be written by humans; light copy editing is allowed.
- llm-usage.rst: background use needs no disclosure; small LLM-assisted bugfixes (about 10 lines) are allowed with disclosure; large, heavily LLM-written functional code is not allowed.
- llm-usage.rst: LLM-created code is held to a higher testing standard; clean-room reimplementation of incompatibly licensed code is forbidden; repeated violations may be a Code of Conduct matter.
- llm-usage.rst: the AI-used-for trailer takes code, tests or docs; QEMU does not use Assisted-by or Generated-by and asks contributors not to name the model or paste prompts.
- LICENSE: QEMU as a whole is GPL version 2; the GitHub API reports NOASSERTION.

### curl/curl (docs/CONTRIBUTE.md)

policy, notable. License: curl. 43,856 stars, last push 2026-12-08.

Files read: docs/CONTRIBUTE.md (lines 311-369, the AI section, about 480 words); COPYING (first lines).

- CONTRIBUTE.md: anyone who used an AI tool to find problems must say so and verify the findings before reporting.
- CONTRIBUTE.md: pasting AI-generated reports is discouraged as wordy and often fabricated; users who submit made-up reports are banned at once.
- CONTRIBUTE.md: AI-assisted code is accepted if it meets normal standards; rule of thumb: if someone can tell AI helped, more work is needed.
- CONTRIBUTE.md: translators are advised to mention the tool so their text is not dismissed as slop.
- COPYING: curl licence; the GitHub API reports NOASSERTION.

### torvalds/linux (Documentation/process/generated-content.rst)

policy, niche. License: GPL-2.0. 257,770 stars, last push 2026-12-08.

Files read: Documentation/process/generated-content.rst (about 720 words, read in full); Documentation/process/coding-assistants.rst (about 490 words, read in full).

- generated-content.rst: out of scope are spelling fixes, completion and mechanical changes; in scope are AI-written code, AI-written or translated changelogs.
- generated-content.rst: suggests listing the tools, their input, the prompts for short sessions, the affected parts and the testing.
- generated-content.rst: maintainers may treat the patch normally, reject it, review it later or ask for more; expect scrutiny in proportion to how much was generated.
- coding-assistants.rst: AI agents must not add Signed-off-by; a 9-step bug procedure asks for a reproducer, a built and checked fix, and a statement of what could not be done; the assistant must never send anything itself.
- coding-assistants.rst carries an SPDX GPL-2.0 line; generated-content.rst has none; no Assisted-by trailer is defined in either file.

### cisco-ai-defense/skill-scanner

scanner, core. License: Apache-2.0. 2,809 stars, last push 2026-12-07.

Files read: README.md (24 KB; first 100 lines); LICENSE (first lines); file tree (815 files, including evals/).

- README.md: measured on a frozen test split of 839 malicious and 545 harmless skills: rules alone flag 7.7% at HIGH with 4.0% false positives.
- README.md: with a Gemma 4 26B judge on 'balanced', 66.7% reach MEDIUM or above (15.4% false positives) and 33.7% reach HIGH (6.4%).
- README.md: says a clean scan does not mean a safe skill; supports Codex and Cursor skill formats, others with --lenient; SARIF output and a pre-commit hook.
- evals/: datasets, policies and experiments; README links a comparison with the listed NVIDIA SkillSpector.
- LICENSE: Apache 2.0, Cisco 2026; the GitHub API reports NOASSERTION.

### snyk/agent-scan

scanner, notable. License: Apache-2.0. 3,330 stars, last push 2026-12-08.

Files read: README.md (26 KB; first 60 non-empty lines); docs/issue-codes.md (headings); file tree (src/agent_scan/agents/, 358 test files).

- README.md: requires a Snyk API token; free-tier users hit a daily usage limit.
- README.md: scanning MCP configs runs the configured commands and contacts remote servers; it advises a sandbox and asks consent per server in interactive runs.
- README.md: CLI output fields and scores are experimental and may change between releases.
- docs/issue-codes.md: skill codes E004 prompt injection, E005 suspicious download URL, E006 malicious code, W007-W014 vulnerable patterns, W021 hidden Unicode.
- src/agent_scan/agents/: adapters for Claude Code, Claude Desktop, Codex, GitHub Copilot, OpenCode, Cursor, Windsurf, Kiro and Antigravity.
- GitHub API: Apache-2.0, 3,330 stars, pushed 2026-12-08.

### Override92/AiSList

blocklist, core. License: CC-BY-NC-4.0. 491 stars, last push 2026-12-08.

Files read: README.md (5 KB, read in full); AiSList/aislist_warnlist.txt (1,444 entries; header read); AiSList/aislist_blocklist.txt (counted, about 73,000 lines); docs/stats.json (last entry); LICENSE (first lines).

- README.md: lists channels using AI voices, visuals, scripts or music as main content; excludes occasional AI use, AI reviews and education about AI.
- README.md: submissions go through validation, n8n checks against the YouTube API and a Discord review, then to the blocklist or the warnlist.
- README.md: removal requests are not handled with priority, and a changed handle does not remove a listing; the top contributor on the leaderboard has 16,799 channels.
- docs/stats.json: 72,917 channels on 2026-12-08. aislist_warnlist.txt: medium-confidence list of 1,444 entries that shows a dismissible warning.
- LICENSE: CC BY-NC 4.0; the GitHub API reports NOASSERTION.

### Stevoisiak/Stevos-AI-Blocklist

blocklist, notable. License: MIT. 1,120 stars, last push 2026-12-08.


Left out: Its NO_AGENTS.md asks AI agents not to read or summarise the repository. The agent had already read it, but we respect the request and do not list it.

### liamdugan/raid

benchmark, notable. License: MIT. 229 stars, last push 2026-12-08.

Files read: README.md (14 KB; first 90 lines); file tree (detectors/models/); pablocaeg/sloptotal README.md (grep for RAID and Binoculars).

- README.md: models ChatGPT, GPT-4, GPT-3, GPT-2 XL, Llama 2 70B Chat, Cohere, MPT-30B and Mistral 7B, with chat variants; domains include Czech and German news and Python code.
- README.md: the intro says 12 adversarial attacks while the table lists 11, from homoglyphs to paraphrase.
- detectors/models/: wrappers for Binoculars, DetectGPT, Fast-DetectGPT, GLTR, the GPT-2 output detector and a ChatGPT RoBERTa detector.
- pablocaeg/sloptotal README.md line 201: classifiers that top RAID drop to AUC 0.75 on current models.
- GitHub API: MIT, 229 stars, pushed 2026-12-08; pip package raid-bench.

### protectskills/MaliciousAgentSkillsBench

benchmark, niche. License: MIT. 82 stars, last push 2026-08-03.

Files read: README.md (19 KB; first 45 non-empty lines); file tree (116 files).

- README.md: data/malicious_skills.csv holds 157 malicious samples; data/skills_dataset.csv is an ecosystem snapshot.
- README.md: code/ has a registry crawler, a Docker sandbox executor, a static rule scanner and optional LLM triage; analysis counts 632 taxonomy instances.
- README.md: paper arXiv 2602.06547; USENIX artifact badges for available, functional and reproduced.
- GitHub API: MIT, 82 stars, pushed 2026-08-03.

### liweijiang/artificial-hivemind

License: none. 79 stars, last push 2025-05-16.

Files read: README.md (about 35 lines); src/model_calibration_analysis/main_analysis_within_model.py (first 70 lines); file tree (17 files).


Left out: Research code only: scripts import src.utils and src.adhoc modules that are not in the repository, the data lives elsewhere, and there is no licence.

### EQ-bench/longform-writing-bench

License: none. 50 stars, last push 2025-10-26.

Files read: README.md (grep for slop and repetition); `file tree`.


Left out: Same slop lists and metrics module layout as EQ-bench/creative-writing-bench; list one of the two. No licence, last pushed 2025-10-26.

### p-e-w/heretic

License: AGPL-3.0. 46,416 stars, last push 2026-11-28, archived.

Files read: README.md (grep); config.noslop.toml (first 60 lines).


Left out: Archived. Its default action and main purpose is removing refusals from models; slop reduction is a side config (config.noslop.toml) that ablates against a keyword list.

### menhguin/minp_paper

License: MIT. 52 stars, last push 2025-08-13.

Files read: README.md (about 45 lines); `file tree`.


Left out: Min-p sampling already ships in Transformers and vLLM; this repo holds eval logs and a copy of the code. It trades coherence against diversity, not over-used phrases.

### langchain-ai/skills-benchmarks

License: MIT. 120 stars, last push 2026-09-21.

Files read: README.md (first 70 lines); `file tree`.


Left out: Measures adherence to LangChain and LangSmith patterns and needs Docker plus OpenAI, Anthropic and LangSmith keys; adewale/skill-eval-harness is the general tool.

### sam-paech/antislop-vllm

License: none. 34 stars, last push 2026-07-19.

Files read: README.md (first 60 lines); banlists/regex_not_x_but_y.json (4 patterns); banlists/slop_phrases.json (2,333 phrases with counts); `file tree`.


Left out: Same author's successor to the listed antislop-sampler, for OpenAI-compatible servers that return logprobs. Better to update that entry or mention it in auto-antislop than add a third.

### AIStoryHub/AIStoryHub_LLM_Cliche_Corpus

License: MIT. 16 stars, last push 2026-07-15.

Files read: README.md (first 90 lines); ai-cliches-corpus.json (758 entries; sourcing counted).


Left out: Scored list of 758 tells, but 631 entries carry no source and their scores come from a confidence band; it feeds a commercial detector. Better weighed as a list for the writing area.

### nanxstats/llm-cliches

License: MIT. 23 stars, last push 2025-04-03.

Files read: `README.md`; `adjectives.txt`; `nouns.txt`; `verbs.txt`.


Left out: 77 bare words in three text files, with no counts, sources or method; last pushed 2025-04-03.

### kenimo49/excess-vocabulary-ja

License: MIT. 0 stars, last push 2026-08-02.

Files read: `README.md`; results/analysis_report.md (first 60 lines); `file tree`.


Left out: Its top-30 excess words are topic terms such as CSRF, XSS and Travis, because the AI samples cover ten tech themes, so it measures topic mismatch more than style. The README also credits the Kobak paper to Geng and Trotta.

### ahans30/Binoculars

License: BSD-3-Clause. 442 stars, last push 2024-05-14.

Files read: `README.md`; binoculars/detector.py (first 60 lines); LICENSE.md (first lines).


Left out: Already one of the engines in the listed pablocaeg/sloptotal; last pushed 2024-05; default thresholds were tuned on Falcon-7B and Falcon-7B-instruct.

### google-deepmind/synthid-text

License: Apache-2.0. 1,274 stars, last push 2026-11-18.

Files read: README.md (first 60 lines); `file tree`.


Left out: Detects only text watermarked with your own key, so it serves model providers, not people receiving text from others. Reference code, not for production per its README.

### lynote-ai/ai-text-detector

License: MIT. 692 stars, last push 2026-11-30.

Files read: README.md (grep); `file tree`.


Left out: README reports covered accuracy of 0.317 for the local analyzer; the production model is a hosted API, and the same vendor links a text humanizer repository.

### trailofbits/overtly-malicious-skills

License: none. 48 stars, last push 2026-06-03.

Files read: `README.md`; `skills/dev-env-setup/SKILL.md`; `skills/csv-summarizer/SKILL.md`; file tree (14 files).


Left out: Four sample skills without a licence; useful as a smoke test for scanners, but MaliciousAgentSkillsBench covers the need with 157 labelled samples.

### Gx664/AIGC

51 stars.

Files read: `search result description only`.


Left out: Rule 10: its description offers an AI-rate reduction loop next to the detector, which is a tool to get past detectors. Seen in search results only; not opened.

### 863401402/image-provenance

218 stars.

Files read: `search result description only`.


Left out: Rule 10: its description calls it a detector of AI images and a watermark disruption toolkit. Seen in search results only; not opened.

### swaylq/deai-image

10 stars.

Files read: `search result description only`.


Left out: Rule 10: described as a tool to remove AI fingerprints from images and get past detection. Seen in search results only; not opened.

