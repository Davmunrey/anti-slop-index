# Compare screenshots before merging

Use screenshots to spot a moved button or a missing heading. Capture the same page, state and viewport in a trusted environment. Keep the fonts, zoom, browser and device scale constant. A changed pixel can come from an intentional edit, rendering noise or a regression.

## Compare two local PNGs

From the repository root, use Node.js 22 or newer, Chrome and the same Playwright Core as CI. If needed, install the browser driver outside the repository.

```sh
tools="$(mktemp -d)"
npm install --prefix "$tools" --ignore-scripts --no-audit --no-fund playwright-core@1.62.1
export NODE_PATH="$tools/node_modules"
export CHROMIUM="$(command -v google-chrome)"
node tests/browser/visual_compare.cjs before.png after.png --out visual-001 --max-changed-pixels 20
```

Choose a **new directory** for each run. Both inputs must be regular still PNG files with matching dimensions. Each may use up to 8 MiB, 4 million pixels and 4,096 pixels per side. The default allowance is zero changed pixels.

Open `visual-001/index.html` offline. It shows the two captures and marks changed pixels in red over a faded copy of the first image. Open any picture at full size. For an interactive slider, choose both files in the [local screenshot viewer](https://davmunrey.github.io/anti-slop-index/reports/#screenshots).

| Exit | JSON status | Meaning |
| --- | --- | --- |
| 0 | `passed` | Changed pixels are within the allowance, including equality. |
| 1 | `changed` | Changed pixels exceed the allowance. Inspect the result. |
| 2 | `incomplete` | The run failed. Check stderr or the error in stdout and discard any partial output. |

The command prints JSON to stdout. A completed comparison writes the same data to `report.json`. Every difference in decoded color or opacity counts once. The limit applies to the count before percentage rounding. For example, two changed pixels at (1, 1) and (8, 6) in a 10 × 8 image give this result with the default limit.

```json
{
  "version": 1,
  "status": "changed",
  "width": 10,
  "height": 8,
  "total_pixels": 80,
  "changed_pixels": 2,
  "changed_percent": 2.5,
  "max_changed_pixels": 0,
  "bounds": {"x": 1, "y": 1, "width": 8, "height": 6}
}
```

The box starts at the top left of the changed region. Coordinates start at zero. Identical images have `null` bounds. The tool re-encodes `before.png`, `after.png` and `diff.png` without carrying over the original filenames or metadata. **The images still show page content.** Keep private captures and reports out of Git and public artifacts.

## Compare two static revisions

The [visual workflow](../../.github/workflows/visual.yml) checks changes to generated HTML, the browser tools and the workflow itself. On PRs to main, it uses the runner and page list from the base commit. It fetches the proposed revision as Git data and checks the head SHA. Pushes to main run the merged tools against the previous and current commits. If the base predates the runner, the first automatic measurement is on main.

To reproduce the job, use a trusted checkout with both commits available and Git with `--no-lazy-fetch` support. Keep the browser settings above.

```sh
node tests/browser/visual_test.cjs
node tests/browser/visual_pr.cjs "$(git rev-parse HEAD^)" "$(git rev-parse HEAD)" visual-002
```

Edit [tests/browser/visual_pages.json](../../tests/browser/visual_pages.json) to select one to eight distinct static pages. The checked-in list compares the landing page and the skills page. For example, add the directory by using this list.

```json
["docs/index.html", "docs/skills/index.html", "docs/directory/index.html"]
```

Use `docs/index.html` or `docs/<name>/index.html`. For the folder name, start with a letter and use up to 40 lowercase letters, digits or hyphens. Each file must exist in both commits as a regular HTML file up to 2 MiB. Add a new page to the list after merging its initial version.

The job captures the first 1280 × 900 and 390 × 844 pixels in light mode at device scale 1. Chrome renders inline styles and embedded images with JavaScript and network access disabled. External stylesheets, dynamic content, other states and the rest of the page need separate tests.

Open the Actions summary. Download the visual artifact within seven days. Extract it and open `index.html` to choose a page and viewport. The top-level `report.json` records both commits, the page paths, output folders and results. The local revision command uses the same exit codes as the PNG comparison with a zero-pixel allowance. The workflow flags differences for manual review and fails on an incomplete run. Check the commit IDs and test the behavior separately before merging.
