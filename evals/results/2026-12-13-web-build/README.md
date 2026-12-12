# Two print shops, four working pages

What happens when the same category hides two different tasks? One visitor needs the price of a run of posters. Another needs to compare two prints at the same scale.

## What we observed

| Brief | Existing design skill | Website instructions | Keyboard at 390 × 844 and 1440 × 900 | Screenshot preference |
| --- | --- | --- | --- | --- |
| [Quote](briefs/posters.md) | [Page 1](pages/1.html) | [Page 2](pages/2.html) | Both passed at both widths | Page 2 |
| [Collection](briefs/editions.md) | [Page 4](pages/4.html) | [Page 3](pages/3.html) | Both passed at both widths | Page 4 |

For the quote, the reviewer preferred the stronger total and the ink count beside the setup cost. For the collection, the reviewer preferred the clearer reflections, material labels and desktop explanation of the one-print limit. Even that explanation sat below the first phone screen. The new guide now asks the builder to put consequential limits beside the choice. We have not rerun this comparison with that sentence.

**The visual comparison was a tie.** One generation per condition and one AI reviewer cannot establish superiority or predict human preferences. The pages within each pair also look similar. The briefs provided concrete subjects, dimensions and ink colors. The instructions alone cannot take credit for the differences between shops.

## How to reproduce the checks

Four separate Codex agents received their own brief, the [same constraints](briefs/common.md), the same Chromium access and the same two target widths. Each read either the [design skill](../../../skills/anti-slop-design/SKILL.md) or the [original project instructions](briefs/website.md) in a local AGENTS.md. All artwork comes from the page code. Names and products are fictional. One independent agent reviewed first-viewport screenshots at both widths without seeing the sources or the assigned instructions. It could see the brand names. It considered clarity, evidence specific to the brief, legibility, finish and support for the decision.

With Node, playwright-core and a local Chromium executable, run this inside the result directory.

```sh
CHROMIUM=/path/to/chrome SHOTS=/tmp/print-shops node check.cjs
```

Chromium 158 passed all eight journeys. The quote tests check all six prices, an ink change and reset. The collection tests check relative scale, keep, switch, clear and reload. The runner also checks for horizontal overflow, page and console errors and remote HTTP requests. It does not evaluate typography, screen readers or other browsers.
