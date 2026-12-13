<!-- The English text that every translation in this folder is made from. Change it only together with the translations: the validator checks that each one keeps these links, these code blocks and the credit line. -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, an AI model, translated this page from the [English README](../README.md), and no native speaker has checked it yet. The English version is the reference. If you read this language, you can [correct the translation](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Review pull requests](../examples/pr-review/) · [Try the interactive demo](https://davmunrey.github.io/anti-slop-index/#playground) · [Replay or contribute a case](../examples/maintenance/#replay-a-business-rule)

A curated index of the repositories that help you avoid generic AI output, a set of short skills distilled from them, and a scorer that tells you whether any of it works.

It covers writing, documentation, code, interface design, the UI kits agents build with, shipping an app, charts, slides, images, video, agent reply style, and tools that measure slop or defend against it.

## The index

Each area has its own page, in English, with every entry, what it does and our verdict on it. A verdict can be critical, and well-known projects are listed even when it is.

- [Writing](../index/writing.md)
- [Documentation](../index/docs.md)
- [Code](../index/code.md)
- [Interface design](../index/design.md)
- [UI kits and design systems](../index/ui-kits.md)
- [Shipping and launch](../index/shipping.md)
- [Charts and diagrams](../index/dataviz.md)
- [Slides](../index/slides.md)
- [Images](../index/images.md)
- [Video and motion](../index/video.md)
- [Agent reply style](../index/chat-style.md)
- [Measurement](../index/measurement.md)
- [Defences](../index/defences.md)

The [index overview](../index/README.md) explains how to read an entry and how entries are chosen.

## Use the skills

The skills are written in English. An agent can follow them while it writes in any language.

| Skill | Use it when you are |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | writing or editing prose that people will read |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | writing, editing or reviewing code |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | writing or reviewing developer documentation |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | designing or building a web page, app screen or component |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | building an app that real users will reach, or deciding whether it is ready |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | making or reviewing a chart or diagram |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | writing or building a slide deck |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | replying in a chat or agent session |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | writing a prompt for an image model, drawing a picture in code, or reviewing a generated image |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | making a video or an animated film, built in code or prompted from a video model |

Each skill is one Markdown file under 800 words, with its sources credited beside it. The skills put process before prohibition: a list of banned patterns on its own moved the model to its next default, so each skill starts with what to do and ends with guards against over-correcting.

In Claude Code, install all of them as a plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

In any other agent, paste the body of a `SKILL.md` into the rules file your agent reads, and keep the credit line at the end.

A skill is text that an agent will obey, so read one before you install it, ours included. Ours contain no commands and no links outside this repository.

## Score your work

```bash
python3 scorer/slop_score.py draft.md
```

The scorer needs Python 3.9 or newer and nothing else. It counts surface patterns only: a low score does not mean the work is good, and no score says who wrote a text. It has wording rules for English, Spanish and 31 other languages. Prose in any other language gets only the checks that hold in every language, such as emoji used as headings. Rules for a new language need two sources written in that language, and you can help with them in [this issue](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Does it work

We ran every skill with and without it on Claude Sonnet, three times per prompt, and published every reply. A lower score shows that the model followed the skill. It does not show that readers prefer the result, and no blind comparison by people has been run yet. Reading the replies taught more than the scores: without the writing skill, the model invented facts whenever a prompt gave none, and with it, it left visible gaps to fill. The [evals page](../evals/README.md), in English, gives the results and their limits.

## Why an index and not one big merge

Long rule sets are followed less closely and cost more. The sources contradict each other, much of it is copies, and licenses differ. So the project links to the sources with a verdict on each, distils one short skill per area from the rules that several independent sources agree on, and measures what the skills change.

Claude agents did the reading, directed by the maintainer, and cloned and ran nothing. The [reading notes](../research/) are published, and a wrong verdict is a bug you can report.

## Contribute

Contributions are welcome in English, and [CONTRIBUTING.md](../CONTRIBUTING.md) explains how. Corrections to this translation are welcome in this language.

## License and credit

Content is licensed under [CC BY 4.0](../LICENSE) and code under [Apache 2.0](../LICENSE-CODE). Both require credit. If you copy, translate or adapt anything here, show this credit line where your readers will see it, in English as written:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

The repositories in the index belong to their authors and keep their own licenses.
