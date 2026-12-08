# Spanish writing rules on human text, 2026-12-08

The 12 rules in [writing-es.json](../../../scorer/rules/writing-es.json) are the scorer's first rules for a language other than English. Each passed its own examples. This run checks what they do to Spanish that people wrote, with [scripts/false_positives.py](../../../scripts/false_positives.py), as the [English check](../2026-12-08-human-text/README.md) did for the other rules.

## Where the rules come from

Four skills wrote a Spanish layer of their own: [alvaromieres9/humanizer-es](https://github.com/alvaromieres9/humanizer-es), [Milevan/humanizer-es](https://github.com/Milevan/humanizer-es), [madebydiego/humanizador](https://github.com/madebydiego/humanizador) and [omelyanchuk2593/humanizer-es](https://github.com/omelyanchuk2593/humanizer-es). All four take their general list of patterns from [blader/humanizer](https://github.com/blader/humanizer). [AIwithDiego/humanizer-es](https://github.com/AIwithDiego/humanizer-es) credits all four for its Spanish layer, so it is listed on the rules where it names a pattern, and it is never one of the two sources a rule needs.

A pattern went in when two of the four named it, or one of them and the Wikipedia guide. Some patterns named by two sources were left out:

- *de acuerdo a* and *en base a*, which many writers use as normal Spanish, mainly in the Americas.
- *en orden a*, which Spanish style guides accept with the sense of "with a view to".
- The dash, which Spanish uses for dialogue and asides.
- Chains of adverbs in *-mente* and verbs padded into phrases, such as *llevar a cabo*. Legal and official Spanish uses both all the time.

## The text

The Spanish text that ships with macOS and the apps on one Mac: software licences, help pages, safety notes and interface strings, in the variants for Spain, Latin America and Mexico. After repeated strings were removed, that came to 177 files and 890,000 words.

Most of it is localisation, translated from English by people or by translation tools, and we cannot tell which. That is the kind of text where calques from English would show up. It has no journalism, essays, fiction or informal writing.

Office's function help was left out after the first run. Its strings use "!" to separate the parts of a message, and the rule for missing opening marks read each one as an exclamation.

## What matched

We read every hit.

| Rule | Hits | What they were |
|---|---|---|
| E009 Question or exclamation without its opening mark | 156 | No Spanish sentence without its mark. 130 are a "!" in other Office strings, almost all function help that uses it as a separator; one of them ends an English note to developers. 19 are English questions left untranslated. 7 are the ends of questions whose opening mark is in the string before. |
| E010 Emoji as a heading or list marker | 20 | Interface strings that start with a warning sign or a tick. The rule matches what its title says. |
| E008 Title Case heading | 4 | Two Apple help headings with a feature name, *Diagnóstico Inalámbrico*, and two Microsoft headings with a product name. The rule's notes already say a proper name will match. |
| E012 AI vocabulary, as a cluster | 2 | *una amplia gama de* in two strings, both under the allowance. |
| E005 Assistant residue | 1 | "No dudes en preguntarme" in the interface of an app with an AI assistant, written in the assistant's voice. |
| E007 Trailing gerund that comments on the fact | 1 | ", destacando" in a prompt stored in the same kind of app, where it gives an instruction and does not comment on a fact. |

Six rules did not fire: E001 *no es X, es Y*, E002 inflated significance, E003 openers about the times, E004 announcing, E006 calques and E011 bold labels.

One rule changed after the run: E009 no longer reads a "?" that closes an error code such as `#NAME?`.

## The language guess

When the scorer guesses the area of a prose file, it now also guesses whether the file is in Spanish, by counting common function words. On 2,126 files from the PostgreSQL, gettext and npm manuals and this repository, it guessed English for 2,125. The other one was a draft of our launch notes, kept outside the repository, whose text outside the code blocks was in Spanish, so that guess was right. In the Spanish text it guessed Spanish for 133 files. Of the 44 it left as English, 38 are under the 50 words the guess needs and 6 are English pages in Spanish folders.

## Limits

- The text is licences, help and interface strings. Six rules never fired on it, so this run says nothing about how often they fire on ordinary Spanish prose. The patterns most likely to appear in such prose are in E002 (*juega un papel clave* is common in the press), E003, E004 (*cabe señalar* in academic writing), E006 and E007.
- The next step is a run over Spanish prose written before 2022, such as press articles and essays. There was none on the machine. A [later run](../2026-12-08-wikipedia-es/README.md) used 60 Wikipedia articles. [Issue 11](https://github.com/Davmunrey/anti-slop-index/issues/11) tracks the Spanish rules.
- Each Spanish source we read is small and new, with a handful of stars. Their authors write Spanish natively, as far as we can tell, but none publishes a measurement of how often a pattern appears in model output against human text.
