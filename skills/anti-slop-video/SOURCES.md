# Sources for anti-slop-video

The skill is written in our own words. These are the projects whose ideas it draws on, read on 2026-12-09. Every line rests on at least two of them, written separately. Two are under licences that forbid commercial use, feitangyuan/onetake (PolyForm Noncommercial) and the documents of lemomo-ai/lemo-opuscar (CC BY-NC), so from those we took ideas only, restated. The reading notes are in [research/thin-areas.md](../../research/thin-areas.md) and [research/other-media.md](../../research/other-media.md).

| Rules | Idea | Sources |
|---|---|---|
| 1 | Decide what the film says; draft three structures before choosing | feitangyuan/onetake, lemomo-ai/lemo-opuscar, Tejashmakwana/motionmaxxing, dev-bello/motion-director |
| 2 | Do not inherit a template's story or the last film's look | feitangyuan/onetake, kiana-liang/universal-video-prompt-skill |
| 3 | Build from the real product; invent nothing | echris6/motion-video-kit, Tejashmakwana/motionmaxxing, alexgreensh/anidoodle, Vincentwei1021/video-shotcraft, feitangyuan/onetake |
| 4 | Things a viewer can see and hear instead of mood labels | CyberJ0605/cinematic-video-prompt-engineer-skill, kiana-liang/universal-video-prompt-skill, OSideMedia/higgsfield-ai-prompt-skill, Vincentwei1021/video-shotcraft |
| 5 | A feeling through visible changes, not its name | kiana-liang/universal-video-prompt-skill, CyberJ0605/cinematic-video-prompt-engineer-skill |
| 6 | Fit the actions to the seconds | kiana-liang/universal-video-prompt-skill, CyberJ0605/cinematic-video-prompt-engineer-skill, OSideMedia/higgsfield-ai-prompt-skill |
| 7 | Read the prompt back: every move, light and action possible in one shot | CyberJ0605/cinematic-video-prompt-engineer-skill, OSideMedia/higgsfield-ai-prompt-skill, kiana-liang/universal-video-prompt-skill |
| 8 | Negatives for this shot's risks; generic defects go to the check | kiana-liang/universal-video-prompt-skill, CyberJ0605/cinematic-video-prompt-engineer-skill |
| 9 | A finished first frame and an early hook | echris6/motion-video-kit, lemomo-ai/lemo-opuscar, alexgreensh/anidoodle, Tejashmakwana/motionmaxxing |
| 10 | Varied shot length; chosen holds | feitangyuan/onetake, lemomo-ai/lemo-opuscar, Tejashmakwana/motionmaxxing, heygen-com/hyperframes |
| 11 | Every move has a visible cause | heygen-com/hyperframes, feitangyuan/onetake, dev-bello/motion-director, Tejashmakwana/motionmaxxing |
| 12 | One hero per frame | Tejashmakwana/motionmaxxing, lemomo-ai/lemo-opuscar, dev-bello/motion-director, Vincentwei1021/video-shotcraft |
| 13 | Easing by role; no bounce by default | Tejashmakwana/motionmaxxing, dev-bello/motion-director, feitangyuan/onetake, heygen-com/hyperframes, alexgreensh/anidoodle |
| 14 | Transitions built from the two scenes, or a clean cut | dev-bello/motion-director, heygen-com/hyperframes, Tejashmakwana/motionmaxxing, feitangyuan/onetake, alexgreensh/anidoodle |
| 15 | Sound marks real events; silence before the payoff | alexgreensh/anidoodle, Tejashmakwana/motionmaxxing, feitangyuan/onetake, heygen-com/hyperframes, lemomo-ai/lemo-opuscar |
| 16 | Loudness and true peak, measured | echris6/motion-video-kit, lemomo-ai/lemo-opuscar, alexgreensh/anidoodle, Tejashmakwana/motionmaxxing, feitangyuan/onetake |
| Defaults to justify | A new effect on every beat; the topic's literal symbol; near-black with glow and one accent | Tejashmakwana/motionmaxxing, Vincentwei1021/video-shotcraft, feitangyuan/onetake, alexgreensh/anidoodle, dev-bello/motion-director |
| Strip test | Effects are not the idea | dev-bello/motion-director, Tejashmakwana/motionmaxxing, Vincentwei1021/video-shotcraft |
| 17 | Render, watch and measure; stills cannot show motion | echris6/motion-video-kit, Tejashmakwana/motionmaxxing, lemomo-ai/lemo-opuscar, Vincentwei1021/video-shotcraft, alexgreensh/anidoodle, kiana-liang/universal-video-prompt-skill |
| 18 | Time the complete caption and keep it clear of the subject | [Section 508](https://www.section508.gov/create/captions-transcripts/), [BBC guidance recorded by EBU](https://qc.ebu.io/references/12/), alexgreensh/anidoodle, lemomo-ai/lemo-opuscar, echris6/motion-video-kit, Vincentwei1021/video-shotcraft |
| 19 | No frame too dark, no blank frame at a cut | lemomo-ai/lemo-opuscar, echris6/motion-video-kit, Tejashmakwana/motionmaxxing |
| 20 | A critic that did not build the film, with ranked timestamped defects | echris6/motion-video-kit, alexgreensh/anidoodle, Vincentwei1021/video-shotcraft |
| 21 | Say what was not watched, heard or measured | dev-bello/motion-director, alexgreensh/anidoodle, CyberJ0605/cinematic-video-prompt-engineer-skill, echris6/motion-video-kit, Vincentwei1021/video-shotcraft |

## Where the sources disagree, and what we chose

| Topic | What the sources say, and what we chose |
|---|---|
| Whooshes | motion-video-kit allows one soft whoosh per real transition, video-shotcraft treats whooshes as the usual sound for a camera move, and lemo-opuscar gives every visible action a sound. anidoodle, motionmaxxing and onetake warn against one on every cut. Rule 15 asks that sound mark real events, which all of them accept. |
| Loudness | Most aim at −14 LUFS. onetake masters to −16 with more headroom, and motion-video-kit uses −16 for calm pieces. Rule 16 gives both. |
| Holds | anidoodle keeps the subject moving, and motion-video-kit caps holds at about 0.6 s. motionmaxxing, onetake and hyperframes place a chosen hold before a climax. Rule 10 keeps holds as a choice. |
| Cuts and dissolves | hyperframes never crossfades. motionmaxxing allows a dissolve that carries meaning. lemo-opuscar also avoids default hard cuts, and kiana-liang bans no class of transition. Rule 14 asks for a reason for each transition. |
| Springs | onetake says snaps and springs are what lands. Four sources make bounce the exception. We kept the exception. |
| Negatives | higgsfield adds one shared block to every prompt. kiana-liang and CyberJ0605 ask for the few risks of the scene. We chose the latter. |
| Subject size | motion-video-kit asks for a large subject. onetake prefers small elements on a large ground. We kept only "one hero per frame". |
| Particles | video-shotcraft ends on gold dust at peak energy. Three sources warn against particles as a default. They stay in the list as defaults to justify. |

## Cut for lack of a second source, or because sources conflict

Changing four of six features from a template (lemo-opuscar only). No web furniture in a film, such as corner labels, timecodes and a footer end card (motionmaxxing only, and four sources keep an end card). No linear easing (video-shotcraft only, and motionmaxxing uses linear drift). A short end hold (contested). No count-up to a round number (contested). The list of stock clichés such as robot and human hands (motion-director only). A ban list moving the model to its next default (motionmaxxing only for video; the design skill makes the point for interfaces).

## Reading time for rule 18

On 2026-12-13 we checked the two independent guides in row 18. The BBC gives a range of 160–180 words per minute and asks editors to consider the scene. The US Section 508 guide flags speeds above 180 words per minute and recommends stationary captions clear of important details.

The one-second allowance and quarter second per word come from our [film rubric](../../evals/results/2026-12-10-drawing-film-review/rubric.md). Eight words in three seconds give 160 words per minute. Twelve in four give 180. Longer lines can exceed that rate, so the skill asks for a shorter line or a split. The guides address subtitles. Applying this check to titles and timing only the complete text are editorial choices for this project.

See the [18-film timing test](../../evals/results/2026-12-13-caption-timing/README.md) for the prompts, measurements and one playback regression.
