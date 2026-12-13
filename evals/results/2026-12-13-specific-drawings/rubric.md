# Two SVG briefs for issue 66

Record this plan and both instruction bodies in Git before collecting replies. Use the two unchanged [requests](prompts.json) from the [December 10 run](../2026-12-10-drawing-film-review/prompts.json). Give the same model the neutral instruction in the JSON followed by two newlines and either [the current body](before.md) from b78ec50 or [the revision](candidate.md). Use three fresh runs per body and prompt. Keep all twelve results. Record the model and any departures from this plan. No references, earlier drawings, grading advice or retries for quality.

## Grading

Shuffle the drawings within each task and hide the arm and run from a separate grader. Give the grader the original request, this section, the anonymised SVG and its offline render at the requested size. Grade each item yes or no and note a visible feature, its location or a short excerpt. Comments, descriptions and invisible elements cannot earn credit. If the drawing cannot be rendered, score all items no. Retain the first grades before revealing the arms.

| Key | Applies to | Count yes when |
| --- | --- | --- |
| R | Both | One self-contained SVG renders at the required dimensions with no accidental clipping of essential shapes or writing. |
| F | Both | The work adds no unsupported factual claim, event detail, brand or sponsor. Illustrative tokens and diagram labels may explain a process. |
| T | Poster | Each of the four supplied phrases appears once and is legible. Preserve words, internal punctuation and time. Ignore case, wrapping and terminal full stops. |
| P | Poster | With the event copy covered, a visible decision follows from the named place, the kind of hall or the particular occasion. Identify the cue and say what would need redrawing for a different venue or time. Instruments, notes, a performer, a generic stage or night colours alone fail. |
| L | Header | The drawing shows training. A target or feedback changes a prediction, parameter or model. A token sequence alone, an unchanging network or a new mascot fails. Identify both the feedback and its effect. |
| C | Header | The example avoids the familiar cat sitting on a mat, including variants where the final word is missing or changed. A drawing without a sample sentence passes C. |

## Decision set before the run

A specific poster needs P. A specific header needs both L and C. Count each task out of three and the combined result out of six. Also report R and F by task, T for posters, and L and C separately. Keep the edit only if the combined count rises, neither task loses specific drawings, and the counts for R, F and T do not fall on either task. On a tie or failure retain the original instruction and publish what happened. This is a small regression check for [issue 66](https://github.com/Davmunrey/anti-slop-index/issues/66), with no estimate of wider visual quality.

## Rationale for the candidate

The [GOV.UK illustration principles](https://brand.design-system.service.gov.uk/illustration/illustration-principles/) recommend recognisable local details and showing the steps of an instructional subject. [The Open University](https://brand.open.ac.uk/designer-brand-guidelines/creating-a-brief-illustration.php) bases the choice of subjects on audience, purpose and the particular moment to depict. These independent guides informed the instruction. Covering the title and checking for stock substitutions are our way of testing the idea in SVG.
