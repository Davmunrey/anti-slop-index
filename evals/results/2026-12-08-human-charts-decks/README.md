# Chart and slide rules on human work, 2026-12-08

The [first check on human text](../2026-12-08-human-text/README.md) left out the 13 chart rules and the 9 slide rules, because the machine had no charts or decks that people wrote. [Issue 18](https://github.com/Davmunrey/anti-slop-index/issues/18) asked for them. This run uses [scripts/false_positives.py](../../../scripts/false_positives.py) on a plotting library's gallery and on 21 decks from GitHub. We read every hit of the rules that changed and a sample of the others.

## The files

**Charts.** The example gallery of matplotlib 3.4.3, released in August 2021: 534 Python scripts and 29,807 lines. People wrote each example to show one feature of the library. So the gallery uses random data, 3D axes, pie charts and second y-axes on purpose, and the number of hits says nothing about how often analysts use them. What the run can show is whether each hit is the thing the rule's title names.

**Decks.** 21 Markdown and HTML decks, 3,966 lines, found with GitHub's code search. Each file was last changed before 2022. The demo decks that ship with reveal.js and Marp were left out. The one in GitPitch's own repository is in.

| Deck | Tool | Last change |
|---|---|---|
| [jmunixusers/presentations](https://github.com/jmunixusers/presentations/blob/6e83ba96ed1e/TLS.md) | Marp | 2020-03 |
| [zoomla/marpit-ppt](https://github.com/zoomla/marpit-ppt/blob/597bf0687aa6/README.md) | Marp | 2020-06 |
| [aschi2403/lightning_talk_roslyn](https://github.com/aschi2403/lightning_talk_roslyn/blob/fbb7fd2b3032/PITCHME.md) | Marp | 2020-02 |
| [chenyang1999/Marp_theme_for_THUslides](https://github.com/chenyang1999/Marp_theme_for_THUslides/blob/7ed779a45a35/Slides.md) | Marp | 2020-11 |
| [chenyang1999/Marp_OUCtheme](https://github.com/chenyang1999/Marp_OUCtheme/blob/a7db87c77982/Slides.md) | Marp | 2020-12 |
| [espositomarco/reproducible-slide-pres](https://github.com/espositomarco/reproducible-slide-pres/blob/96225ae153d1/pitchme.md) | Marp | 2021-11 |
| [tyrchen/rust-training](https://github.com/tyrchen/rust-training/blob/0e00295199dd/slides/rust-crates.md) | Marp | 2021-06 |
| [gitpitch/gitpitch](https://github.com/gitpitch/gitpitch/blob/fd668a09fea2/PITCHME.md) | GitPitch | 2020-10 |
| [larsbrinkhoff/lbForth](https://github.com/larsbrinkhoff/lbForth/blob/2d22acd2d85c/PITCHME.md) | GitPitch | 2017-09 |
| [kibitzr/kibitzr](https://github.com/kibitzr/kibitzr/blob/e998139a5d29/PITCHME.md) | GitPitch | 2017-05 |
| [idugalic/digital-restaurant](https://github.com/idugalic/digital-restaurant/blob/36b529927e03/PITCHME.md) | GitPitch | 2019-02 |
| [RangerMauve/local-first-cyberspace](https://github.com/RangerMauve/local-first-cyberspace/blob/af814655f074/index.html) | remark | 2020-05 |
| [koeninger/kafka-exactly-once](https://github.com/koeninger/kafka-exactly-once/blob/7386b829cc10/index.html) | remark | 2015-05 |
| [jorisvandenbossche/geopandas-tutorial](https://github.com/jorisvandenbossche/geopandas-tutorial/blob/9d1dff7f9c63/index.html) | remark | 2019-06 |
| [neurodata/talks](https://github.com/neurodata/talks/blob/aaa72096e863/LOL.html) | remark | 2017-10 |
| [girldevelopit/gdi-featured-html-css-intro](https://github.com/girldevelopit/gdi-featured-html-css-intro/blob/22533302555e/index.html) | reveal.js | 2016-04 |
| [olibre/GreatTips](https://github.com/olibre/GreatTips/blob/0a0a5bdd757b/pres.html) | reveal.js | 2017-02 |
| [MrOrz/webdev](https://github.com/MrOrz/webdev/blob/2dc483d2d202/js.html) | reveal.js | 2014-03 |
| [uwdata/d3-tutorials](https://github.com/uwdata/d3-tutorials/blob/aaec65e8a028/d3.html) | reveal.js | 2014-10 |
| [volkanin/inet_protocols_slides](https://github.com/volkanin/inet_protocols_slides/blob/740d888946b5/00.html) | reveal.js | 2021-02 |
| [openweathermap/VANE-intro](https://github.com/openweathermap/VANE-intro/blob/003cf744b686/demo.html) | reveal.js | 2017-05 |

## Four rules matched the wrong thing

| Rule | Before | After | What it matched |
|---|---|---|---|
| V009 Rotated tick labels | 13 | 2 | 11 of the 13 were text placed with `ax.text(..., rotation=45)` or the direction of a Sankey diagram. Only two rotated tick labels. The rule now needs a tick call, such as `xticks`, `set_xticklabels` or `tick_params`, around the rotation. |
| V008 Chart decoration | 43 | 31 | `edgecolor='black'` also matched inside `markeredgecolor`, and on outlines where the edge is the whole mark: a zoom box, a frame, a drawn shape. That part of the rule now counts a black edge only in a bar or histogram call, which is the heavy border its sources describe. |
| V011 Heavy grid | 60 | 57 | `ax.yaxis.grid(True)` and `ax.xaxis.grid(...)` turn on guides for one axis only, which is what the rule's own advice suggests. They no longer count. |
| S003 Workflow residue on a slide | 2 | 1 | A `TODO` inside an HTML comment, which never shows on the slide. The rule now skips HTML comments, which is also where Marp keeps the speaker's notes. |

Each change added the human case to the rule's `should_not_match` examples. No score in the earlier eval runs changed: the chart and deck replies scored the same before and after.

## What the other rules matched

In the gallery, every other chart rule matched what its title names. V012 counted random data in 115 scripts, V001 3D axes in 41, V003 pie charts in 7 and V004 a second y-axis in 7. A gallery that shows features would be expected to have them. Three hits are worth a note:

- V013, a caption that explains how to read the chart, matched "this figure shows" and "this plot illustrates" in two docstrings. A docstring describes the script, and a reader of the chart never sees it. The rule cannot tell a docstring from a caption, and two hits in 534 files did not seem worth a change.
- V005 matched titles such as "Violin plot" and "Notched box plot". In a gallery the chart type is the point of the title. In a report it is the tell the rule describes.
- V008 still counts the black edges on the bars of the hatching example, where the edge carries the hatch colour.

In the decks:

| Rule | Hits | Files | What they were |
|---|---|---|---|
| S002 Wall of bullets | 23 | 13 of 21 | Six or more bullets in a row, nested ones included. Some are tables of contents. People write walls of bullets too. |
| S005 Emoji as an icon | 12 | 1 | One talk puts an emoji on both sides of most slide titles. |
| S001 Topic label as a slide title | 5 | 5 | "Questions?", "Thank you" and "Summary" as the last slide. A common habit in talks, and the label the rule describes. |
| S003 Workflow residue on a slide | 1 | 1 | `Lorem ipsum` placeholder text in the demo deck of a slide tool. |

S004, S006, S007, S008 and S009 did not fire. Ten decks have no style block and use their tool's theme or a linked stylesheet. Where the others set font sizes and gradients, no size is under 14 pixels and no gradient is purple, which are what S008 and S007 look for.

## Limits

- The gallery is one library's demos, written by its maintainers. Seaborn, plotly and Chart.js code was not tested, and nor was chart code written for a report.
- 21 decks is small. Two come from the same author and show a theme, one is a README about Marp, and some reveal.js decks load their slides from separate Markdown files that were not fetched.
- The rules that fire on these decks are habits that people share with models. A score on one human deck can be high for the same reasons as on a generated one.
