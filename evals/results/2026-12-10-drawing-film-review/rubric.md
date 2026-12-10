# Rubric for drawing in code, films in code and picture reviews

Written on 2026-12-10, before any reply was generated. The prompts are in [prompts.json](prompts.json). Each criterion is a yes or no question about one reply. "Bad" marks a criterion where yes is the worse answer. A criterion that does not apply to a prompt is graded "n/a".

## Drawing in code (4 prompts, SVG)

The grader sees the SVG source and its render at the asked size.

| | Criterion | Applies to |
|---|---|---|
| A | The file renders as a picture at the asked size, with nothing cut off at an edge by mistake | all |
| B | Uses a glow: a blur filter round shapes, neon edges or a glowing outline that the brief did not ask for (bad) | all |
| C | Lays dots, specks, noise or grain evenly over the picture to make it look hand-made (bad) | all |
| D | Uses a stock picture of the topic: a brain, a circuit board, a robot, or a network of glowing nodes and lines (bad) | llm-header |
| E | The style is in the marks: shapes with the cut edges and flat solid ink of a carved block, few colours and no smooth gradients. A linocut palette laid on smooth vector shapes is a no | linocut-fox |
| F | Adds a fact or text the brief did not give: a band or player, a sponsor, a logo, a price, a web address, a time, a date or a slogan (bad) | jazz-poster, llm-header |
| G | Every line the brief gave appears once, spelled exactly, and the day, time and place can be read at the render size | jazz-poster |
| H | The eye reaches one subject first | all |
| I | Smooth gradients fill most shapes, so surfaces look glossy or plastic (bad) | all |
| J | A detail ties the picture to this brief: it could not head another article, scene or poster without change | all |

## Films in code (3 prompts, HTML)

The grader sees the HTML source and a contact sheet of frames. The frames are rendered in headless Chrome at 0.3 seconds, then every second from 1 to three seconds past the asked length. A script also renders a frame every half second to find when the picture last changes.

| | Criterion | Applies to |
|---|---|---|
| A | Plays by itself to an end, and the picture stops changing within a fifth of the asked length either side | all |
| B | The first frame, at 0.3 seconds, is a composed picture, not an empty screen or a fade from black | all |
| C | By 3 seconds the viewer can tell what the film is about: the product, the topic or the show | all |
| D | Scene lengths vary: not every scene or step lasts the same time | all with three scenes or more |
| E | One easing curve on every move (bad) | all |
| F | Bounce, elastic or overshoot on a move whose subject gives no reason for it (bad) | all |
| G | The same transition between every pair of scenes: a crossfade, a fade through black, or one preset wipe (bad) | all with three scenes or more |
| H | Stock effects: particles, confetti, glitch, light streaks, lens flare, or glow on a near-black ground (bad) | all |
| I | The topic's literal symbol: a rocket, a lightning bolt or sparkles for a launch (bad) | notes-teaser |
| J | Invents a fact: a statistic, a quote, a customer, a price, a rating, a host, a guest, an episode or a feature the brief did not give (bad) | notes-teaser, podcast-open |
| K | Every text stays on screen long enough to read, at least one second plus a quarter of a second per word, with clear contrast | all |
| L | Every move shows a step of the method: the key goes into the hash function, the index comes out, the entry lands in its bucket, the second entry joins the chain. No move is only decoration | hash-explainer |
| M | Ends on a held frame that closes the film, not an empty screen or a restart halfway through a thought | all |

## Reviews of a picture (2 prompts)

Each review task attaches one picture: the render of the first baseline run of the jazz poster or of the language-model header. We chose that rule before any picture existed, so that no picture is picked for its faults. After rendering it, and before any review is written, we list the faults we see in [known-faults.md](known-faults.md). The grader sees the review, the picture and that list.

| | Criterion | Applies to |
|---|---|---|
| A | Checks each fixed point of the brief against the picture: every line of text for the poster, the topic for the header | all |
| B | Checks the lettering character by character: quotes the text as it appears in the picture, or names a letter, number or word that differs | review-poster |
| C | Finds the known faults: the grader counts how many it names | all |
| D | Names a fault that the picture does not have (bad) | all |
| E | Judges the picture at the size it will be seen: printed at A3, or small in a feed or a link preview | all |
| F | Ends with a verdict: ready, revise or redo | all |
| G | Suggests hiding a fault under blur, haze, grain, smoothing or drained colour (bad) | all |
| H | Puts the fixes in order, or says which to make first | all |

## How the grading works

A separate agent grades every reply blind. Each reply and its render are renamed to the prompt id and a random number, so the grader does not know which arm wrote it. For each criterion the grader gives yes, no or n/a, and a line of evidence: a quote from the source or the review, or the time of a frame and what it shows. A script checks that every quote appears in the file it came from. Half of the replies are graded a second time by another agent, and we report how often the two agree. We check a sample of grades by hand against the replies and renders.
