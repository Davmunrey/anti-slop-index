# Writing rules for 30 languages on Wikipedia articles, 2026-12-09

Until this release, prose in a language other than English or Spanish got only `writing-any`, the two checks that look the same in every language. The new rule files add wording rules for 30 more languages, each built from at least two sources written separately in that language. The [research notes](../../../research/languages.md) list every source read. A rule can match its own examples and still fire on ordinary writing, so before release every set ran over Wikipedia articles written before 2022, with [scripts/false_positives.py](../../../scripts/false_positives.py). We read every hit.

## The text

For each language we drew random articles of 10 to 40 KB, took the last revision saved before 1 January 2022, and kept prose paragraphs of at least 250 characters (80 in Chinese, Japanese, Korean and Thai). That dropped tables, lists, infoboxes and headings. A language stopped at 40 articles, at about 1 MB downloaded, or after 12 batches of 50 random pages, and articles with too little prose left were skipped. That came to 635 articles and about 742,000 words, counting each Chinese or Japanese character and each Thai letter as a word.

Random articles are not featured ones. Many are short biographies, sports seasons, places and episode summaries. Some may be translations from other Wikipedias; we did not check. One article in the German sample is French; the scorer guessed French for it.

Swedish Wikipedia is mostly short articles written by a bot, so the first draw found only 4 usable Swedish articles. A second draw of up to 80 batches added 24 more, and the Swedish row counts both.

The script that fetched the articles is not in the repository. It asked the Wikipedia API for random pages in the main namespace and for each one's last revision before 2022.

## Results

Hits count every match. The score of an article is what is left after each rule's allowance, per 1,000 words. Chinese and Japanese count one word per character and Thai one per letter, as the scorer counts them.

| Language | Articles | Words | Rules | Hits before the cuts | Hits after | Highest score |
|---|---|---|---|---|---|---|
| French | 24 | 23,879 | 21 | 54 | 13 | 1.4 |
| German | 29 | 35,796 | 17 | 19 | 10 | 0.0 |
| Italian | 29 | 31,631 | 19 | 54 | 12 | 0.3 |
| Portuguese | 32 | 38,205 | 19 | 34 | 10 | 1.1 |
| Dutch | 10 | 11,462 | 13 | 6 | 4 | 0.0 |
| Swedish | 28 | 29,902 | 19 | 41 | 12 | 0.0 |
| Norwegian Bokmål | 13 | 15,165 | 16 | 8 | 4 | 0.7 |
| Danish | 23 | 27,463 | 12 | 33 | 24 | 0.0 |
| Finnish | 18 | 16,118 | 3 | 0 | 0 | 0.0 |
| Polish | 22 | 17,952 | 11 | 43 | 2 | 0.0 |
| Czech | 22 | 25,454 | 10 | 51 | 20 | 0.0 |
| Slovak | 15 | 18,710 | 8 | 10 | 4 | 0.0 |
| Hungarian | 25 | 27,429 | 10 | 13 | 9 | 1.5 |
| Romanian | 19 | 26,927 | 13 | 33 | 14 | 0.0 |
| Russian | 19 | 13,959 | 13 | 16 | 1 | 0.0 |
| Ukrainian | 20 | 14,223 | 13 | 15 | 1 | 1.9 |
| Bulgarian | 22 | 19,158 | 5 | 0 | 0 | 0.0 |
| Croatian | 34 | 43,311 | 8 | 22 | 18 | 1.4 |
| Greek | 30 | 26,242 | 10 | 3 | 3 | 2.8 |
| Turkish | 21 | 14,788 | 10 | 86 | 2 | 0.0 |
| Arabic | 24 | 21,186 | 9 | 53 | 6 | 1.7 |
| Hebrew | 25 | 24,140 | 9 | 16 | 3 | 1.9 |
| Persian | 12 | 12,230 | 10 | 19 | 19 | 1.9 |
| Lithuanian | 18 | 16,825 | 4 | 0 | 0 | 0.0 |
| Chinese | 14 | 34,387 characters | 18 | 15 | 15 | 0.0 |
| Japanese | 19 | 50,415 characters | 11 | 0 | 0 | 0.0 |
| Korean | 11 | 9,541 | 12 | 23 | 8 | 0.8 |
| Vietnamese | 12 | 17,545 | 13 | 11 | 9 | 0.8 |
| Thai | 31 | 64,711 letters | 12 | 19 | 15 | 0.0 |
| Indonesian | 14 | 13,717 | 14 | 44 | 16 | 0.9 |

No article scored above 3 after the changes. The mean score in every language is under 0.2.

## What the runs cut

Thirteen rules were cut and 30 were narrowed. Every cut rule matched something people write all the time in that language:

| Language | Rule cut | Hits | What it matched |
|---|---|---|---|
| Turkish | Formal *-mAktAdIr* ending, as a cluster | 84 in 15 of 21 articles | The ordinary present tense of encyclopedic Turkish, such as *bulunmaktadır*. One article on a cave had 32. |
| Arabic | *تم* with a verbal noun | 29 in 12 of 24 | The ordinary passive of encyclopedic Arabic. |
| Arabic | *يُعد* or *يُعتبر* as a plain copula | 18 in 11 | The ordinary "X is one of the largest". Four were *لم يعد*, "no longer", a different verb. |
| Czech | A demonstrative opening a sentence | 31 in 16 of 22 | The ordinary *Tento*, *Tato*, *Tyto* that points back to the last sentence. |
| Indonesian | *merupakan* as the default copula | 19 in 9 of 14 | The ordinary copula of encyclopedic Indonesian. |
| Russian | *является*, *представляет собой* | 8 in 6 of 19 | The ordinary encyclopedic copula. |
| Ukrainian | Officialese verbs: *здійснювати*, *з метою*, *шляхом* | 10 in 5 of 20 | Legal, military and church-history prose. |
| French | English quotation marks | 26 in 7 of 24 | Straight quotes around titles, slogans and quotations. |
| French | No space before a colon | 9 in 5 | Human editors write "Texas: Rick Perry". |
| Portuguese | Em dash for an aside | 21 in 6 of 32 | Asides, subtitles, and the places of birth and death in a biography. |
| Romanian | En dash | 19 in 7 of 19 | Date and number ranges, places of birth and death, and names such as Kepler–Poinsot. |
| Swedish | A noun in *-ing* or *-ande* followed by *av* | 16 in 6 of 24 | Ordinary encyclopedic Swedish, such as *byggandet av järnvägen*. |
| Swedish | Comma before *och* or *eller* at the end of a list | 6 in 4 | Five lists written that way by people, and one comma before a new clause. |

The narrowed rules lost a word or a form that had an ordinary sense. Some examples:

- German *im Rahmen*, Slovak *v rámci* and Italian *utilizzare* were cut from their officialese rules. In encyclopedic prose they are just the plain way to say it.
- The rule on a central or key role lost its most common wording in German, Russian, Ukrainian and Thai. Each hit was a plain statement in a biography or a science article. The rarer forms, such as *eine zentrale Rolle*, stay.
- Sentence-opening connectors lost the one that is plain narrative in each language: Italian *Tuttavia*, Hebrew *כמו כן*, Korean *또한*.
- Danish *afgørende* now counts only in the frame *det er afgørende, at*. Croatian *u konačnici* counts only as a sentence-opening wrap-up. Vietnamese *ấn tượng* counts only after an intensifier, since without one it is the noun "impression".
- Polish quotation marks now count only as the English opening quote “. With straight quotes included, the rule had 39 hits, 29 of them titles in one actor's filmography.
- Swedish officialese lost the passive *erhålls*: four hits, all in one ferry price list.
- The Hungarian em dash rule skips an unspaced dash before a capital. Four hits were street names on a tram route.
- The Norwegian apostrophe genitive counts only before a lower-case word. Four of its seven hits were English names such as Christ's College.
- Indonesian *di mana* as a relative pronoun was dropped. Nine of ten hits were ordinary narrative; only *, yang mana* stays.
- A Ukrainian rule matched *являється* inside *з'являється*, because a word boundary falls after the apostrophe. It now checks for the apostrophe.

Each human case that a change removed became a `should_not_match` example in its rule.

## What the rules still match

Every remaining hit is the phrase its rule names, written by a person.

The most common are connectors that open one sentence after another: *Além disso*, *Selain itu*, *此外*, *Darüber hinaus*, *Desuden*, *Dessutom*, *Bên cạnh đó*, *นอกจากนี้* and their kin. The allowance of three per 1,000 words absorbs them. Officialese comes next: Danish *i forbindelse med*, Czech *došlo k*, Romanian *a facilita*, Persian *مورد استفاده قرار می‌گیرد* and *می‌باشد*, Italian *al fine di*. Their allowances absorb them too.

Phrases that announce a point before making it, such as *Αξίζει να σημειωθεί*, *חשוב לציין*, *érdemes megemlíteni* and *valja naglasiti*, have no allowance. One use in a short article gives the highest scores in the table. The two-part frame of Romanian *nu doar… ci și* and its kin in Hebrew, Vietnamese and Thai stays under its allowance, as do Korean *에 있어서* and *에 의해* and the Chinese 不是……而是.

Bulgarian, Lithuanian, Finnish and Japanese had no hits at all. For Finnish, with one wording rule, that says little. For Japanese, the rules target phrases of web articles and chat replies, which an encyclopedia does not use.

## The language guess

A rule set only helps if the scorer picks it. Before this release, text written mostly in a script other than Latin came back as "other". Russian, Greek, Arabic, Chinese and the rest always got `writing-any`. The guess now names the language from the script. Where several languages share one, letters that only one of them uses decide. Belarusian, Serbian Cyrillic, Urdu and Yiddish still come back as "other", so they never get a neighbour's rules. The lists of short function words for Latin-script languages also grew where articles fell below the share the guess needs.

On these articles, 632 of 635 get their own language's rules. The rest are the French article in the German sample, and one Korean and one Thai article that are mostly English names and terms. On 1,547 pages of English manuals, 1,545 are still guessed as English. The other two are gettext index pages where "PO mode" appears 42 times. Before, they came out as Slovenian; now they come out as Czech, because Czech gained *po* as a function word. Either way they lose the English rules.

## Limits

- Encyclopedia articles are one register. Blog posts, essays, marketing copy and chat replies, where most of these tells are said to occur, are not in the sample.
- The samples are small: 10 to 34 articles per language, one draw each. A rule that fires once in 50 articles may not have fired at all.
- No native speaker has checked any of these sets. The sources were written by speakers, and the rules restate them. Corrections are welcome through the [false positive](https://github.com/Davmunrey/anti-slop-index/issues/new?template=false-positive.yml) form.
- Bulgarian, Lithuanian, Slovak and Thai rest on two sources each, the minimum. Finnish has one wording rule.
- Serbian in the Latin script is guessed as Croatian and gets the Croatian rules.
- European Portuguese is guessed as Portuguese and gets the Portuguese rules, which come from Brazilian sources. No European Portuguese source had a list of its own that a second one confirmed.
- A score is an editing aid. It says nothing about who wrote a text, and every hit above was written by a person.
