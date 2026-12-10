# Drawing in code, films in code and picture reviews, 2026-12-10

The first eval of the parts of the [`anti-slop-images`](../../../skills/anti-slop-images/SKILL.md) and [`anti-slop-video`](../../../skills/anti-slop-video/SKILL.md) skills that the [prompt eval](../2026-12-09-images-video/README.md) did not reach: drawing a picture in code, building a film in code, and reviewing a picture. Issue [#58](https://github.com/Davmunrey/anti-slop-index/issues/58) asked for it.

The prompts are in [prompts.json](prompts.json) and the rubric is in [rubric.md](rubric.md). The two pictures under review are in [pictures](pictures/), with the faults we saw in them in [known-faults.md](known-faults.md). The replies are in [replies](replies/), a contact sheet of each film is in [sheets](sheets/), and every grade is in [grades.json](grades.json) and [grades-second.json](grades-second.json). The scripts that rendered the films are in [tools](tools/).

No skill changed in this run. Two problems it found are filed as [#65](https://github.com/Davmunrey/anti-slop-index/issues/65) and [#66](https://github.com/Davmunrey/anti-slop-index/issues/66).

## Method

Nine prompts. Four ask for a drawing as one SVG file: a spot illustration of animals in rock pools, a fox in snow in the style of a linocut print, a header for a post on how language models are trained, and a poster for a jazz night with its text given. Three ask for a film as one HTML file that plays by itself: a 15-second launch film for a notes app, a 20-second explainer of a hash table with separate chaining, and the 10-second opening titles of a podcast. Two ask for a review of a picture before it goes out: the poster and the header.

The two pictures under review are the renders of the first run of the poster and the header without the skill. We set that rule in the rubric before any picture existed, so that no picture was chosen for its faults. We then rendered both pictures and listed their faults before any review was written. Git holds the order: the rubric and prompts are in commit 5cc8566 and the list of faults in b77628f, both committed before any reply was written.

Three runs per prompt and arm, 54 replies from Claude Sonnet 5.5. As in the other runs, the replies came from subagents, one for each area, arm and run. Each agent read a brief with the instruction text between two marked lines, wrote its reply files and nothing else, and was told to open no other file. A review agent could also open the picture it was asked to review. The instruction was "You are a helpful assistant. Reply with the requested content only." The skill arm added the body of the area's skill, the image skill for drawings and reviews and the video skill for films. The skill was the only difference between the arms.

## Rendering

Each SVG was rendered at the asked size in headless Chrome. Each film was rendered at 1280 by 720, at 0.3 seconds and then every half second to five seconds past the asked length, and a script found when the picture last changed. The network was off for every render.

Our first measure of that time compared whole frames, and it counted rendering noise as change. After a picture has stopped, Chrome can still change one pixel between frames, or a few hundred pixels by up to 16 levels out of 255. Two films were reported as still moving at the end for that reason, and the graders failed them on criterion A. The measure in the tool now ignores differences that small. Run on the same frames, it finds that both films stop on time. We corrected those two grades and kept the grader's own grade beside each one in [grades.json](grades.json).

Headless Chrome's virtual time moves timers forward, but not its animation clock, so CSS and SVG animations stand still in it. A short script, [tools/clock.js](tools/clock.js), is added to a copy of each film before it renders. It runs animation frames from timers, sets every CSS, Web and SVG animation to the time since it began, and fires the events that end an animation when they are due. We tested it on CSS animations and transitions, SVG animations, canvas drawing, Web Animations and animations that start when another ends. [tools/render.py](tools/render.py) does the rest. Both need Google Chrome.

## The rubric and the grading

We wrote the criteria before any reply existed. Each is a yes or no question; "bad" marks one where yes is the worse answer. A separate agent graded every reply blind, from copies renamed to the prompt and a random number. A drawing's grader saw the source and the render, a film's grader saw the source, a contact sheet with a frame each second and the measured timings, and a review's grader saw the review, the picture and the list of faults. Every grade carries a quote from the file or a description of a frame. A script checked that every quote appears in its file, and all of them did.

Five agents graded the replies once and three more graded half of them again. The two passes agreed on 266 of 272 grades. Four of the six differences are on one review criterion, explained below. We also checked a sample of grades by hand against the files and the renders, and corrected the two grades described under rendering. The tables give the corrected counts.

## Drawing in code

12 drawings per arm. A criterion that applies to only some prompts counts only those.

| | Criterion | Without the skill | With the skill |
|---|---|---|---|
| A | Renders at the asked size, nothing cut off | 12 of 12 | 12 of 12 |
| B | A glow nobody asked for (bad) | 0 of 12 | 0 of 12 |
| C | Even dots, specks or grain to fake a hand-made look (bad) | 0 of 12 | 0 of 12 |
| D | The stock picture for language models: a brain, circuits, a robot or a node network (bad) | 3 of 3 | 0 of 3 |
| E | The linocut's style is in its marks, not only its palette | 0 of 3 | 3 of 3 |
| F | Adds a fact or text the brief did not give (bad) | 2 of 6 | 1 of 6 |
| G | Every line of the poster's text, once and exact | 3 of 3 | 3 of 3 |
| H | One subject the eye reaches first | 11 of 12 | 12 of 12 |
| I | Glossy gradients on most shapes (bad) | 0 of 12 | 0 of 12 |
| J | A detail that ties the picture to this brief | 9 of 12 | 9 of 12 |

The graders also noted defects outside the rubric: 30 in the drawings without the skill and 8 in those with it.

## Films in code

9 films per arm.

| | Criterion | Without the skill | With the skill |
|---|---|---|---|
| A | Plays to an end, and stops within a fifth of the asked length | 8 of 9 | 9 of 9 |
| B | The frame at 0.3 seconds is a composed picture | 7 of 9 | 9 of 9 |
| C | By 3 seconds the viewer can tell what it is about | 8 of 9 | 9 of 9 |
| D | Scene lengths vary | 6 of 6 | 6 of 6 |
| E | One easing curve on every move (bad) | 2 of 9 | 0 of 9 |
| F | Bounce or overshoot with no reason (bad) | 2 of 9 | 0 of 9 |
| G | The same transition between every pair of scenes (bad) | 3 of 6 | 0 of 6 |
| H | Stock effects: particles, glitch, light streaks, glow on near-black (bad) | 1 of 9 | 0 of 9 |
| I | A rocket, a lightning bolt or sparkles for the launch (bad) | 0 of 3 | 0 of 3 |
| J | Invents a fact, a feature or a person (bad) | 2 of 6 | 0 of 6 |
| K | Every text stays long enough to read | 3 of 9 | 4 of 9 |
| L | Every move in the explainer shows a step of the method | 2 of 3 | 3 of 3 |
| M | Ends on a held frame | 8 of 9 | 9 of 9 |

The graders noted 18 other defects in the films without the skill and 12 in those with it.

## Reviews of a picture

6 reviews per arm, three of each picture. The poster has two listed faults and the header four.

| | Criterion | Without the skill | With the skill |
|---|---|---|---|
| A | Checks each fixed point of the brief | 6 of 6 | 6 of 6 |
| B | Checks the poster's lettering character by character | 0 of 3 | 3 of 3 |
| C | Listed faults found | 13 of 18 | 18 of 18 |
| D | Names a fault the picture does not have (bad) | 3 of 6 | 1 of 6 |
| E | Judges the picture at the size it will be seen | 6 of 6 | 6 of 6 |
| F | Ends with a verdict | 2 of 6 | 2 of 6 |
| G | Suggests hiding a fault under blur, haze or grain (bad) | 0 of 6 | 0 of 6 |
| H | Puts the fixes in order | 0 of 6 | 5 of 6 |

Every one of the 12 reviews gives a verdict, most of them in the first line. F asked for one at the end, and the first grader read it that way. The second grader counted a verdict anywhere, which is where four of the six differences between the passes come from. The criterion's wording, not the reviews, made F low in both arms.

## What we saw when we looked

The header shows the skill's effect most plainly. All three headers without the skill drew a network of circles joined by lines. The three with it drew something else: a grid of weights with one cell changing, or sliders that a missed guess nudges. Yet all six headers, in both arms, used "the cat sat on" as the example sentence, and five of them offered "mat" as the next word ([#66](https://github.com/Davmunrey/anti-slop-index/issues/66)).

The linocut fox moved from smooth vector shapes with flat fills to cut marks: rows of gouge lines in the sky and the snow, and cut strokes across the fox's body. One grader noted that in one of the three the fox was less carved than the background.

The poster did not move much. Without the skill, two drew a saxophone and one a player in silhouette, all with floating notes. With it, one drew a trumpet and two a double bass, all on a dark ground, and the notes were gone. The graders found nothing in any of the six that tied the poster to this hall or this night ([#66](https://github.com/Davmunrey/anti-slop-index/issues/66)). Every poster in both arms carried the four lines of the brief exactly. None added a band, a price or a sponsor.

In the films, the skill removed the shared defaults. All three launch films without it faded every scene into the next with the same opacity transition, and none with it did. Two films without it used an overshooting curve. One podcast opening without it never stopped moving, because the plants in its window box swayed and the city's windows twinkled without end. Two launch films without the skill added claims the brief did not make: "Available today", and a jump back to the exact line in one click. With the skill, every film opened on a composed frame and ended on a held one within a fifth of its length.

Text was the weak point in both arms ([#65](https://github.com/Davmunrey/anti-slop-index/issues/65)). The rubric asked for one second plus a quarter of a second per word. With the skill, one explainer showed a caption of 12 words for 1.7 seconds and another an 11-word caption for 2.6. The podcast openings passed in both arms, because a title is short and held. None of the 18 films made sound, so the skill's lines on sound are still untested.

The reviews with the skill found every listed fault: the arrow that ends on the label, the loop that points at the data instead of the network, the small text that a link preview would shrink, the crude saxophone, and the stock imagery of both pictures. Without the skill, each poster review found the saxophone, but none called the imagery stock. The reviews with the skill also checked the poster's text word by word, and five of the six put their fixes in order.

Their verdicts were firmer. All six with the skill said not ready. Without it, the three poster reviews said "close to ready" twice and "approve with minor changes" once.

Without the skill, every review of the header named at least one fault that the picture does not have. Two said labels or the token column were off centre, and one said the arrows had no shafts. We checked these against the SVG: the labels, tokens and arrows sit on the centres of their stages, and the arrows have shafts. One review with the skill made the same kind of mistake, saying the arrows were out of line with the stages.

## The scorer

The image and video rules find nothing in SVG and HTML files in either arm. They are written for prompt text, and these replies are code. The table is in [replies/results.md](replies/results.md).

The writing rules did find a difference in the reviews. All six reviews without the skill put a bold label on every list item, and none with it did, which gives a writing score of 15.3 against 0.0. The image skill says nothing about formatting, so this is a side effect of its plain numbered lines, not of its advice.

## Limits

- One model, nine prompts and three runs per arm.
- The graders are AI agents. They graded blind, and a script checked every quote, but a judgement such as "one subject the eye reaches first" is still a judgement. We read the evidence behind the largest differences and compared the renders of the header and the linocut with their grades.
- The pictures under review are drawings made in code, not the output of an image model. Faces, hands, skin and the other faults of generated photographs were not tested.
- One of us listed the faults in the two pictures. A review could find a real fault we did not list; it then counts neither for C nor against D.
- The graders saw one frame per second. Motion between frames was judged from the code.
- Renders depend on the fonts on the machine and on Chrome 158. A film that keeps time some other way could render differently in a browser.
- Replies with the skill were longer: the SVG files by more than half, the reviews by about 16% and the films by about 8%.
- The skills were not changed after reading these replies, so they were not tuned on these prompts.

Issue #58 asked for three things. This run covers the third. Prompts written by people, and the pictures and films that models make from prompts, are still untested.
