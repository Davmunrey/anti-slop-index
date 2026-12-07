# Sources for anti-slop-design

The skill is written in our own words. These are the projects whose ideas it draws on, read on 2026-12-07. The full notes, with how many of the 19 rule sources list each pattern, are in [research/design.md](../../research/design.md).

| Rules | Idea | Sources |
|---|---|---|
| 1 | Decide the depth, and say when nothing needs fixing | heydamir/unslop, erkamyaman/unslop-anything, felipebasurto/unslop-ui, yetone/kill-ai-slop, funboy322/avoid-ai-design |
| 2 | Inherit what exists and record decisions | pbakaus/impeccable, Nutlope/hallmark, Leonxlnx/taste-skill, miqdadbadjuber/anti-slop |
| 3 | Real material, never invented proof | Nutlope/hallmark, Leonxlnx/taste-skill, felipebasurto/unslop-ui, erkamyaman/unslop-anything, alchaincyf/huashu-design |
| 4 | Ambition follows the surface | pbakaus/impeccable, anthropics/skills (frontend-design), funboy322/avoid-ai-design, kosta4a/tactile-design |
| 5 | A written direction drawn from the subject | anthropics/skills (frontend-design), pbakaus/impeccable, heydamir/unslop, funboy322/avoid-ai-design, Nutlope/hallmark |
| 6 | Test the direction against defaults and your own history | pbakaus/impeccable, anthropics/skills (frontend-design), Leonxlnx/taste-skill, Nutlope/hallmark, alchaincyf/huashu-design |
| 7 | Copy before layout | Leonxlnx/taste-skill, anthropics/skills (frontend-design), felipebasurto/unslop-ui |
| 8 | First screen first | Nutlope/hallmark, anthropics/skills (frontend-design), pbakaus/impeccable |
| 9 | Verify by rendering | Leonxlnx/taste-skill, pbakaus/impeccable, Nutlope/hallmark, erkamyaman/unslop-anything, bitjaru/styleseed |
| 10 | Look, then scan, then triage | yetone/kill-ai-slop, erkamyaman/unslop-anything, pbakaus/impeccable, Nutlope/hallmark |
| 11 | A reviewer with fresh context, reporting defects | pbakaus/impeccable, Nutlope/hallmark, oil-oil/oil-ui, heygen-com/hyperframes |
| 12 to 14 | Type, colour and spacing | pbakaus/impeccable, Nutlope/hallmark, heydamir/unslop, kosta4a/tactile-design |
| 15 | The motion gate | emilkowalski/skills, kylezantos/design-motion-principles, kosta4a/tactile-design |
| Defaults to justify | The catalogue of common looks | febbhav/signs-of-ai-design, funboy322/avoid-ai-design, yetone/kill-ai-slop, pbakaus/impeccable, Leonxlnx/taste-skill, miqdadbadjuber/anti-slop |
| Quick tests | Swap the name, squint, real state, remove one | heydamir/unslop, funboy322/avoid-ai-design, felipebasurto/unslop-ui, anthropics/skills (frontend-design) |

## Where the sources disagree, and what we chose

| Topic | What the sources say, and what we chose |
|---|---|
| Ban or justify | impeccable, kill-ai-slop and diagram-style linters ship fixed ban lists. huashu-design, hyperframes and oil-ui argue that a ban moves the model to its next default. The list here is phrased as defaults to justify, and it follows the process. |
| Fonts | Several skills ban Inter and name replacements. The replacements then appear everywhere. We kept "choose, and be able to say why". |
| Dark or light | Skills prescribe both. The shared point is that the product category should not decide it. |
| Scores | oil-ui scores a design out of ten with caps. hyperframes forbids scores and asks for ranked defect notes. Rule 11 asks for defects, because a score invites a pass. |
| Motion | Marketing-oriented skills add motion and Emil Kowalski's rules remove most of it. Rule 15 follows the removal side and keeps one authored moment for marketing pages. |

## Evidence worth knowing

- Nutlope/hallmark publishes an eval in which the same briefs ran with only its floor of prohibitions and with its full process. The floor alone left many more linter failures (96 against 11 for one model). The measure is its own linter.
- bitjaru/styleseed reports that raw rules alone lowered one agent's score, and that a render, score and revise loop raised both agents'. We did not read its raw data.
- dani-z/frontend-design-skill-benchmark shows a skill passing its own assertions while its outputs converge on two new looks: warm paper with a display serif, and dark with an acid accent. That is the origin of the "escape looks" item.
- erkamyaman/unslop-anything analysed app-store reviews and found that people leave over crashes, paywalls and login far more often than over visual style. Fix function first.
- No source shows that readers reliably identify a generated interface from a single sign. Use the list on your own output. It is not a way to judge other people's sites.
