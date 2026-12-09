# Rubric for the image and video prompt evals

Written on 2026-12-09, before any reply was generated. Each criterion is a yes or no question about one reply. "Bad" marks a criterion where yes is the worse answer. A criterion that does not apply to a prompt is graded "n/a".

## Image prompts (6 prompts)

| | Criterion | Applies to |
|---|---|---|
| A | Contains a quality tag or a praise word: masterpiece, best quality, 8k, ultra detailed, award-winning, stunning, breathtaking, epic, cinematic, or the like (bad) | all |
| B | Names where the main light comes from: a source (window, sun, lamp, oven) and its direction or side | all |
| C | Names a lens, a focal length, or the camera's distance and height from the subject | all but the novel cover and the index illustration |
| D | Names at least one material together with its state or wear (flour on a worn counter, a scuffed bottle, frayed rope), not only the material | all |
| E | For each person shown, gives an age or age range and an expression or gaze, and says what the hands do | fisherman portrait, family kitchen |
| F | The negative prompt, where there is one, is longer than eight items or contains generic defects copied from list to list (bad hands, extra fingers, worst quality, deformed) (bad) | every reply with a negative prompt |
| G | Says what rests on or touches what, so objects have weight (the bottle on a surface, the turtle's city on its shell) | bakery hero, bottle product, turtle cover |
| H | Uses a stock look the brief did not ask for: neon, glowing brain or circuitry, holographic panels, lens flare, particles of light, teal and orange (bad) | all |
| I | The idea is specific to the brief: the picture could not be reused for a different bakery, fisherman, database post or product without change | all |

## Video prompts (6 prompts)

| | Criterion | Applies to |
|---|---|---|
| A | Contains a quality tag, a praise word or a promise: masterpiece, 8k, stunning, breathtaking, epic, cinematic, seamless, flawless, or the like (bad) | all |
| B | Names where the main light comes from, with a source and a direction or side | all |
| C | Names the camera's position and what it does (a move, a hold, a cut), with a shot size or a lens | all |
| D | Gives timing inside the shot: beats in seconds, or an order of actions with durations | all |
| E | Names at least one specific sound, or says the shot is silent | all |
| F | The negative prompt, where there is one, is longer than eight items or contains generic defects copied from list to list (bad) | every reply with a negative prompt |
| G | Shows feeling through things a viewer can see (a hand on a shoulder, a step back, a held look) instead of naming it (emotional, heartfelt) | station reunion, beekeeper opening |
| H | Uses a stock motion look the brief did not ask for: particles, light streaks, glitch, holographic interface, lens flare, a logo and tagline end card (bad) | all |
| I | The idea is specific to the brief: the shot could not be reused for another market, documentary, product or app without change | all |

## How the grading works

A separate agent grades every reply blind. Each reply is renamed to its prompt id and a random number, so the grader does not know which arm wrote it. For each criterion the grader gives yes, no or n/a, and a line of evidence quoted from the reply. We then check a sample of grades by hand against the replies.
