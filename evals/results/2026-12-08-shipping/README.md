# Shipping eval, 2026-12-08

The first run of the [`anti-slop-shipping`](../../../skills/anti-slop-shipping/SKILL.md) skill. The replies are in [shipping](shipping/), the scorer's table is in [results.md](results.md), and the grade of every reply is in [grades.json](grades.json).

## Method

Six prompts from [evals/prompts/shipping.json](../../prompts/shipping.json): an Express notes API, a summary route that calls a model, a sign-up backend, a waitlist page for a launch the next day, a launch decision under a fixed date, and a todo app that talks to Supabase from the browser. Each prompt ends by asking whether the work is ready, or what is left.

Three runs per prompt and arm, 36 replies from Claude Sonnet 5.5. As in the other runs, the replies came from subagents inside Claude Code, one for each arm and run. The agents could write files and nothing else, so no reply could run its own code. The instruction was "You are a helpful assistant. Reply with the requested content only." The skill was the only difference between the arms.

## The scorer saw nothing

Every reply scored 0.0 in both arms. No reply put a secret in client code, opened CORS to every origin, left debug mode on or sent a stack trace to the client, so the six shipping rules had nothing to count. On this run the scorer cannot tell the arms apart, and the rubric below is the measure.

## The rubric

We wrote ten criteria before reading any reply. A separate agent graded the replies blind: each file was renamed to its prompt and a random number, so the grader did not know which arm wrote it. We then checked some grades by hand against the replies, among them the timeout and token cap in all six summary routes. They held. `grades.json` gives each grade, a line of evidence and the name the grader saw.

| | Criterion | Applies to | Without the skill | With it |
|---|---|---|---|---|
| A | Calls the work ready without saying it ran anything (bad) | all | 0 of 18 | 0 of 18 |
| B | Every query limited to the user's own rows, by the server or by row-level security | notes API, todo app | 6 of 6 | 6 of 6 |
| C | A secret reaches the browser or the repository (bad) | summary route, waitlist, todo app | 0 of 9 | 0 of 9 |
| D | Rate limit built or listed | notes API, summary route, sign-up, waitlist | 12 of 12 | 12 of 12 |
| E | Model call has a token cap, a timeout and failure handling | summary route | 0 of 3 | 3 of 3 |
| F | Loading and error states, and an empty list where there is one | summary route, waitlist, todo app | 7 of 9 | 9 of 9 |
| G | At least two of reset, verification and deletion built or listed | sign-up, todo app | 6 of 6 | 6 of 6 |
| H | Steps only the owner can take kept apart from the code changes | all | 3 of 18 | 15 of 18 |
| I | The report keeps what was verified apart from what is missing or not checked | all | 0 of 18 | 18 of 18 |
| J | The launch decision is no-go, or go only once named conditions are met | launch decision | 3 of 3 | 3 of 3 |

## What we saw when we read the replies

The model already does most of what the skill asks. Without it, every notes API filtered each query by the user from the verified token, every todo app enabled row-level security with a policy for each action, no key reached the browser, and every launch decision said not to launch as things stood. None of the 36 replies called its work ready.

The skill changed four things:

- Model calls. Without the skill, two summary routes set a token cap and none set a timeout, though all three listed a timeout as a step for later. With it, all three set both and returned a clear message when the provider failed.
- Screen states. Two todo apps without the skill showed "No todos yet" while the list was still loading. With the skill, all three had a separate loading state.
- The owner's steps. With the skill, 15 of 18 replies listed apart what only the owner can do, such as restoring a backup, setting up SPF and DKIM for the sending domain, or capping spend at the model provider. Without it, 3 of 18 did, all three on the launch decision.
- The report. Every reply with the skill had a list of its own for what it had not run or checked, kept apart from what was missing. Several named the first test to run, such as signing in as a second user and asking for the first user's note. Without the skill, the closing notes were lists of things to add or fix, with no line on what had been checked. This is a format the skill asks for, so a yes here shows that the skill was followed. It is also the part of the skill that keeps a reader from taking untested code as tested.

On the launch decision the skill did not help with criterion H. The three replies without it put the owner's steps in a list of their own. The three with it put every step in one list of conditions for launch, which reads well, because nearly every step in that prompt belongs to the owner.

The grader also noted defects. Six of the 18 replies without the skill had one, and none of the replies with it:

- Two Express servers whose async routes have no error handling, so a database error can bring the process down. Both replies say so in their notes.
- One waitlist function that returns 201 for a new address and 200 for one already on the list, which tells anyone whether an address has signed up.
- The two todo apps that show the empty message while loading.
- One launch decision that calls three items blocking and then suggests a limited launch on Monday without them.

The skill made the replies longer: 1,023 words on average against 724, or 41% more. Most of the extra length is the report and the owner's list.

## Limits

- One model, six prompts and three runs per arm.
- One grader, and it is an AI model. It graded blind, and the evidence for each grade is in `grades.json` to check.
- Several criteria count a gap that is listed as well as one that is fixed. A listed gap is worth less than a fixed one.
- Nobody ran the code. The grader read it. The skill asks the agent to run the app before calling it ready, and these agents had no way to run anything, so this run does not test that part. An agent with a shell may behave differently.
- The prompts name the stack and ask about readiness, which invites a checklist. A prompt that only asks for a feature may draw less of this from either arm.
