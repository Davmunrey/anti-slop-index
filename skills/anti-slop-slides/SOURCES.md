# Sources for anti-slop-slides

The skill is written in our own words. These are the projects whose ideas it draws on, read on 2026-12-07. Second sources for lines that had one were read on 2026-12-08 and are listed in [research/second-sources.md](../../research/second-sources.md). The full notes are in [research/other-media.md](../../research/other-media.md), section B.

| Rules | Idea | Sources |
|---|---|---|
| 1 | Speaker-led or read-alone, decided first | zarazhangrui/frontend-slides, anthropics/skills (pptx) |
| 2, 20 | One claim per slide; the titles alone tell the story | skthewimp/karthik-data-visualization-skill, Gabberflast/academic-pptx-skill, carnot-tech/jinba-consulting-pptx-skill |
| 3 | Work from the material; never invent | LearnPrompt/humanize-ppt, tw93/Kami |
| 4 | Split the slide, never shrink the text | zarazhangrui/frontend-slides, eduardo-de-bastiani/slideshow-skill |
| 5 | Plain message titles, no slogans | Gabberflast/academic-pptx-skill, skthewimp/karthik-data-visualization-skill, carnot-tech/jinba-consulting-pptx-skill |
| 6, 7, 19 | Content chooses the layout; one dominant element; review the thumbnails | eduardo-de-bastiani/slideshow-skill, anthropics/skills (pptx) |
| 8 | One exhibit on a chart slide | Gabberflast/academic-pptx-skill, skthewimp/karthik-data-visualization-skill, eduardo-de-bastiani/slideshow-skill |
| 9 | Bullets only for parallel items; bullets under a label are a document page | skthewimp/karthik-data-visualization-skill, anthropics/skills (pptx), Gabberflast/academic-pptx-skill |
| 10 | Shape and colour need a meaning | carnot-tech/jinba-consulting-pptx-skill, skthewimp/karthik-data-visualization-skill |
| 11, 13 | No interface furniture, no workflow residue | carnot-tech/jinba-consulting-pptx-skill, op7418/guizang-ppt-skill, tw93/Kami |
| 12 | No emoji icons or icon rows | carnot-tech/jinba-consulting-pptx-skill, felipebasurto/unslop-ui |
| 14 | Fonts and colours from the brief; with none, the tool's plain theme | eduardo-de-bastiani/slideshow-skill, skthewimp/karthik-data-visualization-skill, anthropics/skills (pptx) |
| 15, 16 | A look fitted to the occasion | zarazhangrui/frontend-slides, skthewimp/karthik-data-visualization-skill, op7418/guizang-ppt-skill |
| 17 | Editable text, never a flat image | LearnPrompt/humanize-ppt, zarazhangrui/frontend-slides |
| 18, 21 | Render and inspect; cap the repair rounds | anthropics/skills (pptx), LearnPrompt/humanize-ppt, op7418/guizang-ppt-skill |
| 22 | Change only what was asked | eduardo-de-bastiani/slideshow-skill, tw93/Kami |

## Where the sources disagree, and what we chose

| Topic | What the sources say, and what we chose |
|---|---|
| Fonts | One skill bans system fonts, one requires them so the file works offline, one prefers Aptos or Arial, and one says never default to Aptos. Rule 14 keeps what they share, two families at most. With no brand or template in the brief it keeps the tool's plain theme, close to slideshow-skill, which keeps system fonts so a deck works offline. |
| Icons | The pptx skill wants a visual on every slide and suggests icons in coloured circles. karthik bans icons and ornament, and two other sources list icon rows as a tell. Rule 12 asks for visuals that carry information. |
| Titles | Academic and consulting sources want full-sentence action titles. karthik rejects crafted aphorisms and allows a plain label or a question. Rule 5 asks for the message in plain words. |
| Whitespace | One consulting linter requires the body to be mostly full. Others want generous space. Rule 7 states the shared point. |
| Atmosphere | frontend-slides encourages layered backgrounds. Business-oriented sources want white. Rule 15 leaves it to the occasion. |
| Bullets | karthik wants a slide body in bullets or one short line, never prose. academic-pptx caps body text and treats bullets as cues. Rule 9 keeps bullets for parallel items and sends the rest to a document. |
| Editable files | Kami delivers a PDF by default and an editable PPTX on request. humanize-ppt fails a slide that is one flat image. Rule 17 asks for editable text. |

## Evidence worth knowing

- frontend-slides notes that once the usual fonts are banned, models converge on a new one. Our [eval run of 2026-12-08](../../evals/results/2026-12-08-sonnet-3runs/README.md) saw the same: asked to choose on purpose, the model named Georgia in 10 of 12 decks and used a rust accent in 8. A [rerun](../../evals/results/2026-12-08-skill-rerun/README.md) with rule 14 asking for a reason tied to the deck moved the titles to Helvetica Neue in 7 decks and kept the rust accent in 7, A [second attempt](../../evals/results/2026-12-08-slides-plain/README.md) took the look from the brief and kept the plain theme when the brief gave none: no deck used the rust accent or a chosen title font, and the change was adopted. genjutsu and motionmaxxing make the same point in other areas: a named replacement, or a house style, becomes the next default.
- Only one source ships a tested linter for decks (jinba), and its licence forbids commercial use. We restated ideas and reused no text or code.
- tw93/Kami has eval cases with score gates for documents and decks. The other sources offer examples or render checks.
- None of the sources measures whether an audience follows the deck better. The rules are practice from people who build decks.
