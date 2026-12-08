# Spanish writing rules on Wikipedia articles, 2026-12-08

The [first check](../2026-12-08-human-text-es/README.md) of the Spanish rules used licences, help pages and interface strings, and six of the 12 rules never fired on them. That text has almost no running prose. This run uses encyclopedia articles written before 2022, with [scripts/false_positives.py](../../../scripts/false_positives.py). We read every hit.

## The text

60 featured articles from the Spanish Wikipedia, drawn at random from the 1,399 in its featured category. Each one is the last revision saved before 1 January 2022, almost a year before ChatGPT was released. We kept paragraphs and section headings, wrote the article's title as a level-one heading, and dropped tables, figures and reference marks. Articles under 800 words were skipped. That came to 394,904 words.

The topics are wide: Roman and Byzantine history, Spanish politics, cathedrals, biology, a cello, songs and albums, anime and video games. Featured articles are reviewed by other editors, so this is careful writing. Some articles on songs and films in English may be translations from the English Wikipedia. We did not check, and translation is where calques would show up.

## Three rules matched the wrong thing

| Rule | Before | After | What it matched |
|---|---|---|---|
| E012 AI vocabulary, as a cluster | 102 | 13 | 90 hits were *revolucionario*, *revolucionaria* and their plurals, mostly in the political sense: the revolutionaries of 1917, the Partido Nacional Revolucionario. The list had *revolucionar* with a wildcard, which caught the adjective and the noun. It now lists the forms of the verb, such as *revoluciona* and *revolucionado*. Three sources name the verb. Two name the adjective in its sense of praise, which a word list cannot tell from the political sense. |
| E009 Question or exclamation without its opening mark | 38 | 5 | None was a Spanish sentence missing its mark. 31 were titles and names that end in ! or ?, such as Yahoo! and *Who's That Girl?*. Five were lines of an English hymn, and two were Spanish verse whose opening mark is on an earlier line. The rule now skips a mark after a capitalised word, unless that word is the whole sentence, a mark inside a quotation that opens with « or “, and a sentence that starts in lower case. |
| E003 Stock opener about the times we live in | 2 | 0 | *en la era moderna* for the modern Olympic Games, and *en el mundo moderno* set against the ancient world. Both name a period in the middle of a sentence. These two phrases now count only at the start of a sentence, where they open a text the way the rule describes. |

The five E009 hits left are three English lines from the hymn and two titles: a film and a Japanese video. Each rule gained the human cases as `should_not_match` examples.

On the [Spanish text from the first check](../2026-12-08-human-text-es/README.md), E009 fell from 156 hits to 103, all of them Office function help that uses ! as a separator. No new hit appeared there.

## What the other rules matched

| Rule | Hits | Files | What they were |
|---|---|---|---|
| E008 Title Case heading | 42 | 21 | Every hit holds a proper name. Seven are article titles, such as *Monasterio de La Rábida*. The others are section headings that are a name, or hold a name of two or more words: *Batalla del Lago Trasimeno*, *Gobiernos de Felipe González*. The rule cannot tell a name from a heading in Title Case, as its notes say. |
| E007 Trailing gerund | 18 | 13 | Seven *, convirtiéndose en* that add a later fact, such as a video game that became the most preordered one. Six *, destacando* followed by a list of the people or things that stood out. Three *, contribuyendo a*, one *, reflejando* and one *, destacando que* that reports a critic's point. Writers here use the construction often. |
| E004 Announcing in place of saying | 17 | 11 | *cabe destacar* (8), *cabe señalar* (6), *cabe mencionar* (2) and *es importante mencionar* (1). The habit the rule describes, and one these writers share. |
| E002 Inflated significance | 5 | 5 | *jugó un papel fundamental*, *sentó las bases* twice, *marcaron un antes y un después* and *dejó una huella indeleble*. The phrases the rule describes, in articles on a hymn, a party, a composer, the cello and the history of surgery. |
| E001 No es X, es Y | 1 | 1 | One *no era solo suya, sino*, under the rule's allowance. |

E012's 13 hits are *punto de inflexión* five times, *un abanico de* twice and one each of six other phrases. No article has more than the two per 1,000 words that the rule forgives.

E005 assistant residue, E006 calques, E010 emoji markers and E011 bold labels did not fire. E006 has now fired on neither corpus.

## Scores

Before the changes, the mean score was 0.5 per 1,000 words and the highest 2.3. After them, the mean is 0.35 and the highest 1.8. No article was above 3 either time.

## Limits

- Encyclopedia articles have a register of their own. There is still no press, essay, fiction or informal Spanish in either check.
- E007, E004 and E002 fire on careful human prose. A score from them says the text uses phrases that models overuse, not that a model wrote it.
- The sample is 60 articles, picked at random from one category with one seed. The script that fetched them is not in the repository. It asked the Wikipedia API for each article's last revision before 2022 and kept the text of its paragraphs and headings.
