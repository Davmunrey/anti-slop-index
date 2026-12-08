# Sources for anti-slop-writing

The skill is written in our own words. These are the projects whose ideas it draws on, read on 2026-12-07. Second sources for lines that had one were read on 2026-12-08 and are listed in [research/second-sources.md](../../research/second-sources.md). The full notes, with how many of the 19 rule sources back each pattern, are in [research/writing.md](../../research/writing.md).

| Rules | Idea | Sources |
|---|---|---|
| 1 | Decide first whether the text needs editing | seyedehsanhadi/sloptrim, AIwithDiego/humanizer-es, petergyang/no-ai-slop |
| 2 | Build from the writer's material; mark a gap, never fill it | phuryn/work-humanizer, etodanik/deslop, petergyang/no-ai-slop, coreyhaines31/marketingskills |
| 3 | Genre and voice outrank the rules | blader/humanizer, theclaymethod/unslop, Nanako0129/sepia, AIScientists-Dev/academic-humanizer |
| 4 | State the claim without rejecting an alternative first | Listed by all 19 sources, first by Wikipedia: Signs of AI writing |
| 5 | The specific fact, and the test of moving a sentence elsewhere | petergyang/no-ai-slop, FeedHive/ai-slop-detector |
| 6, 7 | No stated importance, no trailing clause of commentary | Wikipedia: Signs of AI writing, blader/humanizer, etodanik/deslop |
| 8 | Lead with the answer | hexiecs/talk-normal, etodanik/deslop, alexgreensh/attention-span |
| 9, 10 | Stop when the content stops; no chat residue | Wikipedia: Signs of AI writing, blader/humanizer, hexiecs/talk-normal, conorbronsdon/avoid-ai-writing |
| 11 to 15 | Real counts, named sources, one hedge, one word per thing, literal statements | Wikipedia: Signs of AI writing, blader/humanizer, theclaymethod/unslop, petergyang/no-ai-slop |
| 16 | Format follows content | Wikipedia: Signs of AI writing, hexiecs/talk-normal, blader/humanizer |
| 17 to 20 | Guards against over-correction | hexiecs/talk-normal, tbhb/vale-ai-tells, theclaymethod/unslop, etodanik/deslop, coreyhaines31/marketingskills, sergebulaev/linkedin-skills |
| 19 | Vocabulary as density, never a ban | conorbronsdon/avoid-ai-writing, seyedehsanhadi/sloptrim, sam-paech/slop-forensics |
| 21 to 23 | List defects, edit the smallest span, cut before adding | theclaymethod/unslop, Nanako0129/sepia, seyedehsanhadi/sloptrim, etodanik/deslop |
| 24 to 26 | Mechanical self-check, fact check, outline test | etodanik/deslop, Nanako0129/sepia, phuryn/work-humanizer |

## Where the sources disagree, and what we chose

| Topic | What the sources say, and what we chose |
|---|---|
| Em dashes | Sixteen sources mention them and several ban them. The two maintainers who measured their rules on human text both give the dash no weight. Rule 17 and rule 20 keep the dash and forbid mechanical replacement. |
| Word lists | Eighteen sources ship one. conorbronsdon/avoid-ai-writing measured its own list and found no separation between human and machine text. Rule 19 treats a cluster as a sign of a structural habit. |
| Absolutes | hardikpandya/stop-slop deletes every adverb and every passive. Wikipedia, sepia and unslop keep both where the genre needs them. We followed the second group (rule 3). |
| Rhythm | Most lists flag uniform sentence length, and some repair it by inserting short sentences. deslop and sepia report that this creates a new tell, so rule 18 lengthens where content allows. |
| Questions | Lists flag the question a writer answers at once. deslop notes that text with no questions at all reads less human. Rule 20 keeps real questions. |

## Evidence worth knowing

- conorbronsdon/avoid-ai-writing publishes measurements on a pinned corpus. Its composite score separates human from machine paragraphs no better than chance, and a rule of zero findings rejects about a quarter of human documents. That is why our scorer is advisory and uses allowances.
- etodanik/deslop ran blind comparisons of its own passes and found that a reviser left its own model family's habits in place unless it quoted each hit. That is the reason for rule 24.
- phuryn/work-humanizer audits each rewrite for changed meaning. The measured failure of rewriting tools is altered facts, which is why rules 2, 13 and 25 exist.
- sepia cites a study of professional editors in which most changes were replacements or cuts and few were additions. We did not check that study at its source.
- No source shows that removing these patterns changes what a detector reports. The skill does not try to.
