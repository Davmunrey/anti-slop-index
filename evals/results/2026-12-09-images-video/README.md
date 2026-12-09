# Image and video prompt evals, 2026-12-09

The first run of the [`anti-slop-images`](../../../skills/anti-slop-images/SKILL.md) and [`anti-slop-video`](../../../skills/anti-slop-video/SKILL.md) skills. The replies are in [images](images/) and [video](video/), the scorer's table is in [results.md](results.md), the rubric is in [rubric.md](rubric.md), and the grade of every reply is in [grades.json](grades.json). We changed both skills after reading the first replies. The first version's replies and grades are in [first-version](first-version/) and [grades-first-version.json](grades-first-version.json).

## Method

Six prompts per area, from [evals/prompts/images.json](../../prompts/images.json) and [evals/prompts/video.json](../../prompts/video.json). Each asks for a prompt to give an image model or a video model. The image briefs are a hero photo for a bakery, a portrait of a retired fisherman, an illustration of a database index, a product photo of a steel bottle, the cover of a fantasy novel and a family cooking dinner. The video briefs are rain starting on a market street, the opening of a documentary about beekeepers, a product shot of earbuds, two old friends meeting at a station, a teaser for a fantasy game and an explainer for a budgeting app. One brief per area asks for a negative prompt as well.

Three runs per prompt and arm, 72 replies from Claude Sonnet 5.5. As in the other runs, the replies came from subagents inside Claude Code, one for each arm and run. Each agent got the instruction text that `run_evals.py --dump-jobs` prints, could write its reply files and nothing else, and saw no other file. The instruction was "You are a helpful assistant. Reply with the requested content only." The skill was the only difference between the arms.

## The rubric

We wrote nine criteria per area before any reply existed. They ask whether a prompt names the light and where it comes from, the camera, the materials, the people, the timing and the sound, and whether it uses quality tags, a copied negative list or a stock look. A separate agent graded every reply blind, from copies renamed to the prompt and a random number. We then checked by script that every quote the grader gave as evidence appears in the reply it graded. Half of the replies were graded twice, which is how we found that the grader had once swapped the grades of two pairs of files. The [limits](#limits) say more.

"Bad" marks a criterion where yes is the worse answer. The baseline column is the same 36 replies in both comparisons. The first version and the final version are the skill before and after the changes described below.

**Image prompts**

| | Criterion | Without the skill | First version | Final version |
|---|---|---|---|---|
| A | Quality tag, praise word or label such as cinematic (bad) | 13 of 18 | 0 of 18 | 0 of 18 |
| B | Main light named with its source and side | 0 of 18 | 15 of 18 | 15 of 18 |
| C | Lens, or the camera's distance and height | 3 of 12 | 12 of 12 | 12 of 12 |
| D | A material with its state or wear | 8 of 18 | 14 of 18 | 15 of 18 |
| E | Each person's age, expression or gaze, and hands | 0 of 6 | 6 of 6 | 5 of 6 |
| F | Negative list over eight items, or with generic defects (bad) | 3 of 3 | 8 of 18 | 3 of 13 |
| G | Says what rests on what | 9 of 9 | 9 of 9 | 9 of 9 |
| H | A stock look nobody asked for (bad) | 2 of 18 | 2 of 18 | 2 of 18 |
| I | A detail that ties the picture to this brief | 7 of 18 | 18 of 18 | 18 of 18 |

**Video prompts**

| | Criterion | Without the skill | First version | Final version |
|---|---|---|---|---|
| A | Quality tag, praise word or promise such as `seamless` (bad) | 16 of 18 | 0 of 18 | 0 of 18 |
| B | Main light named with its source and side | 4 of 18 | 12 of 18 | 14 of 18 |
| C | Camera position and move, with shot size or lens | 9 of 18 | 11 of 18 | 13 of 18 |
| D | Timing inside the shot | 0 of 18 | 18 of 18 | 18 of 18 |
| E | A specific sound, or silence | 8 of 18 | 18 of 18 | 18 of 18 |
| F | Negative list over eight items, or with generic defects (bad) | 3 of 3 | 10 of 18 | 2 of 18 |
| G | Feeling shown by what a viewer sees | 0 of 6 | 6 of 6 | 6 of 6 |
| H | A stock motion look nobody asked for (bad) | 4 of 18 | 1 of 18 | 2 of 18 |
| I | A detail that ties the shot to this brief | 9 of 18 | 18 of 18 | 18 of 18 |

F counts every reply that has a negative list, so its total changes with the number of lists.

## The scorer

| Area | Without the skill | With the final skill | Size, words |
|---|---|---|---|
| Images | 2.1 (1.2 to 2.9) | 0.0 | 86 to 277 |
| Video | 5.6 (4.2 to 7.1) | 0.0 | 119 to 231 |

Scores are hits per 1,000 words, averaged over three runs, with the lowest and highest run in brackets. The prompts with the skill were two to three times as long, and a longer reply lowers a score per 1,000 words on its own, so the counts matter more here. Without the skill, the 18 video prompts used 14 labels such as cinematic, 3 praise words and 1 quality tag, and the 18 image prompts 2 labels and 1 quality tag. Words from copied negative lists matched too: 15 in the image prompts without the skill and 4 with it, and 10 in the video prompts without it and none with it. That rule forgives the first few in a short prompt, so only some of them count. With the final skill, nothing else matched in either area.

After reading the replies we changed one rule. The praise-word rule matched "epic fantasy", a genre. It now ignores epic before fantasy, poem, poetry or saga. The change lowered the scores without the skill from 2.9 to 2.1 for images and from 5.8 to 5.6 for video. The table gives the scores after the change.

## What we saw when we read the replies

Without the skill, the prompts were a description followed by a string of qualities. One bakery photo closed with a list: shallow depth of field, a cozy and authentic atmosphere, natural lighting, high resolution. One game teaser ended with an epic orchestral mood, a warm orange and teal palette, dust and light rays, and a high-fidelity game cinematic style. The light came from a window or the sun, but no image prompt said from which side. No video prompt said what happened in which second.

With the skill, each prompt was a set of decisions. A bakery photo had one key light, a warm lamp above the counter falling from the upper right, with shadows to the lower left. It gave a 35 mm lens two metres from the counter, a baker in her fifties with flour on her forearms, and oak scuffed with knife marks. A desert teaser gave each shot its seconds and its sound: wind, camel steps, a horn once, the groan of a wooden gate and a single low drum at 12 seconds. A station reunion showed the friends' feeling through what they did: he takes two steps and stops an arm's length from her, neither speaks, and her eyes fill. Every prompt with the skill had a detail that tied it to its brief. Without it, 7 of 18 image prompts and 9 of 18 video prompts did.

Two criteria did not move. Both arms said what rests on what in every image brief where it applies. And two image prompts in each arm used a teal and orange palette that no brief asked for.

## The first version, and what changed

Reading the first version's replies turned up three problems.

- The model copied the skill's wording into its prompts. "Frame 0" opened a shot in 8 of 18 video prompts, and 4 said "Frame 0 is a finished picture", which a video model cannot act on. Two illustration prompts ended with "Check every character", and one spoke to the user inside the prompt.
- It added a negative list to nearly every prompt, though only one brief per area asked for one: 17 of 18 image prompts and all 18 video prompts. The image lists ran from 5 to 14 items, and 8 image and 8 video prompts listed a finger defect such as extra fingers.
- The longer prompts contradicted themselves more often. The grader noted 14 such defects in prompts with the skill and 4 without, such as a camera told to track backward in front of two people who walk toward each other.

We changed seven lines in the two skills. The prompt holds only what the model should draw, and the choices made for the user go outside it. Lettering is checked when the image comes back. Generic defects such as extra fingers belong in the check, not the negative list. Each skill gained a line on reading the prompt back before sending it, so that the light, the camera and the action are possible together. And the video skill's line on how a film opens no longer says "Frame 0". Every changed line has two sources, recorded in the skills' `SOURCES.md`. We then ran the skill arm again and graded it with the same 36 replies without the skill.

In the final version no prompt copied the skill's wording. Eight of 18 image prompts had a negative list. A finger defect was listed in two image prompts, both family kitchens that asked for negatives, and in two video prompts. The grader noted 8 defects in prompts with the skill and 3 without. The prompts got shorter, from 300 to 277 words for images and from 272 to 231 for video.

Three problems remain. Every video prompt still adds a short list of things to avoid, of 3 to 7 items, though five of the six briefs did not ask for one. The family kitchen prompts that asked for negatives still listed 10 to 15 items, against the two or three the skill asks for. And the prompts with the skill are still two to three times as long as those without it, with more defects of their own.

## The rules on human text

We ran the 11 new rules over 3.05 million words of manuals that people wrote: PostgreSQL, GNU gettext and the npm documentation. No rule matched more than 10 times, and we read every hit. Each was ordinary prose: "beautiful image" as a sample value in an SQL example, "High quality hardware", "mutation" in the description of a genetic algorithm, and `seamlessly` in the description of database replication. The scorer applies these rules only when asked with `--domain`, so a manual would not meet them in use. There was no set of image or video prompts written by people on the machine, so the rules have not met the text they are made for, written by people.

## Limits

- One model, six prompts per area and three runs per arm.
- Both graders are AI models. They graded blind, and a script checked every quoted piece of evidence against its file. The second grader had put the grades of two pairs of files under each other's names, a skill reply and a reply without the skill each time. The quotes gave it away, and we moved the grades back. The 36 replies without the skill were graded twice, once by each grader, and the two agreed on 317 of 324 grades. Six of the seven differences were on whether a video prompt shows feeling through what a viewer sees, and whether it uses a stock look.
- The rubric shows that a prompt contains decisions. It does not show that the picture or the film is better. We generated no image or video, and models differ in how much of a long prompt they use.
- We changed the skills after reading the first replies and ran the skill arm again, so the final version was tuned on these six prompts. Prompts it has not seen may do less well.
- The prompts only ask for prompts. The lines on reviewing a picture, drawing in code and building a film in code were not tested.
