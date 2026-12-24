# Brand

## Direction

A marked proof. This project reads other people's work and says what to cut, so it looks like the desk where that happens: black type on white paper, a red pencil for cuts, a blue pencil for what stays, and a back-of-book index for the list. The tone is exact and a little strict.

Colour carries meaning and nothing else. Red means cut. Blue means a link or a keep.

## The mark

A proofreader's delete mark striking a bar of ink. The bar stands for a word. The strike runs through it and ends in the loop an editor draws to say "take this out".

| File | Use |
| --- | --- |
| `assets/mark.svg` | Light grounds, 24 px and up |
| `assets/mark-dark.svg` | Dark grounds, 24 px and up |
| `assets/favicon.svg` | 16 to 32 px. Drawn heavier so the loop stays open, and it switches the bar with the reader's colour scheme |
| `assets/banner-light.svg`, `assets/banner-dark.svg` | README header, 1280 x 320, transparent ground |
| `assets/booking-review.png` | The working code example shown in the README and the link preview |
| `assets/social-preview.png` | Link card, 1280 x 640, rendered from `assets/social-preview.html` |
| `assets/icon.svg` | The mark on paper with its clear space, for square icons. `.claude-plugin/icon.png` is rendered from it at 1024 px |

Clear space: the height of the ink bar on every side, which is 18 of the mark's 64 units. Minimum size: 16 px with the favicon drawing, 24 px with the full mark.

Keep the two colours, the proportions and the direction of the loop. The mark sits on paper white or on the dark ground, and on nothing busier.

## Refresh the review screenshot

Build the site and open the homepage in Chromium at 1366 × 920 CSS pixels, in light mode at 1× scale. Use reduced motion, keep the pointer outside the example and capture the entire `#playground` element. Leave C4 selected on Change. Verify four seats at risk and 201 instead of 409. Save the capture as `assets/booking-review.png`.

Render `assets/social-preview.html` at 1280 × 640 and 1× as described in its source. Check the image and run `python3 scripts/build_site.py` again so the published file matches.

## Palette

Contrast is the WCAG ratio against the ground of the same column, measured on the rendered page.

| Name | Light | Dark | Role | Contrast, light / dark |
| --- | --- | --- | --- | --- |
| Paper | `#FFFFFF` | `#111317` | Ground | |
| Ink | `#16181D` | `#E9EAEC` | Text, the bar in the mark | 17.76 / 15.45 |
| Proof red | `#E5321B` | `#E5321B` | Strikes, loops, the mark. Never text | 4.37 / 4.25 |
| Red text | `#C4260F` | `#F04A32` | Rule IDs and hit counts | 5.78 / 5.07 |
| Pencil blue | `#1F49B6` | `#8FB0FF` | Links, focus ring, keep marks | 7.82 / 8.70 |
| Margin grey | `#6B7078` | `#9CA2AA` | Secondary text, control borders, dot leaders | 4.98 / 7.23 |
| Rule | `#D9DBDF` | `#2E323A` | Hairlines, decorative only | 1.39 / 1.45 |
| Tint | `#F5F6F7` | `#191C21` | Code blocks only | |

On the tint: ink 16.41 / 14.19, red text 5.34 / 4.66, pencil blue 7.22 / 7.99, margin grey 4.61 / 6.64.

Proof red is one colour on both grounds so the mark never changes. Where the strike crosses the bar it measures 4.06 on the dark bar and 3.63 on the light one. On GitHub's dark ground `#0D1117` the banner's bars measure 15.72 and its strikes 4.33.

## Type

- **Text** is the reader's system face: `system-ui, -apple-system, "Segoe UI", "Noto Sans", sans-serif`. The local serif face marks the inked word in a page headline, and carries the editing example and the draft in the editor. The page requests no font, so it renders at once and matches the platform. The marks carry the identity, which lets the face stay quiet.
- **Mono** is `ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace`, used for code and rule IDs because those are things a reader types or searches for.
- **Figures** are tabular wherever numbers stack: star counts, word counts, entry counts.
- **Italic** marks our verdict on an index entry, to separate our opinion from the description above it.
- Nothing is set smaller than 12 px.

## Layout and motion

- The index is a dense list: name, dot leader, star count, and the notes in a hanging indent below.
- Use the same masthead, footer, type and controls on every page of the site. They live in `scripts/site_frame.py` and `scripts/navigation.css`. Set the main task on a sheet with rounded corners and a soft shadow. Separate entries with hairlines.
- Two tools have a denser sheet of their own: the console in `scorer/console/console.css`, and the report viewer in `examples/amplify/app/app.css`. The rules below describe the rest of the site.
- The homepage proof wraps with the page. A red stroke crosses out a complete sentence or comment. Include the punctuation and surrounding space in the cut. In the editor, underline just the text that triggered a rule. Rule IDs under the draft open the matching rule in the editor. The suggested edit takes the place of the draft without moving the controls. Show one example at a time. Keep the directory and skill reader on separate pages. In the editable draft, an underline keeps the words legible.
- The headline carries the red pencil stroke. Scrolling marks one complete cut at a time and brings the retained words together. Show Edit works by touch and keyboard. Reduced motion keeps the marks and switches versions without animation.
- Buttons and segmented controls on the site are pills, except on the homepage, where buttons have 0.5rem corners. A shadow only lifts the main sheet and the selected segment. A blurred backdrop appears only behind an open dialog.
- Make new controls at least 44 px tall. The booking demo and, with a mouse on a wide screen, the segmented controls are smaller today. Focus is a 2 px blue outline.
- Transitions last about 0.2 s and a dialog about 0.3 s. Put every animation inside `prefers-reduced-motion:no-preference`.
- Announce a changed result with `role="status"` or `aria-live`, so a screen reader hears it.

## Badges

The README badges are flat-square, so their corners stay within 2 px. The label is margin grey `#6B7078` and the value is `#474C54`, a grey between ink and margin grey. Ink alone vanished on GitHub's dark ground, at 1.07 to 1; this grey measures 2.19 there and 8.64 on white, with white text on it. The CI badge keeps green and red, which mean passing and failing. No badge carries the mark: at a badge's 14 px it falls below its minimum size.

## What the identity leaves out

- Dark editor surfaces and syntax colours outside code examples.
- The reaction to it: cream paper, a serif display face, a terracotta accent.
- Gradients, glows, hover lift, scroll reveals and grids of cards. Shadows, blur and pills outside the uses listed above.
- Tracked uppercase labels, numbered section markers, stat strips, emoji and fake window chrome.
- Red or blue as decoration.
- Lettering inside the images. The review screenshot, social preview and downloadable score card are exceptions.

## How it was checked

- `docs/index.html` was rendered in Chrome on macOS at 375, 768, 1280 and 1920 px wide, in light and dark. It has no horizontal scroll at 375.
- Contrast was computed for every text and background pair on the rendered page in both schemes. The figures are in the palette table.
- The filter was used from the keyboard: the skip link takes focus first, every control shows a 2 px blue focus ring, and typing in the search field filters the list.
- The mark was viewed at 16, 32, 128 and 560 px, and the banners on white and on `#0D1117`.
- `docs/compare/index.html` was used from start to finish in Chrome at 375, 1024 and 1280 px wide, in light and dark, with the keyboard moving from each choice to its reason. Its own copy scores 0.0 on the writing and the design rules. The replies it shows sit inside ignore comments, since they are what is being compared.
- `python3 scorer/slop_score.py docs/index.html --domain design` scores 0.0. The page's own copy scores 0.0 on the writing rules. The marked drafts are test examples and sit inside ignore comments.

Left unchecked: Safari and Firefox, the system fonts of Windows and Android, forced-colours mode, a screen reader, and print.
