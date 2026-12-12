# Which library should I reach for?

Start with a failure you can reproduce. Pick one tool that checks it and keep the smallest failing example in your project. The index has more options if the first one does not fit.

## My documentation looks polished, but a reader gets stuck

| What broke | First choice | Check the result |
| --- | --- | --- |
| The command finishes without producing the promised output | [Doc Detective](https://github.com/doc-detective/doc-detective) | Include the expected output in the test. Try a command that exits successfully and prints nothing. Run only trusted examples in an isolated environment. |
| A link opens the right page at the wrong section | [Lychee](https://github.com/lycheeverse/lychee) | Enable fragment checks. Rename a heading in a disposable copy and confirm that the old link fails. |
| A product name changes across pages | [Vale](https://github.com/vale-cli/vale) | Write a terminology rule. Include one correct spelling and a deliberate error. Review quoted output separately. |

[More documentation tools](docs.md) · [Try the documentation skill](../skills/anti-slop-docs/SKILL.md)

## A generated UI works only in the demo

| What broke | First choice | Check the result |
| --- | --- | --- |
| A React dialog loses keyboard focus | [Radix Primitives](https://github.com/radix-ui/primitives) | Open it from the keyboard, tab through the controls and press Escape. Check that focus returns to the opener. Supply your own type and spacing. |
| A menu opens outside a narrow screen | [Floating UI](https://github.com/floating-ui/floating-ui) | Try placements at each corner. Set the margin to match the page gutter. Positioning alone leaves keyboard behavior up to you. |
| A form field loses its label | [axe-core](https://github.com/dequelabs/axe-core) | Scan the rendered form in each state. Inspect incomplete results and test the error message with a screen reader. |
| A field receives focus below a fixed panel | [Playwright](https://github.com/microsoft/playwright) | Check focus and viewport intersection after Tab. An element can be inside the viewport and still be obscured. Inspect the panel too. |
| A chart loses its point without color | [Observable Plot](https://github.com/observablehq/plot) | Label the turning point, describe the trend and inspect the figure in grayscale. |

[UI kits and design systems](ui-kits.md) · [Checks before shipping](shipping.md) · [Charts](dataviz.md)

## An agent passes more tests but drops a requirement

Use [NVIDIA SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator) to run the same tasks with and without a skill. Count how many tasks received a score on both sides. A checker that rewards loading the skill cannot tell you whether it helped a reader.

If you already record pass or fail for each requirement, [compare paired results locally](../examples/task-review/). Our example catches a missing condition for retrying an export. The checker reads results you provide. It has no built-in importer for SkillEvaluator.

## What we verified

We use Playwright Core in our [browser tests](../tests/browser_coverage.cjs). For the other projects this page draws on the source reviews in the index. We have not run a head-to-head benchmark of these tools. Each project has its own license.

| New review | Source inspected | Test inspected |
| --- | --- | --- |
| Playwright | [Visibility](https://github.com/microsoft/playwright/blob/26a9e470a7b3c7822084b09fb7f13902c5f37b51/packages/injected/src/domUtils.ts) | [Offscreen element](https://github.com/microsoft/playwright/blob/26a9e470a7b3c7822084b09fb7f13902c5f37b51/tests/page/locator-is-visible.spec.ts) |
| Doc Detective | [Shell step](https://github.com/doc-detective/doc-detective/blob/0a78513f291e549a7979d0ed53823b85dec18bae/src/core/tests/runShell.ts) | [Output checks](https://github.com/doc-detective/doc-detective/blob/0a78513f291e549a7979d0ed53823b85dec18bae/test/runShell.test.js) |
| SkillEvaluator | [Paired cases](https://github.com/NVIDIA/SkillEvaluator/blob/e4738f5b1bfdf109198dd8fa6889116fb192cafe/src/skillevaluator/tier3/harbor/lift_basis.py) | [Baseline fairness](https://github.com/NVIDIA/SkillEvaluator/blob/e4738f5b1bfdf109198dd8fa6889116fb192cafe/tests/tier3/test_dataset_baseline_fairness.py) |
