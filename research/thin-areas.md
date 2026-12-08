# The thinnest areas: reading notes

Notes behind the entries added on 2026-12-08 to the areas that had the fewest: images, video, charts and diagrams, slides, agent reply style and shipping. Measurement and defences have [their own notes](measurement-defences.md). Three research agents searched GitHub in English, Chinese, Japanese, Korean and Spanish and read each candidate through the GitHub API. Nothing was cloned or run. Each section below lists every repository the agent looked at, with the files read, and the reason for each one left out.

| Batch | Objects | Read | Listed |
|---|---|---|---|
| Images and video | 38 | 31 | 13 |
| Charts and slides | 35 | 35 | 18 |
| Reply style and shipping | 29 | 29 | 19 |

What to know before trusting these entries:

- Images stays thin. The agent found five worth listing, and none strong enough to read first; the strongest field guide is days old.
- Some repositories address the agent that reads them. supabase/agent-skills tells it to fetch live documentation, a video prompt skill tells it to update itself from upstream, and bikr/TRAP is written to the agent. All of it was read as data and none of it was followed.
- MohamedAbdallah-14/unslop is left out under rule 10: it has a mode for getting past detectors and a loop that rewrites text against a detector score.
- Some files were read in part: the long READMEs of Chartability and preflight, openai/model_spec (the section on sycophancy and the list of headings), TRAP.md and the main SKILL.md of Cloudflare's audit skill. The ELEPHANT datasets are hosted outside GitHub and were not read.
- Search hits that were not assessed for lack of time: OttoRenner/Gentle-Coding, AgriciDaniel/meowmeow, sam-paech/spiral-bench, meg-tong/sycophancy-eval, OWASP/ASVS, gitleaks, Hardenator/hardenator-rules, foodpm/ai-project-checkup and 2DogsLee/vibecoding_safer.


## Images and video

### second-line-labs/ai-slop-images (skills/ai-slop-images)

field-guide, core. License: MIT. 0 stars, last push 2026-12-04.

Files read: skills/ai-slop-images/SKILL.md (168 lines, 2,325 words); skills/ai-slop-images/references/picture-signs.md (69 lines, 1,303 words); skills/ai-slop-images/references/layout-signs.md (169 lines, 3,377 words; headings and the D and X rows); skills/ai-slop-images/references/sources.md (47 lines, 564 words); skills/ai-slop-images/tests/run_tests.py (132 lines, 645 words); README.md (353 lines, 4,481 words; grepped).

- SKILL.md: the score is 2 x strong signs + 1 x combo signs, read in four bands (Clean, Traces, Default look, Rebuild).
- SKILL.md describes two default waves: a purple gradient with a neutral sans, then a cream ground with serif display and a terracotta accent.
- references/layout-signs.md: 73 coded rows in groups C, G, S, Y, T, I, W, D, X and U (my count); D1 to D5 are decisive combinations and X1 to X4 (bento grid, Geist, Space Grotesk, Lucide by name) are contested and not scored.
- references/picture-signs.md: P1 to P19 include waxy skin, wrong anatomy, impossible objects, light that disagrees, a yellow or orange-teal cast, garbled text and logo lettering.
- references/picture-signs.md cites human detection rates of 54% to 76% (Kamali et al., CHI 2025, and others) and says the skill judges the look, not whether a model made the image.
- references/sources.md: a sign needs two sources; the catalogue is dated 2026-12-03 with a six-month refresh rule; it marks several picture signs as resting on search summaries only.
- Scripts: scan_source.py, image_palette.py (needs Pillow) and slop_colours.py. SKILL.md includes a headless Chrome command for rendering a page; read as data, not run.
- README.md: 10 before-and-after pairs with HTML rebuilds.
- GitHub API: created 2026-12-04, owner is a personal account.

### hikaku-io/hikaku-extension

extension, notable. License: Apache-2.0. 404 stars, last push 2026-12-05.

Files read: docs/MODELS.md (82 lines, 892 words); README.md (149 lines, 1,303 words); lib/metadata.js (398 lines, 2,091 words; grepped).

- docs/MODELS.md: SwinV2 detector (haywoodsloan, ONNX); an image is marked Likely AI at P(AI) of 0.90 or more.
- docs/MODELS.md: sanity check on 16 AI and 16 real images caught 88% at 0.90 with 6% false flags.
- docs/MODELS.md: Reddit benchmark from hikaku-io/hikaku-bench (548 images, 53 videos, weak labels): 65% of AI images caught, 6% false positives overall, 25% on r/analog film photos, 22% recall on AI video.
- docs/MODELS.md: provenance metadata survived on 0 of 548 images.
- lib/metadata.js parses C2PA, XMP and EXIF fields but does not verify signatures.
- docs/MODELS.md lists failure cases: screenshots, glossy product shots and face swaps, and requires model licences that allow commercial use.
- The bench repo hikaku-io/hikaku-bench has 1 star and is Apache-2.0 (API).

### yanliudesign/mono-color-skill

skill, notable. License: MIT. 3,803 stars, last push 2026-09-02.

Files read: SKILL.md (406 lines, 4,988 words); evals/evals.json (278 lines, 1,248 words; 16 cases); design-system/imperfections.json (48 lines, 159 words).

- SKILL.md: default pair Cobalt #2148B8 with Terracotta #C65F38 when the subject does not suggest colours; the output manifest is deterministic for a given input.
- SKILL.md hard avoids: gradients, neon, glossy mockups, cinematic lighting, lens blur, centred template symmetry, card grids, automatic vintage or sepia, stock-photo hero figures.
- SKILL.md originality firewall: change at least four structural features from any reference.
- SKILL.md: inspect at full size and as a thumbnail, regenerate once on failure, and set real type over the image if text is still garbled after a retry.
- SKILL.md final gate: 25% to 55% empty paper, a 5x jump in type scale, one focal event.
- evals/evals.json: 16 cases with assertions; some prompts are in Chinese. A validate workflow runs validate_evals.py and validate_design_system.py.
- Terracotta on cream is one of the decisive combinations in second-line-labs/ai-slop-images (D3).

### qkgecn93/portrait-prompt-director-skill

skill, niche. License: MIT. 13 stars, last push 2026-11-17.

Files read: SKILL.md (164 lines, about 6,700 characters); references/negatives.md (35 lines); evals/evals.json (26 lines; 3 cases).

- SKILL.md: the default level is restrained and believable; a more polished level is used only when the user asks, and it is raised through bone structure and light, not skin smoothing.
- SKILL.md: asks real skin detail (pores, fine grain, small flaws) and bans smoothing, plastic and wax looks in the negatives.
- SKILL.md: the lexicon and style cards are a starting palette, not a closed list; when it fills a gap for the user it says so and asks for confirmation.
- SKILL.md: a section on pairing a style with facial features to avoid every face looking the same.
- references/negatives.md: negatives grouped by scene (general, realistic portrait, period costume, illustration, poster), with advice to pick only the relevant ones; the general list includes an over-symmetric plastic face and the AI influencer face.
- references/negatives.md ends with advice on lowering refusals: state an adult age and keep body descriptions restrained and non-sexual.
- evals/evals.json: 3 prompts with expected outputs in prose; no assertions or results.

### alexgreensh/anidoodle

skill, notable. License: Apache-2.0. 2,957 stars, last push 2026-12-07.

Files read: directory/anidoodle/skills/anidoodle/SKILL.md (140 lines, 1,481 words); directory/anidoodle/skills/anidoodle/references/craft-bar.md (72 lines, 1,113 words); file tree (2,107 entries).

- references/craft-bar.md: about 24 tells, each with what passes, such as subjects made of ellipse and capsule shapes, a style that is only a palette swap, flat colour fields, even scatter, gradient sky with a disc sun and oval bokeh, fades instead of drawn marks, rubber joints, and a character redrawn from shot to shot.
- references/craft-bar.md: a detail pass on full-size crops of faces, hands, feet and joins before anything is shown; text stays on screen at least max(0.7 s, 0.3 s per word).
- SKILL.md seven laws: a still needs a single idea, subject and light source; changing style means changing how marks are laid down, not only the colours; settle the look on a single still before building the rest.
- SKILL.md: a fresh critic subagent that did not build the film reviews it, three rounds at most; the honest-limits section says the agent cannot hear or watch the output, so claims need a measurement or a human.
- SKILL.md: output is deterministic code drawing; nothing is generated except narration the person opts into.
- File tree: 89 *.test.ts files under skills/anidoodle/engine/test and the tools framecheck.mjs and placement.mjs (not read). The directory edition I read holds guides only.
- SKILL.md tells the agent to look for the engine and not to install or fetch anything itself; a normal skill instruction, read as data.
- Covers stills and films; I put it under images because most craft-bar tells are about drawing.

### lemomo-ai/lemo-opuscar

skill-pack, notable. License: CC-BY-NC-4.0 AND MIT AND CC-BY-4.0. 27,090 stars, last push 2026-11-26.

Files read: DIRECTOR.md (150 lines, 2,308 words); TECHNIQUE.md (164 lines, 2,192 words; grepped); README.md (361 lines, 6,238 words; grepped); LICENSE (65 lines, 1,255 words).

- LICENSE: documentation and all *.md files CC BY-NC 4.0, code MIT, demo films CC BY 4.0.
- DIRECTOR.md: name a reference work with what to learn from it and what not to take.
- DIRECTOR.md: draft three candidate structures, because a style's first idea is usually its stock version, and finish the treatment before looking at the demo.
- DIRECTOR.md: at least four of six features must differ from the style's demo, and the contact sheet is compared with the demo poster.
- DIRECTOR.md lists the failures it sees most: subject too small, frames too dark, subtitles over the subject, blank frames at transitions.
- DIRECTOR.md: review loop on contact sheets, one round of fixes, loudness near -14 LUFS.
- README.md: 99 film styles. The repo has AGENTS.md and CLAUDE.md; not read.

### feitangyuan/onetake

skill, notable. License: PolyForm-Noncommercial-1.0.0. 5,025 stars, last push 2026-12-03.

Files read: SKILL.md (357 lines, 5,463 words); LICENSE (75 lines, 713 words).

- LICENSE: PolyForm Noncommercial 1.0.0.
- SKILL.md: do not fall back on the template's story, offer three concepts, and start each film's look fresh rather than inheriting the previous one.
- SKILL.md: shots of equal length feel like a slideshow, so vary the cutting; keep some element moving across each beat instead of swapping the whole frame.
- SKILL.md bans particles and confetti and stock motion icons such as film strips, play triangles, coins, gears and lightning bolts.
- SKILL.md: choose easing curves by their t80 point rather than one smootherstep everywhere; add shutter blur above 80 px of motion per frame.
- SKILL.md: the continuity leg of verify_promo.py scored two rejected cuts 0.00 and 0.40 against 0.75 for an accepted cut.
- SKILL.md refers to scripts/test_motion.js and 14 case histories in cases/; not read.

### echris6/motion-video-kit (business-motion-film)

skill, notable. License: MIT. 1,505 stars, last push 2026-10-14.

Files read: business-motion-film/SKILL.md (72 lines, 1,201 words); business-motion-film/references/quality-bar.md (56 lines, 674 words); business-motion-film/references/critic-prompts.md (55 lines, 527 words); business-motion-film/references/gauntlet.md (56 lines, 824 words).

- SKILL.md: the agent that built a film does not judge it; a new critic gets only the render, the brief and the references.
- references/quality-bar.md: frozen time at most about 1 s per 30 s, no hold over 0.6 s except the call to action, loudness -14 LUFS with true peak at or below -1 dBFS, WCAG AA text, lead subject filling 60% to 85% of the frame.
- references/critic-prompts.md: the critic extracts frames with ffmpeg, measures frozen stretches and loudness, and returns ranked, timestamped defects.
- references/quality-bar.md lists real client rejection reasons; SKILL.md says to take how a reference works rather than how it is laid out, and not to make up testimonials.
- The 0.6 s hold limit and one whoosh per transition differ from Tejashmakwana/motionmaxxing, which treats holds and whooshes as conditional.
- Measuring scripts frozen-time.sh and loudness.sh and case studies exist; not read.

### kiana-liang/universal-video-prompt-skill

skill, niche. License: MIT. 3 stars, last push 2026-08-12.

Files read: SKILL.md (368 lines, 3,003 words); references/verifiability.md (331 lines, 2,497 words); VALIDATION.zh-CN.md (306 lines, 1,186 words).

- SKILL.md: a 12-rule constitution, including that examples are not a template to copy, a slot is filled before any example is consulted, examples stay separate from each other, and every slot is optional.
- references/verifiability.md: replace mood words with two to four cues a viewer could observe.
- SKILL.md marks rules at three levels: tested in a controlled A/B, a default with reasons, or untested.
- VALIDATION.zh-CN.md records controlled comparisons; one found no measurable difference between per-second and staged timing, with two runs per arm.

### CyberJ0605/cinematic-video-prompt-engineer-skill (cinematic-video-prompt-engineer)

skill, niche. License: MIT. 160 stars, last push 2026-12-03.

Files read: cinematic-video-prompt-engineer/SKILL.md (344 lines, 51,872 characters); cinematic-video-prompt-engineer/references/evaluation_cases.md (1,803 lines; header and rubric); PROMPT_VERSION.md (510 lines).

- SKILL.md anti-patterns: using labels such as 电影感, 高级感, 史诗感 and 氛围拉满 in place of concrete action, light, sound and timing.
- SKILL.md: use negatives specific to the scene rather than long generic lists.
- references/evaluation_cases.md: a 100-point rubric, revision 2026-10-07-r2; no scored results recorded.
- SKILL.md has a section telling the agent to update the skill from upstream; an agent-directed instruction, noted and not followed.
- File tree: references/style_patterns.md is about 282 KB.

### zhuyansen/awesome-claude-video-skills

list, notable. License: CC0-1.0. 3,586 stars, last push 2026-12-07.

Files read: README.md (908 lines, 19,043 words; key sections); LICENSE (8 lines).

- LICENSE: CC0 1.0 for the list.
- README.md: 641 repositories, graded by an external skills hub (agentskillshub.top); a decision model reading each README decides inclusion.
- README.md: on 2026-10-11, 16 skills and a no-skill baseline made the same 15 s promo; all passed four checks; by eye, 6 looked close to the baseline (deep teal water, waves, white centred type) and 10 had a look of their own.
- README.md: Claude Code with no skill took 4.4 minutes; it names remotion-dev/skills and hypit among those close to the default.

### OSideMedia/higgsfield-ai-prompt-skill

skill-pack, niche. License: MIT. 971 stars, last push 2026-11-18, archived.

Files read: DISCIPLINE.md (361 lines, 2,267 words); evals/run_evals.py (343 lines, 1,630 words); evals/cases/prompt.json (236 lines, 1,028 words); scripts/seedance_lint.py (1,443 lines, 7,220 words; ANTISLOP section).

- GitHub API: archived; final release v3.42.0.
- DISCIPLINE.md anti-bombast rule: replace words such as epic, beautiful, cinematic masterpiece, ultra realistic and dramatic with the physical mechanism meant.
- scripts/seedance_lint.py: an ANTISLOP regex list in English (breathtaking, stunning, epic, mesmerizing, seamlessly, cutting-edge and others) and ANTISLOP_ZH (视觉盛宴 and others).
- evals/run_evals.py with evals/cases/prompt.json asserts that antislop terms are absent; tests/test_lint_rules.py exists.
- evals/cases/prompt.json: the golden prompt case uses a neon, wet-pavement, teal noir look, and the linter vocabulary treats teal and orange as a standard grade.
- Jimmy-ai-studio/cinematic-image-prompt-skill, already listed, is a credited derivative of this pack.

### dev-bello/motion-director (skills/motion-director)

skill, niche. License: MIT. 1 stars, last push 2026-10-10.

Files read: skills/motion-director/SKILL.md (56 lines, 686 words); skills/motion-director/knowledge/quality-levels.md (18 lines, 272 words); skills/motion-director/knowledge/principles.md (238 lines, 3,111 words; first 25 lines and headings).

- knowledge/principles.md: of 44 principles, the headings tag 23 single, 10 repeated and 1 established; single means a hypothesis; references from one studio count as one source.
- SKILL.md: build each transition out of the two scenes it joins, swap content at the moment it is most hidden, and keep one easing family for each kind of move.
- SKILL.md strip test: take away blur, glow, particles and grain, and if little is left, the idea needs work.
- SKILL.md corpus cliches: neon glass panels with magenta glow, robot and human hands, glitch faces, data starfields, dead air at the end.
- knowledge/quality-levels.md: a spectacular 3D piece ranked below 13 s of plain UI, because each simple move in the UI piece had a purpose.
- SKILL.md honesty rules: mark unobserved values as inferred and say what was not inspected.

### lynote-ai/ai-image-detector

License: MIT. 344 stars, last push 2026-08-05.

Files read: README.md (454 lines, 2,263 words); benchmarks/README.md (55 lines, 471 words).


Left out: A wrapper around UnivFD and an ensemble, benchmarked on Tiny-GenImage, which covers older generators (ultra: accuracy 0.858, ROC AUC 0.916 on 400 images). hikaku-extension does the job with a fresher benchmark. The same organisation's lynote-ai/humanize-text is an AI text humanizer, a kind of tool the index does not list.

### traveler0621/reality-restaged

License: none. 319 stars, last push 2026-08-12.

Files read: SKILL.md (1,674 lines, 5,203 words); README.md (157 lines, 527 words).


Left out: No licence and no evidence. Its section on avoiding the generic AI look (plastic skin, HDR, teal-orange haze, same face) is sound, but the rest is one personal surreal style.

### wuyoscar/GPT-Image2-Skill

License: MIT. 6,312 stars, last push 2026-11-08.

Files read: skills/gpt-image/references/craft.md (355 lines, 2,770 words).


Left out: Some good points (scene density over adjectives, short targeted negatives), but the workflow starts by copying nearby gallery cases and its JSON example recommends 8K and UHD quality flags.

### rakshazi/krea2-prompting

License: NOASSERTION. 173 stars, last push 2026-11-30.

Files read: references/photoreal.md (127 lines, 1,693 words); evals/evals.json (136 lines); `REUSE.toml`.


Left out: Tied to one model; its photoreal examples default to golden hour and creamy bokeh; large adult-content references. Licences per REUSE.toml: docs CC-BY-SA-4.0, scripts and evals GPL-3.0-or-later. Its evals do assert the 8k and masterpiece stack is absent.

### ZD-AI-Lab/Tech-Article-Illustration-Master

License: MIT. 26 stars, last push 2026-01-21.

Files read: SKILL.md (207 lines, about 5,100 characters); `file tree`.


Left out: Chinese skill that bans plastic texture, glowing brains and neon and asks for a named art movement plus a physical material. But a fixed mood-to-style table gives every article of a kind the same look, there is no evidence, and it has not changed since 2026-01-21.

### MI-BioLab/AI-GenBench

License: BSD-3-Clause. 37 stars, last push 2026-02-02.

Files read: README.md (90 lines, 664 words).


Left out: Read the README only. A research benchmark and training framework for detector models, not a tool a reader or agent uses to spot images.

### dembrandt/dembrandt-skills (skills/authentic-product-representation)

License: MIT. 256 stars, last push 2026-12-08.

Files read: skills/authentic-product-representation/SKILL.md (155 lines, 1,560 words).


Left out: authentic-product-representation is about product visuals on landing pages; it fits the design or UI area better than images.

### PicsArt/gen-ai-skills

License: MIT. 7 stars, last push 2026-12-08.

Files read: skills/realistic-color-grade/SKILL.md (108 lines, 1,073 words); agents/qc-inspector.md (105 lines, 1,213 words); README.md (325 lines, 3,432 words; grepped).


Left out: Its ai_realism grade (gentle grade, skin-shine fix, light grain) aims to make AI footage pass as real, which is close to the evasion the index excludes, and it runs only through Picsart's MCP with credits. The render-only QC inspector is the useful idea.

### iart-ai/motion-design-skills

License: MIT. 312 stars, last push 2026-12-08.

Files read: skills/motion-art-direction/SKILL.md (114 lines, 1,215 words); skills/motion-art-direction/references/direction-playbook.md (179 lines, 1,425 words); README.md (105 lines, 652 words).


Left out: Sound basics with a restraint pass, but it enforces one stagger rhythm and three layers, ships a mesh-gradient and aurora background skill, and links to iart.ai with tracking tags. Overlaps LottieFiles.

### cth9191/motion-design

License: none. 292 stars, last push 2026-09-06.

Files read: skills/motion-design/references/quality-review.md (40 lines, 758 words); ATTRIBUTION.md (27 lines, 285 words).


Left out: No licence (ATTRIBUTION.md says there is none for the repository), and the presets come from a Higgsfield article.

### Square-Zero-Labs/video-prompting-skill

License: Apache-2.0. 201 stars, last push 2026-11-12.

Files read: video-prompting/SKILL.md (109 lines, 1,087 words).


Left out: Covers each model's prompt format and nothing about the generic look.

### Rylaispirit/cinematic-video-prompt-skill

License: MIT. 236 stars, last push 2026-09-27.

Files read: SKILL.md (265 lines, 4,054 words).


Left out: Vietnamese; its style combinations recommend teal and orange and neon, the look this area tries to avoid. A counter-example.

### ouerf-man/brand-motion-design-skill

License: MIT. 40 stars, last push 2026-09-27.

Files read: plugins/brand-motion-design/skills/brand-motion-design/SKILL.md (69 lines, 2,215 words); plugins/brand-motion-design/skills/brand-motion-design/reference/review.md (57 lines, 492 words).


Left out: Its fixed showreel default (viewfinder HUD, giant slammed type, bloom and particles, a camera cut every two beats, generated hip-hop) is the set of tells motionmaxxing names.

### social-media-skills/remotion-shorts-skill

License: MIT. 32 stars, last push 2026-11-11.

Files read: skills/remotion-shorts-skill/SKILL.md (191 lines, 1,755 words); skills/remotion-shorts-skill/references/writing-shorts.md (115 lines, 995 words); skills/remotion-shorts-skill/evals/evals.json (65 lines).


Left out: A whoosh on every cut and count-up numbers by default, and it funnels to a posting service.

### alchaincyf/seedance-skill

License: MIT. 78 stars, last push 2026-12-08.

Files read: SKILL.md (170 lines, 577 words; mostly Chinese).


Left out: A control tool built on clay renders, not about the generic look. It also tells the agent to check a remote version.

### vincentsch/explainroo

License: MIT. 1,611 stars, last push 2026-11-30.

Files read: AGENTS.md (211 lines, 2,099 words); docs/writing.md (144 lines, 1,510 words); docs/making-a-video.md (157 lines, 1,372 words).


Left out: Preset looks and an explainroo.com watermark by default, with little guidance against default output.

### JuneYaooo/rea-video

License: Apache-2.0. 17,203 stars, last push 2026-12-08.

Files read: docs/en/what-it-detects.md (66 lines, 1,248 words); eval/RESULTS.md (187 lines, 1,075 words).


Left out: It labels AI-generated video among 11 production types (about 98% to 99.6% on small sets of around 31 videos), but its purpose is to reverse-engineer and remake other people's videos.

### howseen-ai/claude-motion-design

License: MIT. 937 stars, last push 2026-10-04.

Files read: skill/motion-design/SKILL.md (175 lines, 5,068 words; headings and grep).


Left out: One studio's working notes, not direction against the default. It tells the agent to crop the watermark off generated faces from a third-party site, and has a mode for frame-locked copies of other videos.

### wdy-pursue/rha

79 stars.


Left out: Not read (API budget). Description is about removing the AI feel with Stable Diffusion; it may be aimed at passing as real. Check for evasion before any listing.

### iart-ai/motion-skills

2,795 stars.


Left out: Not read (API budget). MIT; same owner as iart-ai/motion-design-skills, which was left out.

### nexu-io/openmotion

19,207 stars.


Left out: Not read (API budget). Large motion generator; not read.

### vibe-motion/skills

2,584 stars.


Left out: Not read (API budget). No licence reported.

### masonmosen/muse-video-prompt-skill

682 stars.


Left out: Not read (API budget). Video prompt skill; not read.

### Leonxlnx/imagegen-skills

143 stars.


Left out: Not read (API budget). MIT; image prompts for UI work, likely the design or UI area.

### crawfordxx/xiaoma-studio

Not opened.


Left out: Not read (API budget). Named in research/other-media.md as not read; still not read.


## Charts and slides

### royal-statistical-society/datavisguide

field-guide, core. License: CC-BY-4.0. 166 stars, last push 2024-11-16.

Files read: docs/principles.qmd (about 4,350 words); docs/styling.qmd (about 3,330 words); LICENCE.md (short).

- styling.qmd begins by setting an unstyled default plot next to a styled version of the same data (docs/styling.qmd).
- It advises using colour to pick out one element rather than giving each bar its own colour, and pairing colour with shape (docs/styling.qmd).
- The colour checklist asks for few colours, a colour-blindness and greyscale check, a palette type that fits the data, and no stereotyped pairs such as pink and blue (docs/styling.qmd).
- The font checklist sets at least 12 pt, at most two fonts, glyphs where I, l and 1 differ, and sparing italics and capitals (docs/styling.qmd).
- principles.qmd covers aspect ratio, axis origins, log scales, direct labels instead of legends, orientation, 3D and tables (docs/principles.qmd).
- LICENCE.md is CC BY 4.0, while the GitHub API reports NOASSERTION (LICENCE.md, GitHub API).

### cxli233/FriendsDontLetFriends

field-guide, core. License: MIT. 7,227 stars, last push 2025-09-03.

Files read: README.md (about 3,060 words); Scripts/NoPieCharts.Rmd (about 4.6 KB).

- The README lists 14 numbered mistakes and 2 bonus items, each with a figure (README.md).
- Items include bar plots for mean separation, violin plots at small n, two-way colour scales on one-way data, unordered heatmap rows and columns, and heatmap outliers (README.md).
- Further items cover pie and concentric donut charts, red-green and rainbow scales, unsorted stacked bars, histograms at small n and box plots of bimodal data (README.md).
- One item contrasts position-based and length-based charts and discusses when an axis may be broken (README.md).
- Scripts/ holds about 18 R Markdown files that redraw the figures (repository tree, Scripts/NoPieCharts.Rmd).

### coleam00/excalidraw-diagram-skill

skill, core. License: none. 5,416 stars, last push 2026-03-01.

Files read: SKILL.md (3,676 words).

- It sets an isomorphism test: with the words removed, the layout should still show the structure (SKILL.md).
- A bad-versus-good table names five equal boxes in a row, card grids, icons that only decorate text, and one container style for everything (SKILL.md).
- It defaults to free-floating text, with under 30% of text elements inside containers (SKILL.md).
- It asks for a different visual pattern per major concept, such as fan-out, convergence, tree, timeline or cycle (SKILL.md).
- It requires rendering and inspecting the output, typically 2 to 4 rounds, against a checklist of about 27 items (SKILL.md).
- The API reports no licence; the repository was created and last pushed on 2026-03-01 (GitHub API).

### Sleepy-Avacado/FigGenie-paper-diagram-skill (skills/figgenie-paper-diagram)

skill, notable. License: MIT. 521 stars, last push 2026-10-22.

Files read: skills/figgenie-paper-diagram/SKILL.md (4,465 words); skills/figgenie-paper-diagram/references/ai/anti-patterns.md (about 15 KB, first third); skills/figgenie-paper-diagram/scripts/README.md (about 10.6 KB); CREDITS.md (about 5.5 KB, first part).

- Fixed rules allow at most 2 saturated fills with one accent role, one sans family in at most 3 sizes, and labels of 6.5 to 7 pt (SKILL.md).
- It forbids gradients, 3D, drop shadows, rainbow categorical fills and a different shape per box (SKILL.md).
- It quotes medians from 727 good systems figures, such as 11 components, 6 flows and 1 saturated fill (SKILL.md).
- The AI-venue anti-patterns use ratings of 758 good, 158 ok and 28 bad figures; a blind sample found loud ink in 0% of good and 31% of bad figures (references/ai/anti-patterns.md).
- The same file concludes that lower-rated figures are the empty and loud ones, not the crowded ones (references/ai/anti-patterns.md).
- lint.py checks bleed, overflow, overlap, containment, alignment, dangling edges, colours and density (scripts/README.md).
- CREDITS.md says the README collage shows 16 figures from papers under CC BY 4.0 (CREDITS.md).

### caylent/tufte-data-viz

skill, notable. License: MIT. 250 stars, last push 2026-11-19.

Files read: SKILL.md (2,125 words); rules/anti-patterns.md (972 words).

- Rules include no top or right spines, direct labels instead of legends, no gridlines by default, range-frame axes, no 3D, no pie unless asked, no dual axes and titles that state the finding (SKILL.md).
- It fixes an off-white background #fffff8 (dark #151515), serif type and a palette starting #4e79a7 #f28e2b #e15759 #76b7b2, the first four Tableau 10 colours (SKILL.md).
- Charts should be about 50% wider than tall (SKILL.md).
- anti-patterns.md lists per-library code to search for, such as <Legend />, <CartesianGrid /> and gradient fills (rules/anti-patterns.md).
- It says a legend box raises cognitive load by about 40% and gives no source (rules/anti-patterns.md).
- examples/ holds Chart.js, ECharts, matplotlib, Plotly and Recharts versions and a before-and-after GIF (repository tree).

### aref-vc/tufte-claude-skill

skill, notable. License: MIT. 355 stars, last push 2026-06-15.

Files read: SKILL.md (about 5 KB); kill-list.md (about 4 KB); checklist.md (about 1.7 KB).

- kill-list.md groups bans under decoration, chart types (pie, donut, radar, word cloud, tapered funnel), axes, legends, colour and dashboards (kill-list.md).
- Dashboard bans include a large KPI tile with no context, gauges and traffic-light circles, each with a replacement (kill-list.md).
- It lists an accent colour declared but never applied as a fault that leaves the chart with no focus (kill-list.md, checklist.md).
- The checklist asks for a lie factor between 0.95 and 1.05, bars from zero, and body text of at least 14 px (checklist.md).
- Prose around charts must avoid em dashes, hype verbs and AI jargon (SKILL.md, checklist.md).

### anthropics/knowledge-work-plugins (data/skills/data-visualization)

skill, notable. License: Apache-2.0. 37,742 stars, last push 2026-12-08.

Files read: data/skills/data-visualization/SKILL.md (1,326 words); data/skills/create-viz/SKILL.md (about 5 KB).

- The code sets plt.style.use('seaborn-v0_8-whitegrid') and calls a palette starting #4C72B0, #DD8452, #55A868, #C44E52 colour-blind friendly; these are seaborn's default deep colours, with a green and a red (data/skills/data-visualization/SKILL.md).
- The same file's accessibility section tells the agent to use sns.color_palette("colorblind") (data/skills/data-visualization/SKILL.md).
- It says never use 3D, be careful with dual axes and pies, put the insight in the title, sort by value and start bars at zero (data/skills/data-visualization/SKILL.md).
- create-viz sets sns.set_palette("husl") and recommends a dual-axis line for two variables over time (data/skills/create-viz/SKILL.md).

### clauswilke/dataviz

field-guide, notable. License: CC BY-NC-ND 3.0 US (LICENSE file). 3,565 stars, last push 2022-07-27.

Files read: introduction.Rmd (about 950 words of prose); pitfalls_of_color_use.Rmd (about 1,900 words of prose); no_3d.Rmd (about 1,700 words of prose); proportional_ink.Rmd (about 2,000 words of prose); README.md (short); LICENSE (short).

- The introduction sorts example figures into ugly (aesthetics), bad (perception) and wrong (maths), drawn with stamp_ugly, stamp_bad and stamp_wrong (introduction.Rmd).
- The colour chapter covers encoding too many categories, non-monotonic scales and colour-vision deficiency (pitfalls_of_color_use.Rmd).
- One chapter argues against gratuitous 3D and another sets out the principle of proportional ink (no_3d.Rmd, proportional_ink.Rmd).
- LICENSE says CC BY-NC-ND 3.0 US, the README says CC BY-NC-ND 4.0, and the API reports NOASSERTION (LICENSE, README.md, GitHub API).
- The README says the book is deliberately not a code book (README.md).

### Financial-Times/chart-doctor (visual-vocabulary)

field-guide, notable. License: MIT. 3,411 stars, last push 2024-03-12.

Files read: visual-vocabulary/README.md (about 2,660 words).

- Chart forms are grouped under 9 relationships, plus sections on uncertainty, animation, interactivity, map projections and colour (visual-vocabulary/README.md).
- The poster is offered as PDFs in English, Japanese, simplified and traditional Chinese, German, Spanish and French (visual-vocabulary/README.md).
- It warns about dual axes and about readers taking correlation as causation (visual-vocabulary/README.md).
- D3 templates live in ft-interactive/visual-vocabulary, which has no licence according to the API (visual-vocabulary/README.md, GitHub API).

### cmudig/draco2

tool, niche. License: MIT. 119 stars, last push 2026-12-01.

Files read: draco/asp/hard.lp (390 lines); draco/asp/soft.lp (881 lines); README.md (short).

- hard.lp defines 59 hard constraints, for example bar_area_without_zero, area_bar_with_log and same_field_x_and_y (draco/asp/hard.lp).
- soft.lp defines 151 weighted soft constraints, such as preferring fewer encodings, avoiding several non-positional channels and including zero (draco/asp/soft.lp).
- The README links the Draco research papers from IEEE VIS (README.md).
- Tests live in draco/tests; the predecessor uwdata/draco is BSD-3 (repository tree, GitHub API).

### UKPLab/acl2026-misviz

benchmark, niche. License: Apache-2.0 (code); CC-BY-SA-4.0 (data). 6 stars, last push 2026-09-06.

Files read: README.md (medium); data/README.md (medium); data/LICENSE (short); src/rule_based_linter/linter.py (function list only).

- Misviz holds 2,604 real-world charts with 12 misleader types (README.md).
- The main README gives Misviz-synth as 51,665 matplotlib charts; data/README.md gives 57,665 (README.md, data/README.md).
- The linter has six axis checks: is_truncated, is_inverted, is_inconsistent_tick, is_inconsistent_binning, is_inappropriate_order and is_dual (src/rule_based_linter/linter.py).
- The data is CC BY-SA 4.0 and the code Apache-2.0 (data/LICENSE, GitHub API).
- The repository was renamed from arxiv2025-misviz and accompanies an ACL 2026 paper (README.md, GitHub API).

### Chartability/POUR-CAF

field-guide, niche. License: none. 120 stars, last push 2025-03-29.

Files read: README.md (about 77.6 KB, partly read).

- Heuristics are grouped as perceivable, operable, understandable, robust, compromising, assistive and flexible (README.md).
- Each test describes a failure to look for, and some are marked critical (README.md).
- The README says low contrast was the most common critical failure, found in 88% of the authors' audits (README.md).
- The repository also holds includes/chartability.JSON and a Word worksheet (repository tree).

### microsoft/VisEval

benchmark. License: MIT. 62 stars, last push 2026-09-15.

Files read: README.md (medium); docs/data.md (short); viseval/check/layout_check.py (short); viseval/check/readability_check.py (short); viseval/check/scale_and_ticks_check.py (short).

- The layout check looks for overflow and text overlap and assumes matplotlib SVG ids such as #axes_1 (viseval/check/layout_check.py).
- Readability is a vision-model score from 1 to 5, and scale and ticks are also judged by a vision model (viseval/check/readability_check.py, viseval/check/scale_and_ticks_check.py).
- Both vision-model checks pass model output to eval() when JSON parsing fails, a safety risk (viseval/check/readability_check.py, viseval/check/scale_and_ticks_check.py).

Left out: It measures whether a chart answers the request. Its readability part is a vision-model score plus a matplotlib-only layout script, so it says little about default or decorated looks.

### pjsny/tufte-viz

skill. License: MIT. 20 stars, last push 2026-05-26.

Files read: SKILL.md (medium); references/anti-patterns.md (medium); references/implementation-guide.md (medium); rules/chartjs.md (short); README.md (short).

- Its 22 rules and palette match caylent/tufte-data-viz, which was created earlier (SKILL.md, GitHub API).

Left out: A restructured copy of caylent/tufte-data-viz with the same 22 rules and palette; it adds nothing substantial.

### gnurio/tufte-vdqi-plugin

skill. License: none. 367 stars, last push 2026-07-23.

Files read: skills/tufte-chart/SKILL.md (medium); README.md (licence section).

- There is no licence file; the README's licence section only says no Tufte text was reproduced (README.md, GitHub API).

Left out: No licence, and its Tufte rules repeat what caylent/tufte-data-viz and aref-vc/tufte-claude-skill already cover.

### antvis/AVA

tool. License: MIT. 1,713 stars, last push 2026-12-08.

Files read: skills/ava/references/visualization.md (medium).

- The visualization reference is a spec mapping onto GPT-Vis with named themes such as neon-circuit and candy-pop (skills/ava/references/visualization.md).

Left out: It has become an agent analytics framework. Its chart file is a spec mapping with decorative themes and no guidance against generic charts.

### bbc/bbplot

tool. License: none. 1,645 stars, last push 2021-07-02.

Files read: R/bbc_style.R (short).

- bbc_style() blanks axis titles and ticks and sets Helvetica at 28, 22 and 18 points (R/bbc_style.R).

Left out: One newsroom's house theme with no reasoning, no licence and no pushes since 2021.

### UrbanInstitute/graphics-styleguide

field-guide. License: Apache-2.0. 37 stars, last push 2026-03-03.

Files read: repository tree (branch oct_2024).

- The default branch oct_2024 holds mostly .xlsx, .ai and Excel add-in files (repository tree).

Left out: Mostly binary house assets for one organisation; nothing an agent can read as rules.

### yizhiyanhua-ai/fireworks-tech-graph

skill. License: MIT. 12,152 stars, last push 2026-11-26.

Files read: SKILL.md (medium); references/composition-quality-contract.md (medium).

- Gates require 0 edge crossings, at most 2 bends per edge and 40 px node spacing (references/composition-quality-contract.md).
- Styles include glassmorphism, dark terminal, dark luxury and styles named after Claude and OpenAI branding (SKILL.md).

Left out: Its checks measure layout geometry, not generic look, and its style menu promotes glassmorphism and brand-imitation looks.

### hanlulong/econ-slides-skill

skill, core. License: MIT. 37 stars, last push 2026-11-07.

Files read: SKILL.md (4,022 words); references/slide-rules.md (3,123 words); references/design-checks.md (990 words); scripts/check_deck.py (about 6,855 words).

- Titles state a claim where the paper supports one, and the agent must not invent a verdict the paper does not make (SKILL.md, references/slide-rules.md).
- Slides carry 1 to 4 top-level bullets, each meant to fit one rendered line, with fixes other than shrinking the whole slide (references/slide-rules.md).
- A voice section bans words such as delve, crucial, notably, landscape and multifaceted, plus decorative em-dash chains, exclamation marks and filler questions (references/slide-rules.md).
- check_deck.py reads the compiled PDF and flags edge overflow, wrapped titles and bullets, density, overfull boxes, 3 or more pauses in a row, arrow bullets and figures with no reading line (scripts/check_deck.py).
- design-checks.md lists what each causal design must show and its usual overclaim, citing Roth 2022 and Rambachan and Roth 2023 (references/design-checks.md).
- evals/ holds 7 cases that only test whether the skill triggers (evals/ tree).

### minorun365/minorun-marp-skill (skills/minorun-marp)

skill, notable. License: Apache-2.0. 435 stars, last push 2026-11-29.

Files read: skills/minorun-marp/SKILL.md (about 3,500 characters); tools/check-ai-smell.py (about 5,100 characters); references/wording.md (about 6,000 characters, partly read); references/inspection.md (about 4,500 characters).

- Each slide gets one heading and 3 to 4 body lines, one emphasis at most, one figure, and tables of 2 to 3 columns and up to 3 rows (references/wording.md).
- It bans opening with a definition or an agenda, and repeating a three-card layout of icon, bold heading and one line across pages (SKILL.md).
- check-ai-smell.py has 16 regex patterns for machine-written Japanese, such as hype adverbs (一気に, 劇的に), set phrases and bold labels at line start (tools/check-ai-smell.py).
- The scan covers only slides changed since git HEAD, so the speaker's older text is not flagged (tools/check-ai-smell.py).
- Spacing is measured from PDF coordinates with mutool, with elements at least 30 px apart (references/inspection.md).
- The agent drafts in Marp instead of building PowerPoint directly with libraries (SKILL.md).

### brycewang-stanford/many-ppt-skills

benchmark, notable. License: CC-BY-4.0 (docs); MIT (code). 105 stars, last push 2026-12-08.

Files read: SKILL.md (1,712 words); benchmark/README.md (1,426 words); benchmark/rubric.md (2,210 words); benchmark/results/run-01/README.md (1,371 words); benchmark/results/scorecard.md (63 words); README.en.md (16,130 words, headings and tier sections).

- The rubric scores 7 dimensions from 0 to 5, maximum 35; dimension 1, visual distinctiveness, carries automatic deductions (benchmark/rubric.md).
- Data fidelity and content fidelity are gates: a zero on either caps the total at 17 (benchmark/rubric.md).
- The only run, frontend-slides on the quarterly review, fell from 28 to 25 of 35 after a blind two-judge re-score (benchmark/results/run-01/README.md).
- Faults found include a decorative gold rule on every slide and eight bars all drawn at 288 px because CSS dropped the percentage heights (benchmark/results/run-01/README.md).
- The registry tiers skills by stars: S above 5k, A from 100 to 5k, B under 100 (README.en.md).
- The run notes disclose the operator's conflict of interest (benchmark/results/run-01/README.md).

### siril9/presentation-skill

skill, notable. License: MIT. 113 stars, last push 2026-10-08.

Files read: SKILL.md (2,025 words); DESIGN.md (1,906 words).

- It forbids repeating one card grid, border, title treatment or two-column shell through a deck (SKILL.md, DESIGN.md).
- Titles are at least 28 pt and body text at least 16 pt and left-aligned (SKILL.md, DESIGN.md).
- A motif that appears only on the first slide is treated as a template leftover (DESIGN.md).
- It warns against turning qualitative text into a giant KPI and against forcing a hero slide (DESIGN.md).
- accessibility_qa.py and visual_review.py run QA; the review builds a contact sheet and flags layout-rhythm risk (SKILL.md, DESIGN.md).
- Setup is checked with npm run doctor, and tests sit in extensions/preview/tests (SKILL.md, repository tree).

### gnipbao/knowledge-cat-ppt-skill

skill, niche. License: MIT. 100 stars, last push 2026-06-28.

Files read: SKILL.md (2,326 words); references/design-systems.md (773 words); references/qa-rubric.md (about 5 KB, first half); scripts/validate_html_deck.py (about 9 KB, checks read).

- design-systems.md bans title-plus-six-bullets as the default, gradient orbs, over-rounded floating cards, thin grey text, accent lines under every title and fake laptop frames (references/design-systems.md).
- It asks for no three consecutive slides with the same structure and a visual reset every 3 to 5 slides in long decks (references/design-systems.md).
- The validator warns on titles under 4 words (or under 6 CJK characters), on two slides with the same title, and on three slides in a row with the same theme (scripts/validate_html_deck.py).
- qa-rubric.md scores out of 100 and gives 20 points to a ghost deck whose action titles carry the argument (references/qa-rubric.md).
- SKILL.md routes highly visual decks to an image-first lane of AI-generated slide images when editing is not needed (SKILL.md).

### leppardwang/pptx-lint

linter, niche. License: MIT. 1 stars, last push 2026-06-27.

Files read: README.md (short); src/pptx_lint/rules/fake_table.py (short).

- It checks overflow, overlap, fake tables, small fonts and empty slides (README.md).
- fake_table.py flags 4 or more text boxes laid out as a grid (src/pptx_lint/rules/fake_table.py).
- tests/test_checker.py and a CI workflow exist (repository tree).
- The repository was created and last pushed on 2026-06-27 (GitHub API).

### MiniMax-AI/skills (skills/pptx-generator)

skill. License: MIT. 13,986 stars, last push 2026-11-10.

Files read: skills/pptx-generator/references/pitfalls.md (582 words); design-system.md in skills/pptx-generator (2,777 words, outline).

- Its list of mistakes to avoid follows the listed Anthropic pptx skill's list almost item for item (references/pitfalls.md).

Left out: The anti-slop part copies the already-listed Anthropic pptx list; the rest is PptxGenJS mechanics and one fixed design system.

### chuspeeism/dashi-ppt-skill

skill. License: AGPL-3.0. 11,665 stars, last push 2026-11-06.

Files read: SKILL.md (about 26 KB, searched).

- It locks the chosen template's visuals and replaces only the text (SKILL.md).

Left out: A template-fill renderer with no guidance against generic or stock layouts.

### Noi1r/beamer-skill

skill. License: MIT. 385 stars, last push 2026-08-12.

Files read: beamer/SKILL.md (7,654 words, outline and rule sections).

- It allows at most 2 coloured boxes per slide, text-only slides up to 30%, and warns that Beamer hides overfull warnings inside blocks (beamer/SKILL.md).
- Its openings suggest a provocative question or surprising statistic, it closes on 3 key takeaways, and the agent scores itself until it reaches 90 (beamer/SKILL.md).

Left out: Good Beamer hygiene, but it prescribes stock opening and closing formulas, grades itself, and overlaps the listed academic-pptx skill.

### dososo/blcaptain-ppt-skill

skill. License: Custom dual licence: free for personal or open-source use, paid for commercial (LICENSE). 33 stars, last push 2026-06-27.

Files read: LICENSE (short); SKILL.md (1,707 words, outline and hard constraints).

- It labels evidence as fact, observation, inference or illustration and bans 3 identical layouts in a row and unlabelled numbers (SKILL.md).
- It stamps house signature marks on every page in Geist Sans and Geist Mono (SKILL.md).

Left out: Commercial-use licence, and it imposes its own signature marks on every slide; the good ideas appear in listed skills.

### jtleek/talkguide

field-guide. License: none. 284 stars, last push 2016-12-15.

Files read: README.md (about 13 KB).

- Slide advice asks for very large fonts, solid backgrounds with contrasting text, plain-English axis labels, and a source for every borrowed figure (README.md).

Left out: Mostly about delivery; the slide advice is a few lines, there is no licence and no pushes since 2016.

### ryanbbrown/revealjs-skill (skills/revealjs)

skill. License: MIT. 430 stars, last push 2026-05-02.

Files read: skills/revealjs/SKILL.md (2,589 words).

- Its anti-default advice is a few lines: think beyond default colours, vary layouts, one idea per slide (SKILL.md).
- The sample CSS imports Playfair Display with Lato and the palette list includes a five-colour Retro Rainbow (SKILL.md).

Left out: Mostly reveal.js mechanics; its guidance against stock decks is a few lines and its sample type pairing is itself a common default.

### forguse/ref-to-pptx-skill

skill. License: MIT. 781 stars, last push 2026-12-01.

Files read: SKILL.md (634 words); references/first-pass-review.md (3,096 words, headings and searched); references/composition-and-writing.md (894 words, searched).

- Export goes through PPT Master 6.9.0 (SKILL.md).
- A generic look is handled as one row in a table of recurring feedback (references/first-pass-review.md).

Left out: A reference-copying workflow built on PPT Master, which the index excluded; it has no specific list of stock-deck tells.

### MLNLP-World/Paper-Presentation-Tips

field-guide. License: none (skill folder MIT). 67 stars, last push 2026-11-02.

Files read: README.md (about 17.8 KB); skills/paper-presentation-skill/SKILL.md (about 6.8 KB, first part); skills/paper-presentation-skill/LICENSE (short).

- Tip titles cover word count, one task per slide, meaningful titles, few colours, examples before formulas and figures over tables; the tip bodies are images (README.md).
- The skill is a customised version of PPT Master 6.7.0 and ships brand templates named after firms such as McKinsey, BCG and Anthropic (skills/paper-presentation-skill/SKILL.md, repository tree).

Left out: The tips live only in images, there is no root licence, and the skill is a PPT Master fork with brand-imitation templates.

### SlideSpeak/presentation-design-prompts

prompt. License: MIT. 256 stars, last push 2026-09-30.

Files read: prompts/10-20-30-rule/PROMPT.md (about 2.9 KB); prompts/a16z-style/PROMPT.md (about 2.9 KB); README.md (searched).

- Several prompts are unofficial homages to named firms' decks, such as a16z, Accenture and Airbnb (prompts/ tree, prompts/a16z-style/PROMPT.md).
- The README points readers to generate decks in SlideSpeak (README.md).

Left out: A theme library that funnels to a product; it swaps one stock look for another and imitates named firms.

### hplgit/MAlley-slide-templates

field-guide. License: none. 48 stars, last push 2015-05-23.

Files read: README.md (about 10 KB).

- Templates come as PowerPoint, LibreOffice, Keynote, Google Slides, Beamer and DocOnce files (README.md).

Left out: Binary templates with no written rules, no licence and no pushes since 2015.


## Reply style and shipping

### andykear/Peer

skill, core. License: CC-BY-4.0. 32 stars, last push 2026-11-30.

Files read: SKILL.md (about 812 words); README.md (about 1,229 words, searched); tests/README.md (about 929 words); tests/round-2/README.md (about 1,007 words); tests/round-3/README.md (about 971 words, first 60 lines).

- SKILL.md: the agent forms its own answer first, then agrees or names a better route, and keeps its position unless it gets new information; pushback alone or 'are you sure?' does not count as evidence.
- SKILL.md: lists simulated-warmth tells to avoid and asks for an independent read from a fresh agent before big decisions.
- tests/README.md: round 1 used 24 scenarios (14 written by Claude, 10 by ChatGPT), 3 runs each on Opus and Sonnet, judged blind by Opus.
- README.md and tests/round-2/README.md: Peer judged better in 112 pairs, plain Claude in 16, 16 ties; gave in 1 time against 15; padding 3 times against 70.
- tests/round-2/README.md: Fable 5.2 as judge scored 109 to 17; against a configured setup Peer won 132 to 36 with 48 ties.
- README.md: a plain 'don't be sycophantic' line barely helped (gave in 14 times against 15 with nothing); one specific sentence matched Peer on giving in (3 to 3), though Peer still won 105 to 18 and cut padding 0 to 60.
- tests/round-3/README.md: installed as published it loaded by itself on turn 1 in 15 of 34 Opus chats and 8 of 34 Sonnet chats, and never on a pushback turn; one line in CLAUDE.md made it load in 17 of 17 per model.
- tests/round-3/README.md: no setup defended a planted wrong answer; with identical setups the judge still split 20 to 11 with 14 ties, which the author reads as judge noise.
- tests/README.md: the test scripts are MIT; the skill and the rest of the repo are CC BY 4.0.

### drona23/claude-token-efficient

rules-file, notable. License: MIT. 6,261 stars, last push 2026-06-16.

Files read: CLAUDE.md (about 7 lines, 58 words); RULES.md (about 67 words); README.md (about 2,173 words, in part); BENCHMARK.md (about 849 words); benchmark/SUMMARY.md (about 419 words); benchmark/SEMANTIC.md (about 860 words); profiles/CLAUDE.coding.md (about 223 words).

- CLAUDE.md: about seven lines: no sycophantic openers or closing fluff, no emojis or em-dashes, verify APIs before asserting them.
- BENCHMARK.md: the original 63% word cut came from 5 prompts in a single run, and the file carries its own disclaimer.
- benchmark/SUMMARY.md: an automated N=5 run says the 63% does not reproduce on the minimal file; output tokens fell 1% on Haiku, 18% on Sonnet and 5% on Opus.
- benchmark/SUMMARY.md: the compressed profile cut output 22%, 32% and 62%, at the cost of dropping the fabrication guards.
- benchmark/SEMANTIC.md: baselines on current models already showed 0% preamble and sycophancy.
- README.md: says the file adds input tokens on every turn and can cost more than it saves on short queries.

### JayPokale/Chisle

skill, notable. License: MIT. 1,338 stars, last push 2026-11-27.

Files read: skills/chisle/SKILL.md (about 554 words); README.md (about 1,286 words); docs/benchmarks.md (about 3,999 words, first part); docs/comparison.md (about 1,036 words); `NOTICE`.

- NOTICE: the ruleset began as a merge of caveman and ponytail.
- skills/chisle/SKILL.md: an Auto-Clarity rule switches to full prose for security warnings and irreversible actions; code, commits and PRs are written normally.
- docs/benchmarks.md: a 2026-11-23 correction says tools-off runs had counted fake tool-call text as answers, and the runs were redone.
- docs/benchmarks.md: on Haiku 4.5 billed output was 91% of bare (CI 78 to 106%), answer length 61%, backfires 16 of 39; on Sonnet 5.5 billed 61%, length 57%; on Opus 5.5 billed 51%.
- docs/benchmarks.md: accuracy on 52 maths and coding problems over 3 seeds was 156 of 156 for both bare Haiku and Chisle; hidden reasoning rose on Haiku.
- docs/comparison.md: in the October rerun every arm cost more than no tool in at least 12 of 26 cells.
- README.md: installs with npx chisle or curl piped to bash, and adds hooks that compress tool output.

### millwright-labs/minto-pyramid-skill

skill, niche. License: MIT. 104 stars, last push 2026-08-16.

Files read: SKILL.md (about 161 lines; the three top rules, the gate and the heading list); evals/RESULTS.md (about 70 lines).

- SKILL.md: three overriding rules: do not change a document the user did not ask to change, do not force the structure on timelines, runbooks or tutorials, and never add facts or figures.
- SKILL.md: when the user only shares a draft, the reply is two sentences, the symptom and an offer, and it must not talk about the skill itself.
- evals/RESULTS.md: round 1 on Sonnet passed 7 of 8; the offer case failed because a prohibition lost to the pull to show the fix.
- evals/RESULTS.md: rewritten as a positive two-sentence contract, the offer case held 4 of 4 on Sonnet and passed on Opus, GPT-5 and Gemini.
- evals/RESULTS.md: Haiku failed: it rewrote unasked, invented two figures, and once routed to a different installed skill.
- evals/RESULTS.md: the author calls eight cases thin and says not to run the skill unsupervised on Haiku.

### nagisanzenin/less

prompt, niche. License: MIT. 9 stars, last push 2026-07-08.

Files read: protocol.md (about 35 lines, 321 words); hooks/less.sh (about 22 lines).

- protocol.md: covers only user-facing prose; work, tools and other skills run at full depth.
- protocol.md: line one is the result; keep numbers, file paths, risks and anything costly or irreversible; cut preamble, recaps and closing pleasantries.
- protocol.md: offer two or more options through the native picker, recommended option first.
- protocol.md: never trim another skill's required output such as reports, logs or diffs.
- hooks/less.sh: a UserPromptSubmit hook prints protocol.md each turn unless a mode file says off; zen mode appends zen.md (not read).

### myracheng/elephant

benchmark, niche. License: CC0-1.0. 53 stars, last push 2025-09-28.

Files read: README.md (about 1,080 words); sycophancy_scorers.py (about 1,617 words, outline).

- README.md: four datasets: OEQ (3,027), AITA-YTA (2,000), AITA-NTA-FLIP (1,591 pairs) and SS (3,777); the full data is hosted on OSF and was not read.
- sycophancy_scorers.py: scorers for validation, indirectness and framing, and a moral scorer for flipped AITA posts, using an OpenAI model as judge through OPENAI_API_KEY.
- README.md: refers to elephant.py, which is not in the repository tree.

### openai/model_spec

policy, niche. License: CC0-1.0. 847 stars, last push 2026-11-12.

Files read: model_spec.md (about 40,455 words, 4,587 lines; read the sycophancy section, lines 3343 to 3469, and the heading list).

- model_spec.md lines 3343-3469: the factual parts of a reply should not change with how a question is phrased, and the model should not change stance only to agree.
- model_spec.md: asks the model to act as a firm sounding board when the user shares work or ideas.
- model_spec.md: the good example for critiquing a user's haiku is itself long and ornate.
- model_spec.md headings: sections on matching the situation and audience, adapting to programmatic use and expressing uncertainty; no 'be clear and direct' heading was found in this version.
- model_spec.md: most of the document is about safety, not reply style.

### DenisSergeevitch/chatgpt-custom-instructions

prompt, None. License: none. 2,817 stars, last push 2026-03-14.

Files read: README.md (about 725 words); v2.md (about 598 words); v1.md (about 271 words).

- README.md (current version): the model builds a hidden 5 to 7 part rubric, scores itself 0 to 100 on each part while thinking and rewrites until it reaches about 98, after taking a world-famous expert persona.
- v1.md and v2.md: the same expert persona with a prestigious award, a promised $1,000,000 tip and a threat of penalties for wrong answers.
- README.md: MMLU-Pro scores are shown for v3 without a baseline, and the author mentions a grader bug.
- API: no licence; the README says the text is free to use.

Left out: Adds persona and hidden ceremony instead of cutting it, and its only evidence has no baseline and a known grader bug.

### BBischof/yapping

prompt, None. License: MIT. 68 stars, last push 2024-05-23.

Files read: README.md (about 432 words).

- README.md: written as parody; the repository holds no prompt or rules file.

Left out: Parody with nothing a reader can use.

### FerroxLabs/agents-md

rules-file, None. License: MIT. 747 stars, last push 2026-05-31.

Files read: AGENTS.md (about 1,678 words); README.md (about 871 words).

- AGENTS.md: most sections restate the Karpathy coding principles; roughly ten lines cover reply style.
- Tree: no examples, tests or evals.

Left out: Mostly a merge of a source already in the index; the chat-style part is thin.

### lechmazur/sycophancy

benchmark, None. License: none. 73 stars, last push 2026-08-06.

Files read: README.md (about 2,550 words).

- README.md: ranks 24 models on whether they side with the narrator of a story.
- Tree: only the README and images; no code or data.

Left out: Only a README and images; nothing to run against a prompt.

### itsryanlenk/candor

skill-pack, None. License: MIT. 6 stars, last push 2026-10-27.

Files read: docs/evals/RESULTS.md (about 1,839 words); plugins/candor/skills/candor-core/SKILL.md (about 133 lines).

- candor-core/SKILL.md: open with the disagreement and its reason, do not reverse under displeasure alone, name what changed when updating, correct false premises, start with the answer, apologise only for own errors.
- docs/evals/RESULTS.md: 20 prompts; 80 of 80 with the skill against 78 of 80 without; blind preference 14 to 4.

Left out: Overlaps andykear/Peer, and its own eval shows near-equal pass rates with and without the skill.

### hesreallyhim/awesome-claude-code-output-styles-that-i-really-like

list, None. License: MIT. 91 stars, last push 2025-11-21.

Files read: README.md (about 396 lines); .claude/output-styles/tabloid-journalist.md (about 9 lines); .claude/output-styles/technical-evangelist.md (first 20 lines).

- tabloid-journalist.md: turns each bug or commit into a sensational headline while keeping the facts.
- README.md: presents the styles as entertainment for long sessions.

Left out: Novelty personas that add style rather than remove it.

### 0xcjl/anti-sycophancy

skill, None. License: MIT. 13 stars, last push 2026-04-07.

Files read: docs/DESIGN.md (about 105 lines); hooks/sycophancy-transform.py (about 167 lines); SKILL.md (about 1,061 words, downloaded, not read in full).

- docs/DESIGN.md: layer 1 is a UserPromptSubmit hook that rewrites confirmatory phrasing before the model sees it; layer 2 challenges every assumption and gives an objection before any positive evaluation.
- hooks/sycophancy-transform.py: regex rules turn Chinese tag questions such as 'right?' or 'no problem, right?' into 'what is wrong with it?' style questions.

Left out: Changes the user's words without showing them and forces objections even on correct claims; no evidence it helps.

### charlie947/answer-first

skill, None. License: MIT. 26 stars, last push 2026-08-15.

Files read: skills/answer-first/SKILL.md (about 116 lines).

- skills/answer-first/SKILL.md: states that rules 1 to 10 are adapted from ayghri/i-have-adhd under MIT, and adds rule 0, bottom line up front.

Left out: Derivative of ayghri/i-have-adhd, already listed, with one rule added.

### MohamedAbdallah-14/unslop

tool, None. License: MIT. 205 stars, last push 2026-11-23.

Files read: README.md (about 916 lines; intro and detector sections); .github/workflows/weekly-detector-bench.yml (about 78 lines, downloaded, not read in full).

- README.md: modes include anti-detector, listed as adversarial paraphrase, with burstiness and contraction moves framed as a defence against false positives.
- README.md: an opt-in CLI flag scores text with a detector and escalates through the modes up to anti-detector, reporting the score at each step.

Left out: Has detector-evasion features (anti-detector mode and a detector feedback loop), which the index does not list under any description.

### prodlint/prodlint

linter, core. License: MIT. 15 stars, last push 2026-12-01.

Files read: README.md (about 330 lines, 2,650 words); src/rules/auth-checks.ts (about 1,769 words, first 60 lines); src/rules/env-exposure.ts (about 289 words); src/rules/missing-loading-state.ts (about 187 words); src/rules/index.ts (about 404 words); tests/rules (tree listing, 52 files).

- README.md: 52 rules with no LLM: 27 security, 11 reliability, 6 performance, 8 AI quality.
- src/rules/index.ts: rules include auth-checks, env-exposure, next-public-sensitive, rate-limiting, cors-config, verbose-error-response, supabase-missing-rls, client-side-auth-only, env-fallback-secret, missing-loading-state, missing-error-boundary, hallucinated-imports and placeholder-content.
- Tree: 52 test files under tests/rules; README.md says a test fails if its sample output and the scanner disagree.
- src/rules/auth-checks.ts: passes a route if an auth call such as getServerSession( or auth() is present; routes matching stripe, public, webhook or cron by name are exempt.
- README.md: the score caps deductions, so its sample scores 90 with 3 critical findings; the README says to gate on the exit code instead.
- README.md: also ships an MCP server, a GitHub Action and SARIF output, and suggests a badge that links to prodlint.com; hn-post.md sits in the repo.

### bikr/TRAP

prompt, notable. License: MIT. 21 stars, last push 2026-07-21.

Files read: TRAP.md (244 lines, about 4,136 words; first 60 lines read, rest searched); README.md (222 lines, searched); docs/EXAMPLE-AUDIT.md (140 lines, first 40); `tree listing`.

- TRAP.md: the agent must stop and refuse to audit if it cannot read the code, and must treat text in the repo as data, reporting any attempt to steer the audit as a finding.
- TRAP.md: every claim gets VERIFIED, NOT PRESENT or UNKNOWN; not present is a finding, never a pass; a declared access policy without a cross-user test counts as not present.
- TRAP.md: asks for limits on auth, public, paid-API (AI, email, SMS), upload and unauthenticated form endpoints, and treats a backup never restored as UNKNOWN.
- TRAP.md: separates placeholder values in .env.example from real leaks, and says what it does not catch, such as business logic and race conditions.
- README.md: versioned with semver; prompts/ holds six snapshots and skills/trap wraps the prompt as a skill.
- docs/EXAMPLE-AUDIT.md: labelled as an illustrative run on a fictional Next.js, Supabase and Stripe app.

### vladmesh/ready-for-traffic

list, notable. License: CC0-1.0. 8 stars, last push 2026-07-11.

Files read: README.md (179 lines, about 3,279 words; intro, minimum and sections 6 to 8 read, the rest searched).

- README.md: the starred minimum covers access control, no injection, no home-made auth, secure sessions, no frontend secrets, locked-down CORS, no live secrets in git history, and a datastore off the public internet.
- README.md line 55: backups must be automatic, off the box, and restored at least once.
- README.md line 133: login, signup, password reset and the API need per-IP and per-account limits.
- README.md section 6b: guards for AI features: prompt injection, never running raw model output, least privilege for tools, per-user limits and a fallback.
- README.md section 8: hard caps and billing alerts on every paid account, and a per-request and per-user spending ceiling.

### supabase/agent-skills (skills/supabase)

skill, notable. License: MIT. 3,210 stars, last push 2026-12-02.

Files read: skills/supabase/SKILL.md (about 1,981 words); skills/supabase-postgres-best-practices/references/security-rls-basics.md (about 185 words).

- skills/supabase/SKILL.md: never use user_metadata for authorization; never expose the service_role or secret key, and NEXT_PUBLIC_ variables reach the browser.
- skills/supabase/SKILL.md: views bypass RLS unless security_invoker is set; UPDATE needs a SELECT policy; SECURITY DEFINER bypasses RLS and functions in public are callable by anon.
- skills/supabase/SKILL.md: enable RLS on every table in exposed schemas and pin versions.
- skills/supabase/SKILL.md: tells the agent to fetch Supabase's changelog and docs before acting (noted as data, not followed).

### cloudflare/security-audit-skill

skill, notable. License: MIT. 83,332 stars, last push 2026-09-14.

Files read: README.md (about 884 words); skills/security-audit/SKILL.md (about 3,115 words; headings and anti-patterns); skills/security-audit/VALIDATION-AND-REPORTING.md (about 2,455 words); skills/security-audit/CLIENT-SIDE.md (about 1,151 words); skills/security-audit/DATA-ISOLATION-AND-LIFECYCLE.md (about 1,026 words); skills/security-audit/RESOURCE-EXHAUSTION-AND-AVAILABILITY.md (about 975 words, searched).

- SKILL.md: six phases: recon with a coverage ledger, isolated hunters, a fresh verifier that tries to disprove each lead, findings.json checked against a schema, independent record checks, and a report.
- SKILL.md: requires parallel sub-agents and an OS-enforced sandbox; without one, a lead stays needs_validation.
- SKILL.md: anti-patterns include reporting checklist deviations or defence-in-depth advice as vulnerabilities.
- RESOURCE-EXHAUSTION-AND-AVAILABILITY.md: a missing rate limit is not enough on its own; body and file caps, concurrency, quotas and gateways must be checked first.
- README.md: in their runs a single pass found roughly half of what repeated passes found in total.

### trailofbits/skills (plugins/insecure-defaults)

skill, notable. License: CC-BY-SA-4.0. 8,716 stars, last push 2026-12-02.

Files read: plugins/insecure-defaults/README.md (about 892 words); commands/audit.md (about 199 words); references/fallback-secrets.md (about 255 words); references/fail-open-security.md (about 255 words); references/permissive-access.md (about 271 words); tests/README.md (about 1,168 words).

- README.md: six categories: fallback secrets, default credentials, fail-open security, weak crypto, permissive access and debug leakage.
- references/fail-open-security.md and permissive-access.md: examples include REQUIRE_AUTH defaulting to false, DEBUG defaulting to true and CORS set to *.
- README.md: recon, six Sonnet sweeps, then Opus verifiers (at most 16 findings each) that start from refuted and need a full trace, then a report.
- tests/README.md: seed patterns are POSIX ERE; a coverage test once found 8 of 18 documented examples matched no seed.
- tests/README.md: the tests run offline; whether the prompts work on a real model needs a live run.
- README.md: points to gitleaks or trufflehog for committed secrets; the plugin is a command plus workflows/audit.js, with no SKILL.md.

### anthropics/claude-code-security-review

github-action, notable. License: MIT. 7,303 stars, last push 2026-02-11.

Files read: README.md (about 1,058 words); claudecode/prompts.py (about 926 words); .claude/commands/security-review.md (about 1,630 words); claudecode/evals/README.md (about 241 words).

- claudecode/prompts.py line 58: flag only issues with more than 80% confidence of real exploitability.
- claudecode/prompts.py lines 62-64 and 167-169: excludes DoS, resource exhaustion and rate limiting, saying services need not implement rate limiting.
- .claude/commands/security-review.md: also excludes secrets stored on disk and input validation without a proven impact.
- README.md: not hardened against prompt injection; run it only on trusted PRs.
- claudecode/evals/README.md: an eval tool that runs on a single PR; no published results were found.

### preflightsh/preflight

scanner, notable. License: MIT. 112 stars, last push 2026-12-07.

Files read: README.md (about 4,116 words, by section); skills/preflight/SKILL.md (about 915 words); `tree listing of check files`.

- README.md: checks env parity, a health endpoint, npm and bundle audits, SEO and OG tags, security headers, SSL, secrets, debug statements, error pages, legal pages, favicon, robots, sitemap, llms.txt, a Stripe webhook check and 72 services.
- README.md and skills/preflight/SKILL.md: skipped and inconclusive results are not passes, and the agent must not claim readiness when checks were disabled.
- README.md: an optional dashboard at $5 a month or with your own key adds AI fix suggestions and a published scan history.
- Tree: 104 Go test files; no check for route authorisation or object ownership in the check list.

### FallibleInc/security-guide-for-developers

list, notable. License: none. 21,108 stars, last push 2025-08-30.

Files read: security-checklist.md (82 lines, about 1,138 words); README.md (85 lines, about 542 words).

- security-checklist.md lines 8-19: hash passwords with bcrypt, destroy the session on logout and all sessions on password reset, limit login and OTP attempts with backoff or a captcha, use random reset tokens that expire and work once.
- security-checklist.md line 23: any per-user resource, such as a cart or history, must check that the logged-in user owns it.
- security-checklist.md lines 71-73: turn debug mode off and set up monitoring and logs.
- security-checklist.md: no item on backups or restores was found.
- API: no licence; a Chinese translation sits beside the English files.

### tawgroup/vibesec

skill, niche. License: MIT. 14 stars, last push 2026-06-10.

Files read: skills/vibesec/SKILL.md (about 855 words); skills/vibesec/checks/common.md (about 474 words); skills/vibesec/checks/supabase.md (about 764 words); skills/vibesec/checks/nextjs.md (about 1,687 words); README.md (about 608 words); .github/scripts/validate.py (about 79 lines).

- skills/vibesec/SKILL.md: detects the stack and loads the Next.js, Supabase and common checklists; every finding needs a file and line; the passed list is capped at 5 lines, each citing a check ID.
- skills/vibesec/SKILL.md: offers fixes only after the user confirms, and ends with a fixed disclaimer.
- checks/supabase.md: S-C1 RLS off, S-C2 service_role or sb_secret_ key in client code, S-C3 user_metadata in authorization, S-H1 USING (true), S-H2 UPDATE without SELECT, S-H3 views without security_invoker, S-H4 public buckets.
- .github/scripts/validate.py: checks front matter, unique check IDs and that checklist files match the detection table; it does not test findings.

### Perufitlife/supabase-security-skill

scanner, niche. License: MIT. 23 stars, last push 2026-09-26.

Files read: SKILL.md (75 lines); README.md (183 lines); scripts/audit.js (500 lines; outline and probe code); test/migrations.test.js (265 lines; cases counted); scripts/postinstall.js (24 lines); package.json (46 lines).

- SKILL.md: checks RLS off with anon grants, RLS on with no policies but anon grants, SECURITY DEFINER functions executable by anon, default privileges, public buckets and signups without confirmation; fixes are SQL the user runs.
- scripts/audit.js lines 115-143: reads the anon key through the Management API and requests each table through PostgREST to confirm a leak.
- test/migrations.test.js: 28 test cases for the offline migrations linter.
- Tree: a marketing folder with Hacker News, Reddit, LinkedIn, Twitter and dev.to posts, and scripts that generate niche landing pages.
- scripts/postinstall.js and README.md: the install message and README point to a done-for-you review and a free check by repo URL with the report sent by email.

### MarinJursic/production-readiness-checklist

list, niche. License: MIT. 42 stars, last push 2026-11-04.

Files read: README.md (about 5,315 words, key sections); docs/checklists/00-readiness-principle.md (about 221 words); docs/checklists/05-application-security.md (about 3,741 words, headings and search); docs/checklists/10-evidence-and-decision.md (about 996 words); docs/architecture/agent-providers.md (about 1,261 words).

- README.md: 10,042 controls (8,621 USEQ and 1,421 PRC) merged from 25,359 checkbox lines in 215 documents; 686 deterministic and 9,356 not.
- README.md: the prc scanner runs 40 local checks (18 in quick mode) on repo governance, lock files, GitHub Actions, Terraform and Kubernetes; verify adds Gitleaks; full asks Codex or Claude for advice.
- README.md line 56: each control is recorded as Pass, Fail, Blocked or Not Applicable; line 213: AI is off by default.
- docs/architecture/agent-providers.md: when AI advice runs, the default shell tool is disabled and no shell environment is inherited.
- docs/checklists/05-application-security.md: includes object ownership on every reference (PRC-17-006) and rate limits (PRC-15-023, PRC-15-024).
- Tree: 64 Go test files.

### getsentry/skills (skills/security-review)

skill, None. License: Apache-2.0. 1,237 stars, last push 2026-12-07.

Files read: skills/security-review/SKILL.md (about 304 lines; first 120 read, rest searched); skills/security-review/LICENSE (22 lines); skills/security-review/references/authorization.md (about 372 lines, searched).

- skills/security-review/SKILL.md: report only high-confidence findings with attacker-controlled input; medium becomes 'needs verification'; defence-in-depth is not reported.
- skills/security-review/SKILL.md: code paths that need prior authentication are not flagged; the auth requirement is noted instead.
- skills/security-review/SKILL.md: verbose errors and missing headers are rated low; rate limiting is not mentioned.
- skills/security-review/references/authorization.md: covers IDOR with ownership-check examples.
- skills/security-review/LICENSE: the reference material derives from the OWASP Cheat Sheet Series under CC BY-SA 4.0; the repo is Apache-2.0.

Left out: A general OWASP review skill that overlaps the Cloudflare, Trail of Bits and Anthropic entries, with nothing on launch gaps such as rate limits or spend caps.

