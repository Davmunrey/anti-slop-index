# UI kits and design systems: reading notes

Notes behind the UI kits area, written on 2026-12-08. Research agents read each library through the GitHub API: the README, then the files that set the default look (the theme or token file, the base styles, two or three core components). Nothing was cloned, installed or run. Large files were searched for the key values rather than read line by line, and each "Files read" line says which.

Each library was judged against the tells of a generated interface that the design sources agree on: Inter or the system sans everywhere, an indigo or violet primary, zinc or slate neutrals with one accent, large radius with soft wide shadows, glass panels, icon-in-a-tinted-square feature cards, a pill badge over the headline and fade-up on every section. The question for each library is how far its defaults push toward that look, and what to change first.

Evidence is `none` for every entry in this area. These libraries make no claim to avoid generic output, so there is nothing of that kind to test.

Some libraries keep their tokens or guidance in a companion repository, which was read too and has no entry of its own: primefaces/primeuix (the Aura preset), primer/primitives, alphagov/govuk-design-system, uswds/uswds-site (tree only), carbon-design-system/carbon-website (README and tree, archived) and primer/design (tree only, archived). The usage terms of the GDS Transport font were not found in the GOV.UK files read.

Shopify/polaris now redirects to an archived repository whose README deprecates the React library, and no public repository was found for the Polaris web components. Its licence limits use to apps that work with Shopify. It is left out. shoelace-style/shoelace is archived, so its successor, shoelace-style/webawesome, is listed instead.

Several repositories ship files written for coding agents: daisyUI (AGENTS.md files, `.codex/agents`, `skills/`), Flowbite (llms.txt and about 818 files under `assets/agentic`), Preline (`skills/theme-generator/SKILL.md`), Yeti (llms.txt), shadcn/ui and HeroUI (skill folders). They were read as data and not followed.

## CSS frameworks

### tailwindlabs/tailwindcss

css-framework, core. License: MIT. 99,224 stars, last push 2026-12-08.

Files read: packages/tailwindcss/theme.css (about 1020 lines); packages/tailwindcss/preflight.css (about 398 lines); packages/tailwindcss/index.css (5 lines); README.md (about 36 lines); commit history of packages/tailwindcss/theme.css (5 latest commits, via API).

- Latest release is v4.3.5, published 2026-11-06 (releases API).
- packages/tailwindcss/index.css imports theme.css, preflight.css and utilities.css into the layers theme, base and utilities.
- theme.css defines 26 colour scales in OKLCH (50 to 950): the usual hues plus slate, gray, zinc, neutral, stone, and the newer neutrals mauve, olive, mist and taupe (added in commit #19627, February 2026).
- theme.css has no primary or brand colour token. Every colour is a named hue scale such as --color-indigo-500 or --color-zinc-900.
- theme.css sets --font-sans to a system stack that starts with -apple-system, BlinkMacSystemFont and Segoe UI. Inter is not in it.
- theme.css radius scale: --radius-xs 0.125rem, --radius-sm 0.25rem, --radius-md 0.375rem, --radius-lg 0.5rem, --radius-xl 0.75rem, --radius-2xl 1rem, --radius-3xl 1.5rem, --radius-4xl 2rem.
- theme.css shadows are soft black at 5 to 25 percent: --shadow-lg is 0 10px 15px -3px at 10 percent, --shadow-xl 0 20px 25px -5px at 10 percent, --shadow-2xl 0 25px 50px -12px at 25 percent.
- theme.css defines --blur-xs 4px to --blur-3xl 64px, which back the blur and backdrop-blur utilities used for glass panels.
- theme.css ships four animations only: spin, ping, pulse and bounce. There is no fade-up preset.
- preflight.css makes h1 to h6 inherit font size and weight, so every heading renders at body weight unless a class sets it.
- preflight.css gives buttons and inputs a transparent background and border-radius 0, and links inherit their colour, so components start unstyled.
- preflight.css sets placeholder text to 50 percent of the current colour with color-mix.

### saadeghi/daisyui

css-framework, notable. License: MIT. 43,139 stars, last push 2026-11-26.

Files read: packages/daisyui/README.md (about 37 lines); packages/daisyui/src/themes/light.css (about 29 lines); packages/daisyui/src/themes/dark.css (about 29 lines); packages/daisyui/functions/themeOrder.js (about 37 lines); packages/daisyui/functions/pluginOptionsHandler.js (about 108 lines, first 70 read); packages/daisyui/src/components/button.css (about 357 lines, first 200 read); packages/daisyui/src/components/card.css (about 213 lines, first 60 read); packages/daisyui/src/components/input.css (about 295 lines, first 110 read); packages/daisyui/src/base/rootcolor.css (13 lines).

- pluginOptionsHandler.js defaults the themes option to light as the default theme and dark under prefers-color-scheme: dark.
- themes/light.css sets --color-primary to oklch(45% 0.24 277.023). That hue and chroma match Tailwind's --color-indigo-700 in tailwindcss theme.css.
- themes/light.css sets --color-secondary to oklch(65% 0.241 354.308) (the Tailwind pink-500 hue) and --color-accent to oklch(77% 0.152 181.912) (the teal-400 hue).
- themes/light.css neutrals are zinc values: --color-base-content oklch(21% 0.006 285.885) equals Tailwind zinc-900, and --color-neutral is near zinc-950.
- themes/dark.css uses primary oklch(58% 0.233 277.117), close to Tailwind indigo-500, on a blue-grey base-100 of oklch(25.33% 0.016 252.42).
- Both default themes set --radius-box 0.5rem, --radius-field 0.25rem, --radius-selector 0.5rem, --border 1px, --depth 1 and --noise 0.
- themeOrder.js lists 35 themes, including lofi, wireframe, nord, retro, cyberpunk, synthwave, silk and caramellatte.
- button.css: font-weight 600, height from --size-field times 10, a two-layer drop shadow and inset highlight scaled by --depth, and a 2px solid outline on focus-visible.
- card.css uses the box radius and adds no shadow by default; it shows a focus-visible outline and switches to Highlight in forced-colors mode.
- No daisyUI file read sets a font family; text inherits Tailwind's system stack.
- The repository holds files addressed to coding agents (packages/AGENTS.md, packages/daisyui/AGENTS.md, .codex/agents/*.toml, skills/daisyui). They were not opened or followed.

### themesberg/flowbite

css-framework, notable. License: MIT. 9,411 stars, last push 2026-12-05.

Files read: README.md (about 886 lines, first 40 read); LICENSE.md (header read); src/themes/default.css (about 225 lines, first 150 read); src/flowbite.css (17 lines); src/main.css (22 lines); src/themes/themes.css (about 1101 lines, first 30 read); src/themes/playful.css, minimal.css, mono.css, enterprise.css (font, radius and brand lines only); assets/agentic/buttons/default.html (first 30 lines); assets/agentic/buttons/gradient-duotone.html (class strings only); assets/agentic/card/default.html (first 20 lines).

- src/themes/default.css and src/flowbite.css set --font-sans with 'Inter' first, then the system stack.
- src/main.css loads Inter (weights 300 to 800), Open Sans, Shantell Sans and Google Sans Code from Google Fonts.
- src/themes/default.css sets --color-brand to blue-700 (soft steps blue-50 and blue-100, strong blue-800) and builds body, heading and border colours from the gray scale.
- src/themes/default.css radius tokens: --radius-sm 6px, --radius 8px, --radius-base 12px, --radius-lg 16px.
- Alternate theme files change font, brand and radius: minimal uses Open Sans, a stone brand and an 8px base radius; mono uses Google Sans Code, an indigo brand and 1px; playful uses Shantell Sans, a pink brand and 20px; enterprise uses STIX Two Text serif, a cyan brand and 4px.
- assets/agentic/buttons/default.html: the primary button is bg-brand with rounded-base, shadow-xs, font-medium, focus:ring-4 and focus:outline-none.
- assets/agentic/buttons/gradient-duotone.html: the first gradient button runs from-purple-600 to-blue-500.
- assets/agentic/card/default.html: a bordered card with rounded-base, shadow-xs and a semibold 2xl heading.
- LICENSE.md is MIT (copyright Bergside Inc.). The README also advertises a paid Pro version.
- The repository holds llms.txt, llms-full.txt and about 818 files under assets/agentic written for coding agents. They were read as data only.

### htmlstreamofficial/preline

css-framework, notable. License: MIT + Preline UI Fair Use License (dual, from LICENSE; API reports NOASSERTION). 6,561 stars, last push 2026-11-11.

Files read: README.md (about 141 lines); LICENSE (about 50 lines); css/themes/theme.css (about 724 lines, token and :root/.dark sections read); css/themes/fonts.css (first 20 lines); css/themes/autumn, bubblegum, cashmere, harvest, moon, ocean, olive, retro .css (primary lines only); src/plugins/dropdown/core.ts (about 1188 lines, searched for ARIA and key handling); src/plugins/dropdown/README.md (first 40 lines).

- css/themes/theme.css maps --primary-50 to --primary-950 onto Tailwind blue and sets --primary to blue-600, with hover and focus at blue-700.
- css/themes/theme.css light neutrals are Tailwind gray (--foreground gray-800, --border gray-200, --surface gray-100); .dark switches to the neutral scale.
- css/themes/theme.css sets --font-custom-default to Tailwind's --font-sans (the system stack). fonts.css swaps in Domine (serif) or Kode Mono through a data-font attribute.
- Eight more theme files change the primary: amber (autumn, harvest), pink (bubblegum), cyan (ocean), fuchsia (retro), gray (moon), and custom mauve (cashmere) and avocado (olive) scales.
- The repository holds themes, variants and 29 plugin folders. Only 5 HTML files are in the tree; component markup is on the website.
- src/plugins/dropdown/core.ts keeps aria-expanded and aria-checked in sync and handles arrow keys, Home and End.
- LICENSE is dual: MIT plus a Preline UI Fair Use License that forbids competing products and asks for attribution on commercial derivatives such as templates.
- The README promotes agent skills, and skills/theme-generator/SKILL.md is written for coding agents. It was not opened or followed.

### tremorlabs/tremor

ui-library, niche. License: Apache-2.0. 3,775 stars, last push 2025-10-10.

Files read: README.md (about 55 lines); package.json (dependencies); src/globals.css (about 131 lines); src/utils/focusRing.ts (8 lines); src/utils/focusInput.ts (10 lines); src/utils/chartColors.ts (about 94 lines, first 60 read); src/components/Button/Button.tsx (about 148 lines, first 75 read); src/components/Card/Card.tsx (about 36 lines); src/components/Input/Input.tsx (about 146 lines, class strings read).

- package.json depends on @radix-ui primitives, recharts, tailwind-variants, tailwind-merge, @remixicon/react and tailwindcss 4.
- src/components holds 39 component folders, each with its own changelog.
- Button.tsx primary variant: bg-blue-500, hover blue-600, white text, rounded-md, px-3 py-2, text-sm font-medium, shadow-xs.
- Card.tsx: rounded-lg, 1px gray-200 border, p-6, shadow-xs, white, or #090E1A in dark mode.
- Input.tsx: rounded-md, gray-300 border, shadow-xs, white background.
- utils/focusRing.ts gives a 2px blue-500 outline on focus-visible; utils/focusInput.ts uses a blue-200 ring and a blue-500 border.
- utils/chartColors.ts default series order is blue, emerald, violet, amber, gray, cyan, pink, lime, fuchsia, all at step 500.
- src/globals.css adds only short (150ms) slide-and-fade keyframes for overlays and sets the body to white or gray-950.
- Colours are Tailwind class names inside each component. There is no theme file or CSS variable layer to change them in one place.

### twbs/bootstrap

css-framework, core. License: MIT. 175,165 stars, last push 2026-12-08.

Files read: README.md on main (about 205 lines, first 30 read); package.json on main (version field); scss/_variables.scss at v5.3.9 (about 1754 lines, key variables searched); scss/_buttons.scss at v5.3.9 (about 216 lines, first 60 read); scss/_card.scss at v5.3.9 (about 238 lines, first 40 read); scss/_reboot.scss at v5.3.9 (about 617 lines, focus rules searched); scss/_theme.scss and scss/_root.scss on main (searched for primary and radius).

- Latest release is v5.3.9 (2026-11-11). The main branch package.json is 6.0.0-alpha.2, and the README sends v5 users to the v5-dev branch.
- _variables.scss (v5.3.9): $primary is $blue #0d6efd, $secondary is $gray-600 #6c757d, body text is $gray-900 #212529 on white.
- _variables.scss (v5.3.9): $font-family-sans-serif is a system-ui stack; $headings-font-weight is 500 for every heading level; $btn-font-weight is 400.
- _variables.scss (v5.3.9): $border-radius 0.375rem (sm 0.25rem, lg 0.5rem, xl 1rem, xxl 2rem). Buttons, inputs and cards use the base value.
- _variables.scss (v5.3.9): $enable-shadows and $enable-gradients are false and $card-box-shadow is null, so cards are flat with a translucent border.
- _variables.scss (v5.3.9): the focus ring is 0.25rem wide in the primary colour at 25 percent opacity.
- _buttons.scss and _card.scss expose their settings as --bs-btn-* and --bs-card-* custom properties, so they can be changed at runtime.
- _variables.scss (v5.3.9): dark mode is on, switched by a data attribute ($color-mode-type: data).
- On main (v6 alpha), _root.scss moves to new --radius-* tokens and _theme.scss to theme-colour maps; these are still changing.

### jgthms/bulma

css-framework, notable. License: MIT. 50,023 stars, last push 2026-11-24.

Files read: README.md (about 143 lines, first 25 read); sass/utilities/initial-variables.scss (about 157 lines); sass/utilities/derived-variables.scss (about 112 lines, first 40 read); sass/themes/light.scss (about 147 lines, searched); sass/themes/setup.scss (shadow and focus sections); sass/components/card.scss (about 162 lines, first 45 read); sass/elements/box.scss (searched); sass/elements/button.scss (about 659 lines, variables searched); sass/elements/title.scss (weight variables); sass/base/generic.scss (about 240 lines, searched); sass/utilities/controls.scss (radius lines).

- Latest release is 1.0.4 (2025-04-19); the repository was last pushed 2026-11-24.
- initial-variables.scss: $family-sans-serif starts with "Inter", then SF Pro, Segoe UI and Roboto.
- initial-variables.scss: greys share hue 221 at 14 percent saturation, a cool blue-grey similar to Tailwind slate.
- derived-variables.scss: $primary is $turquoise hsl(171, 100%, 41%) and $link is $blue hsl(233, 100%, 63%).
- initial-variables.scss: $radius 0.375rem, $radius-large 0.75rem; controls use $radius.
- card.scss: $card-radius 0.75rem with the shared shadow; setup.scss defines that shadow as 0 0.5em 1em -0.125em at 10 percent plus a 1px ring at 2 percent.
- title.scss: titles use weight 800 (extrabold) and subtitles weight 400.
- button.scss: buttons use weight 500 and padding 0.5em by 1em.
- generic.scss: focus-visible draws a 2px solid outline in the link hue with 1px offset.
- themes/light.scss and setup.scss register the values as --bulma-* CSS variables, with a dark theme alongside.

### picocss/pico

css-framework, niche. License: MIT. 16,790 stars, last push 2026-10-04, archived.

Files read: README.md (about 256 lines, first 25 read); scss/_settings.scss (about 143 lines); scss/themes/default/_styles.scss (about 435 lines, typography sections read); scss/themes/default/_theme-colors.scss (about 491 lines, amber and azure maps read); scss/themes/default/_light.scss (about 221 lines, searched); scss/components/_card.scss (about 46 lines); scss/content/_button.scss (about 209 lines, searched); scss/helpers/_functions.scss (shadow function).

- README.md states the project is no longer maintained, v2.1.1 is the final release, and the repositories are archived; the API confirms archived: true.
- _settings.scss defaults $theme-color to "azure" and lists 20 options, among them pumpkin, jade, sand, slate and zinc.
- _theme-colors.scss: the azure light scheme uses $azure-550 as primary; the dark scheme uses $azure-350.
- _styles.scss: font is a system-ui stack, body weight 400, every heading weight 700, h1 2rem, base radius 0.25rem.
- _light.scss: muted text is zinc-550, form borders slate-150, and the card shadow is built from slate-400.
- _functions.scss: that shadow stacks 7 layers, reaching 1rem offset and 6rem blur at low opacity, so cards float softly.
- _card.scss styles a bare <article> as a card with the base radius and that shadow.
- _button.scss removes the outline and shows focus as a box-shadow ring in the primary focus colour.

### argyleink/open-props

css-framework, notable. License: MIT. 5,597 stars, last push 2026-10-11.

Files read: readme.md (about 47 lines); src/props.fonts.css (about 58 lines, first 40 read); src/props.borders.css (about 31 lines); src/props.shadows.css (about 71 lines, first 30 read); src/props.indigo.css (searched); src/extra/theme.css (about 20 lines); src/extra/theme.light.css (first 30 lines); src/extra/normalize.src.css (about 364 lines, root, heading and dialog rules read); src/extra/buttons.css (about 159 lines, searched).

- It ships variables, not components or a theme; nothing is styled until you use a variable or load an extra file.
- props.fonts.css: --font-sans is system-ui. It also defines named stacks such as --font-transitional, --font-old-style, --font-humanist, --font-industrial, --font-didone, --font-slab-serif and --font-handwritten. Inter appears only in --font-neo-grotesque.
- props.borders.css: --radius-1 2px, --radius-2 5px, --radius-3 1rem, up to --radius-6 8rem, plus hand-drawn (--radius-drawn-*) and blob (--radius-blob-*) shapes.
- props.shadows.css: shadows take their colour from --shadow-color (220 3% 15%) and --shadow-strength, so one change retints them all.
- extra/theme.light.css: --link is --indigo-7, which props.indigo.css sets to #4263eb; visited links are --purple-7; surfaces are gray-0 to gray-4.
- extra/normalize.src.css: system-ui font, headings at weight 900 with text-wrap: balance, dialogs at --radius-3 with --shadow-6, focus-visible outline offset 5px.
- extra/buttons.css: 2px border, --radius-2, weight 700, --shadow-2.
- Latest GitHub release is v1.6.0 (2023-09-29); commits continued into October 2026.

### uikit/uikit

css-framework, notable. License: MIT. 18,539 stars, last push 2026-12-08.

Files read: README.md (about 64 lines); src/less/components/variables.less (about 123 lines); src/less/components/button.less (about 532 lines, searched); src/less/theme/button.less (about 212 lines, variables read); src/less/components/card.less (about 441 lines, searched); src/less/theme/card.less (about 236 lines, variables read); src/less/components/base.less (about 707 lines, heading and focus variables read); src/less/theme/base.less (about 134 lines, variables read).

- Latest release is v3.25.32 (2026-12-07); the default branch is develop.
- components/variables.less: font is a system stack starting with -apple-system; text #666, emphasis #333, muted #999; border #e5e5e5.
- components/variables.less: primary background and link colour are #1e87f0; success #32d296, warning #faa05a, danger #f0506e.
- components/variables.less shadows: small 0 2px 8px at 8 percent, medium 0 5px 15px at 8 percent, large 0 14px 25px at 16 percent, xlarge 0 28px 50px at 16 percent.
- components/button.less sets border-radius 0; theme/button.less makes labels uppercase at the small font size with a transparent, bordered default button.
- theme/card.less: the default card is white with the medium shadow and moves to the large shadow on hover.
- components/base.less: headings use weight normal (400); focus outline is 2px dotted in the emphasis colour.
- Styling is set through Less (and Sass) variables plus mixin hooks, not CSS custom properties.

### foundation/yeti

css-framework, niche. License: FSL-1.1-MIT. 29,829 stars, last push 2026-12-01.

Files read: README.md (about 63 lines); LICENSE (about 110 lines, header read); src/tokens/color.css (about 257 lines, first 90 read); src/tokens/type.css (about 74 lines, variables read); src/tokens/surface.css (about 38 lines, variables read); src/tokens/space.css (radius lines); src/tokens/components.css (button and card lines); src/themes/soft.css (19 lines); src/themes/sharp.css (19 lines); src/components/button/button.css (about 166 lines, searched); src/components/card/card.css (about 268 lines, searched); src/base/typography.css (searched for focus rules); scss/settings/_settings.scss on the v6 branch (about 899 lines, searched); LICENSE on the v6 branch (header read).

- The API redirects foundation/foundation-sites to foundation/yeti. README.md says Yeti is in alpha and that Foundation for Sites 6 continues on the v6 branch with bug fixes.
- LICENSE on develop is the Functional Source License 1.1 with MIT future licence (FSL-1.1-MIT), which forbids offering it as a competing product. The v6 branch LICENSE is MIT.
- src/tokens/color.css builds each role from an OKLCH hue and a shared chroma: primary 250, secondary 300, success 145, warning 80, alert 25, chroma 0.15. A --yeti-brand-primary colour can replace the hue.
- src/tokens/color.css: neutrals default to chroma 0 (true grey), and every colour is a light-dark() pair.
- src/tokens/type.css: --yeti-font-sans is system-ui and --yeti-font-heading reuses it. src/tokens/surface.css: heading weight 700, shadows 0 1px 2px and 0 4px 12px.
- src/tokens/space.css sets --yeti-radius-md to half the base size; buttons and cards use it (src/tokens/components.css). card.css draws a border and adds a shadow only when the card has data-raised.
- src/themes/soft.css: warm hue 30, pill buttons, 1.5rem card radius. src/themes/sharp.css: mono font, radius 0, 2px borders, a hard 4px offset shadow.
- src/base/typography.css gives every element a 2px solid :focus-visible outline in --yeti-color-focus and styles a skip link; button.css adds a forced-colors fallback. README claims focus and ARIA are checked in CI.
- v6 branch _settings.scss: primary #1779ba, Helvetica Neue body font, $global-radius 0, headers at normal weight.
- The repository generates docs/llms.txt and per-component manifest.json files for agents. They were not followed.

### jdan/98.css

css-framework, niche. License: MIT. 11,662 stars, last push 2025-09-07.

Files read: README.md (about 76 lines, first 30 read); style.css (about 994 lines, first 120 read and focus rules searched); LICENSE (7 lines); fonts/src/ms-sans-serif/license.txt (4 lines).

- Latest release is 0.1.18 (2022-05-22); last push 2025-09-07.
- style.css :root sets --surface #c0c0c0, --button-face #dfdfdf, --button-shadow #808080 and --dialog-blue #000080.
- style.css builds raised and sunken bevels from stacked inset box-shadows (--border-raised-outer, --border-sunken-inner and others).
- style.css title bars use a linear gradient from #000080 to #1084d0.
- style.css: body text is Arial at 12px; controls and windows use the bundled "Pixelated MS Sans Serif" font with font smoothing off.
- fonts/src/ms-sans-serif/license.txt: the pixel font is under Creative Commons Attribution Share Alike 3.0, unlike the MIT code.
- style.css: buttons show a 1px dotted outline inset 4px on focus, but title-bar control buttons set outline: none.
- style.css styles title-bar controls by aria-label values (Minimize, Maximize, Restore, Close), which nudges authors to label them.

### nostalgic-css/NES.css

css-framework, niche. License: MIT. 21,876 stars, last push 2024-01-17.

Files read: README.md (about 132 lines, install and font sections read); LICENSE (header read); scss/base/variables.scss (about 41 lines); scss/base/color-palette.scss (about 72 lines, first 30 read); scss/base/generic.scss (about 43 lines, first 30 read); scss/base/reboot.scss (header read); scss/elements/buttons.scss (about 91 lines, first 60 read); scss/elements/containers.scss (about 117 lines, first 40 read); scss/utilities/rounded-corners-mixin.scss (first 20 lines).

- Latest release is v2.3.0 (2019-12-17); last push 2024-01-17.
- variables.scss: $font-family is "Press Start 2P" at 16px, $border-size 4px, and custom pixel cursor images for the page and for links and buttons.
- variables.scss: primary #209cee, success #92cc41, warning #f7d51d, error #e76e55, each with hover and shadow shades.
- README.md: the font is not bundled. It recommends loading Press Start 2P from Google Fonts and notes it covers English only, listing other pixel fonts for Japanese and Chinese.
- buttons.scss: corners come from an SVG border-image mixin; a 4px inset shadow gives the pressed look; focus shows a 6px ring at 30 percent opacity.
- containers.scss: a 4px solid black border with an optional title set into the top edge.
- base/reboot.scss is a copy of Bootstrap Reboot v4.1.3.
- scss/icons includes brand icons (Twitter, Facebook, GitHub, Reddit and others) drawn as pixel art.
- README links translations in Japanese, Chinese, Spanish, Portuguese, French and Russian.


## React component libraries

### shadcn-ui/ui

ui-library, core. License: MIT. 130,254 stars, last push 2026-12-08.

Files read: README.md (about 60 words); apps/v4/registry/README.md (first 120 lines of about 200); apps/v4/registry/config.ts (1087 lines; first 250 read, rest scanned); apps/v4/registry/themes.ts (1086 lines; neutral theme in full, primary and radius of every theme); apps/v4/registry/base-colors.ts (10 lines); apps/v4/registry/styles.tsx (190 lines; names and descriptions); apps/v4/registry/bases.ts (53 lines); apps/v4/registry/fonts.ts (34 lines); apps/v4/lib/font-definitions.ts (331 lines; font names only); apps/v4/registry/new-york-v4/ui/button.tsx (63 lines); apps/v4/registry/new-york-v4/ui/card.tsx (91 lines); apps/v4/content/docs/installation/manual.mdx (255 lines; the globals.css block); apps/v4/registry/styles/style-rhea.css (1838 lines; button, card, blur and shadow rules); apps/v4/registry/styles/style-nova.css (about 1800 lines; button, card, blur and shadow rules); apps/v4/registry/styles/style-vega.css (about 1800 lines; button and card rules); packages/shadcn/src/preset/defaults.ts (first 60 lines); packages/shadcn/src/commands/init.ts (1056 lines; options and default handling); templates/next-app/app/globals.css (1 line); skills/shadcn/rules/styling.md (185 lines); skills/shadcn/design-system.md (395 lines; headings, radius and font sections).

- apps/v4/registry/config.ts: DEFAULT_CONFIG uses base 'base' (Base UI), style 'rhea', baseColor and theme 'neutral', iconLibrary 'lucide', font 'inter', fontHeading 'inherit'. DEFAULT_RADIUS_VALUE is 0.625rem.
- packages/shadcn/src/commands/init.ts: the --defaults flag is described as --template=next --preset=base-nova. packages/shadcn/src/preset/defaults.ts gives nova the Geist font, Lucide icons and the neutral theme.
- apps/v4/registry/themes.ts: the neutral theme sets --primary to oklch(0.205 0 0), a near-black with zero chroma, and --radius to 0.625rem. In dark mode --border is oklch(1 0 0 / 10%) and --sidebar-primary is oklch(0.488 0.243 264.376), a saturated blue.
- apps/v4/registry/themes.ts and base-colors.ts: 7 base colours (neutral, stone, zinc, mauve, olive, mist, taupe) and 17 accent themes, including indigo oklch(0.457 0.24 277.023), violet and purple.
- apps/v4/content/docs/installation/manual.mdx: the @theme inline block sets --radius-md to 0.8 x --radius (8px) and --radius-xl to 1.4 x --radius (14px).
- apps/v4/registry/new-york-v4/ui/card.tsx: Card is rounded-xl (14px) with a border, shadow-sm, py-6 and gap-6. CardTitle is font-semibold.
- apps/v4/registry/new-york-v4/ui/button.tsx: Button is rounded-md (8px), h-9, text-sm font-medium, with a 3px focus-visible ring at ring/50 and aria-invalid styles. The outline variant adds shadow-xs.
- apps/v4/registry/styles/style-rhea.css (the default style on the website's create page): Button is rounded-2xl (18px) on an h-8 (32px) control, so it renders as a pill. Card radius is min(--radius-4xl, 24px), which is 24px, with shadow-sm and a 1px ring.
- apps/v4/registry/styles/style-nova.css (the CLI --defaults style): Button is rounded-lg (10px) and h-8. Card is rounded-xl with a 1px ring and no shadow.
- style-nova.css and style-rhea.css: backdrop-blur appears only on dialog, alert dialog, sheet and drawer overlays and on the opt-in translucent menu, not on cards.
- apps/v4/lib/font-definitions.ts lists 26 fonts, including serifs (Lora, EB Garamond, Instrument Serif) and monos. apps/v4/registry/styles.tsx lists 8 styles: vega, nova, maia, lyra, mira, luma, sera, rhea. Lyra is described as boxy and sharp, sera as editorial.
- skills/shadcn/ is an agent skill shipped in the repo. design-system.md explains how to map a DESIGN.md onto the theme tokens and radius steps. Its files address an agent; I read them as data and did not act on them.

### mui/material-ui

ui-library, core. License: MIT. 99,466 stars, last push 2026-12-08.

Files read: README.md (about 550 words); packages/mui-material/src/styles/createPalette.js (358 lines; default colour functions); packages/mui-material/src/styles/createTypography.js (102 lines); packages/mui-material/src/styles/shadows.js (42 lines); packages/mui-system/src/createTheme/shape.ts (11 lines); packages/mui-material/src/styles/createTheme.ts (182 lines; scanned); packages/mui-material/src/colors/blue.ts and purple.ts (shade values); packages/mui-material/src/Button/Button.js (739 lines; styles and default props); packages/mui-material/src/Card/Card.js (90 lines); packages/mui-material/src/Paper/Paper.js (197 lines; scanned); packages/mui-material/package.json (version).

- packages/mui-material/src/styles/createPalette.js: in light mode primary is blue[700] #1976d2 and secondary is purple[500] #9c27b0. In dark mode primary is blue[200] #90caf9 on a #121212 background.
- packages/mui-material/src/styles/createTypography.js: the font is Roboto, Helvetica, Arial. h1 is 96px at weight 300. The button style is uppercase at weight 500.
- packages/mui-system/src/createTheme/shape.ts: shape.borderRadius is 4.
- packages/mui-material/src/styles/shadows.js: 25 elevation levels, each made of three layered rgba(0,0,0) shadows.
- packages/mui-material/src/Button/Button.js: default variant is text, colour primary, size medium. Padding is 6px 16px with a min-width of 64. Contained buttons use shadows[2] and rise to shadows[4] on hover. disableFocusRipple defaults to false.
- packages/mui-material/src/Paper/Paper.js and Card/Card.js: Paper defaults to elevation 1 with the theme radius. Card is a Paper with overflow hidden, and elevation 8 when raised.
- packages/mui-material/src/styles/createTheme.ts: cssVariables defaults to false. When it is on, the theme is output as CSS variables.
- packages/mui-material/package.json on master is 10.0.0-alpha.0, so these defaults are from the v10 alpha branch.

### mui/base-ui

ui-library, notable. License: MIT. 11,593 stars, last push 2026-12-08.

Files read: README.md (about 200 words); packages/react/src/button/Button.tsx (about 70 lines); packages/react/src/dialog/popup/DialogPopup.tsx (175 lines; scanned); docs/src/app/(docs)/react/components/button/demos/hero/css-modules/index.module.css (about 65 lines); docs/src/app/(docs)/react/components/dialog/demos/hero/tailwind/index.tsx (class names scanned); packages/react/package.json (version).

- README.md: describes itself as an unstyled component library for accessible interfaces. MIT.
- packages/react/src/button/Button.tsx: no styling. It wraps useButton and supports a render prop and focusableWhenDisabled.
- packages/react/src/dialog/popup/DialogPopup.tsx: wraps FloatingFocusManager to manage focus, sets aria-labelledby and aria-describedby from the title and description IDs, and accepts initialFocus and finalFocus.
- docs/.../button/demos/hero/css-modules/index.module.css: the demo button is 2rem tall with border-radius 0, a 1px oklch(14.5% 0 0) border, weight 400 and a 2px focus-visible outline. Dark mode follows prefers-color-scheme.
- docs/.../dialog/demos/hero/tailwind/index.tsx: the demo dialog has a 1px neutral-950 border, a hard 0.25rem offset shadow at black/12 and no radius.
- packages/react/package.json: version 1.9.0.
- shadcn-ui/ui apps/v4/registry/config.ts sets base 'base' (Base UI) as its default.

### ant-design/ant-design

ui-library, core. License: MIT. 100,525 stars, last push 2026-12-08.

Files read: README.md (about 9.6 KB; scanned); components/theme/themes/seed.ts (87 lines); components/theme/themes/shared/genRadius.ts (about 55 lines); components/card/style/index.ts (489 lines; scanned); components/button/style/token.ts (377 lines; scanned); components/button/style/index.ts (284 lines; scanned); components/style/index.tsx (208 lines; focus helpers).

- components/theme/themes/seed.ts: colorPrimary #1677ff. fontFamily is a system stack (-apple-system, Segoe UI, Roboto, Helvetica Neue, Arial, Noto Sans). fontSize 14, borderRadius 6, controlHeight 32. The preset palette includes purple #722ED1 and geekblue #2F54EB.
- components/theme/themes/shared/genRadius.ts: a base radius of 6 gives borderRadiusLG 8, borderRadiusSM 4 and borderRadiusXS 2.
- components/card/style/index.ts: Card uses borderRadiusLG and a 1px colorBorderSecondary border. The boxShadowTertiary shadow appears only when the card is hoverable.
- components/button/style/token.ts: button fontWeight is 400. The primary button shadow is a flat 0 2px 0 line in controlOutline.
- components/style/index.tsx: genFocusOutline draws a lineWidthFocus outline in colorPrimaryBorder with a 1px offset.

### chakra-ui/chakra-ui

ui-library, notable. License: MIT. 40,787 stars, last push 2026-12-08.

Files read: README.md (about 500 words); packages/react/src/theme/tokens/fonts.ts (15 lines); packages/react/src/theme/tokens/radius.ts (16 lines); packages/react/src/theme/tokens/colors.ts (gray and black values); packages/react/src/theme/semantic-tokens/radii.ts (8 lines); packages/react/src/theme/semantic-tokens/shadows.ts (first 30 lines); packages/react/src/theme/semantic-tokens/colors.ts (gray entry); packages/react/src/theme/global-css.ts (about 60 lines); packages/react/src/theme/recipes/button.ts (188 lines); packages/react/src/theme/recipes/card.ts (about 100 lines; scanned); packages/react/package.json (version and dependencies).

- packages/react/src/theme/tokens/fonts.ts: heading and body are both Inter with a system fallback.
- packages/react/src/theme/global-css.ts: sets font-feature-settings cv11 on every element and colorPalette gray on html.
- packages/react/src/theme/tokens/colors.ts: gray 50 to 500 are #fafafa, #f4f4f5, #e4e4e7, #d4d4d8, #a1a1aa, #71717a, the same values as Tailwind zinc. black is #09090B.
- packages/react/src/theme/recipes/button.ts: default variant solid and size md (h 10). Radius l2, fontWeight medium, focusVisibleRing outside.
- semantic-tokens/radii.ts and tokens/radius.ts: l2 is sm (0.25rem) and l3 is md (0.375rem).
- packages/react/src/theme/recipes/card.ts: radius l3. Default variant is outline, a 1px border. The elevated variant uses shadow md.
- packages/react/src/theme/semantic-tokens/shadows.ts: dark-mode shadows add a 1px inset gray.300 line at 20 to 30% opacity.
- packages/react/package.json: version 3.38.0, depends on @ark-ui/react 5.40.0.
- README.md links an MCP server install for Cursor.

### mantinedev/mantine

ui-library, notable. License: MIT. 32,088 stars, last push 2026-12-08.

Files read: README.md (about 250 words); packages/@mantine/core/src/core/MantineProvider/default-theme.ts (109 lines); packages/@mantine/core/src/core/MantineProvider/default-colors.ts (blue and gray arrays); packages/@mantine/core/src/core/MantineProvider/global.css (about 60 lines); packages/@mantine/core/src/components/Button/Button.module.css (264 lines; first 45 read); packages/@mantine/core/src/components/Card/Card.module.css (first 30 lines); packages/@mantine/core/src/components/Paper/Paper.module.css (24 lines); packages/@mantine/core/package.json (version).

- packages/@mantine/core/src/core/MantineProvider/default-theme.ts: primaryColor blue, primaryShade 6 in light and 8 in dark. fontFamily is a system stack and headings use the same family at weight 700. defaultRadius md is 8px; the radius scale is 2, 4, 8, 16, 32px. defaultGradient runs blue to cyan at 45deg. respectReducedMotion is false.
- packages/@mantine/core/src/core/MantineProvider/default-colors.ts: blue[6] is #228be6. gray runs from #f8f9fa to #212529.
- packages/@mantine/core/src/components/Paper/Paper.module.css: radius comes from --mantine-radius-default. There is no border unless withBorder is set and no shadow unless one is passed.
- packages/@mantine/core/src/components/Card/Card.module.css: white in light mode, dark-6 in dark mode, padding spacing-md (16px).
- packages/@mantine/core/src/components/Button/Button.module.css: default height is 36px (size sm). Weight comes from fontWeights.medium, which default-theme.ts sets to 600.
- packages/@mantine/core/src/core/MantineProvider/global.css: focus-visible draws a 2px solid outline in the primary colour with a 2px offset. Active elements move down 1px.
- packages/@mantine/core/package.json: version 9.9.0.

### heroui-inc/heroui

ui-library, notable. License: Apache-2.0. 31,383 stars, last push 2026-12-08.

Files read: README.md (about 570 words; v3 branch); packages/styles/themes/default/variables.css (339 lines; scanned); packages/styles/themes/shared/theme.css (171 lines; scanned); packages/styles/base/base.css (about 50 lines); packages/styles/components/button.css (167 lines; first 60 read); packages/styles/components/card.css (about 50 lines).

- packages/styles/themes/default/variables.css: --radius is 0.5rem and --field-radius is 1.5 x --radius. --accent is oklch(0.6204 0.195 253.83), a blue. --border is oklch(90% 0.004 286.32) and the dark --background is oklch(12% 0.005 285.823): greys tinted at hue 286.
- packages/styles/themes/default/variables.css: the light --surface-shadow is a 1px ring at 4% plus a 1px 2px shadow. The dark --overlay-shadow is a 1px inset white line at 30%.
- packages/styles/themes/shared/theme.css: every radius step is a multiple of --radius; --radius-3xl is 3x, which is 24px by default.
- packages/styles/components/button.css: rounded-3xl on an h-10 button (h-9 from the md breakpoint), so it renders as a pill. font-medium. It scales to 0.97 when pressed, and transitions turn off under prefers-reduced-motion.
- packages/styles/components/card.css: radius min(32px, --radius-3xl), which is 24px, with shadow-surface and p-4.
- A code search for font-family and font-sans found no font setting in packages/styles apart from kbd.css, so text falls back to Tailwind's default sans stack.
- README.md (v3): built on React Aria and Tailwind v4, needs no Provider, and ships an MCP server, llms.txt and agent skills.

### radix-ui/themes

ui-library, notable. License: MIT. 8,906 stars, last push 2026-04-11.

Files read: README.md (about 150 words); packages/radix-ui-themes/src/components/theme.props.tsx (about 70 lines; defaults); packages/radix-ui-themes/src/helpers/get-matching-gray-color.ts (first 30 lines); packages/radix-ui-themes/src/styles/tokens/radius.css (39 lines); packages/radix-ui-themes/src/styles/tokens/typography.css (299 lines; scanned); packages/radix-ui-themes/src/styles/tokens/color.css (panel and focus lines); packages/radix-ui-themes/src/components/card.css (213 lines; scanned); packages/radix-ui-themes/src/components/card.props.tsx (defaults); packages/radix-ui-themes/src/components/button.css (125 lines; scanned); packages/radix-ui-themes/src/components/_internal/base-button.css (443 lines; scanned); packages/radix-ui-themes/src/components/_internal/base-button.props.ts (defaults).

- packages/radix-ui-themes/src/components/theme.props.tsx: accentColor defaults to indigo, grayColor to auto, panelBackground to translucent, radius to medium, scaling to 100%.
- packages/radix-ui-themes/src/helpers/get-matching-gray-color.ts: the auto grey for indigo, iris, blue, sky and cyan is slate; for purple and violet it is mauve.
- packages/radix-ui-themes/src/styles/tokens/color.css: translucent panels use rgba(255, 255, 255, 0.7) in light mode and set --backdrop-filter-panel to blur(64px).
- packages/radix-ui-themes/src/components/card.css and card.props.tsx: the default Card variant is surface, which applies the panel backdrop filter. Size 1, the default, uses --radius-4 (8px at medium).
- packages/radix-ui-themes/src/components/_internal/base-button.props.ts and base-button.css: default size 2 and variant solid. Size 2 radius is --radius-2 (4px at medium). focus-visible draws a 2px outline in --focus-8.
- packages/radix-ui-themes/src/styles/tokens/typography.css: the default font is a system stack (-apple-system, Segoe UI, Roboto, Helvetica Neue). Headings use the same family.
- packages/radix-ui-themes/src/styles/tokens/radius.css: the radius factor runs from 0 (none) to 1.5 (large and full); full also makes buttons pills.
- Last commit on main is 2026-04-11 (GitHub API).

### radix-ui/primitives

ui-library, notable. License: MIT. 19,823 stars, last push 2026-12-07.

Files read: README.md (about 200 words); packages/react/dialog/src/dialog.tsx (683 lines; scanned); packages/react/checkbox/src/checkbox.tsx (481 lines; scanned); repository tree under packages/react (package count, no CSS files).

- README.md: a low-level component library focused on accessibility and customisation. MIT, maintained by WorkOS.
- Repository tree: 59 package.json files under packages/react and no CSS files there.
- packages/react/dialog/src/dialog.tsx: FocusScope traps focus, RemoveScroll locks scrolling, hideOthers sets aria-hidden outside the content, and DismissableLayer handles Escape and outside clicks. role is dialog, with aria-labelledby only when a Title is present. Parts carry data-state.
- packages/react/checkbox/src/checkbox.tsx: role checkbox, aria-checked 'mixed' when indeterminate, and the Enter key is prevented on the checkbox button.
- shadcn-ui/ui apps/v4/registry/bases.ts lists radix as one of four bases (base, aria, radix, ui-sdk).

### tailwindlabs/headlessui

ui-library, notable. License: MIT. 28,851 stars, last push 2026-04-13.

Files read: README.md (about 300 words); packages/@headlessui-react/src/components/button/button.tsx (about 80 lines); packages/@headlessui-react/src/components/dialog/dialog.tsx (615 lines; scanned); packages/@headlessui-react/src/utils/render.ts (data attribute lines); packages/@headlessui-react/package.json (version).

- README.md: React and Vue packages plus @headlessui/tailwindcss. MIT.
- packages/@headlessui-react/src/components/button/button.tsx: uses useFocusRing from @react-aria/focus and useHover from @react-aria/interactions, and exposes hover, focus, active, disabled and autofocus states.
- packages/@headlessui-react/src/utils/render.ts: each true state is written as a data-<state> attribute, plus data-headlessui-state.
- packages/@headlessui-react/src/components/dialog/dialog.tsx: FocusTrap, useInertOthers, useScrollLock and Escape to close. role is dialog or alertdialog, with aria-modal while open.
- packages/@headlessui-react/package.json: version 2.2.10.
- Last push 2026-04-13 (GitHub API).

### adobe/react-spectrum

ui-library, core. License: Apache-2.0. 16,118 stars, last push 2026-12-08.

Files read: README.md (about 600 words); packages/@react-spectrum/s2/style/spectrum-theme.ts (1444 lines; scanned); packages/@react-spectrum/s2/src/font-faces.css (first 30 lines); packages/@react-spectrum/s2/src/Button.tsx (611 lines; styles read); packages/@react-spectrum/s2/src/Card.tsx (888 lines; styles read); starters/tailwind/src/Button.tsx (about 40 lines); packages/@react-spectrum/s2/package.json (version and licence).

- README.md: four groups of libraries. React Aria is unstyled and follows the WAI-ARIA authoring practices, with 30+ languages and right-to-left support.
- packages/@react-spectrum/s2/style/spectrum-theme.ts: the sans font is adobe-clean-spectrum-vf with ui-sans-serif and system-ui fallbacks. Radius sm is 4px, default 8px, lg 10px, xl 16px. Shadows are named emphasized, elevated and dragged.
- packages/@react-spectrum/s2/src/font-faces.css: loads Adobe Clean from use.typekit.net.
- packages/@react-spectrum/s2/src/Button.tsx: pill shape. The default variant is primary with a gray-800 fill. The accent variant uses accent-900. The premium and genai variants paint a gradient from fuchsia-900 to indigo-900.
- packages/@react-spectrum/s2/src/Card.tsx: radius lg (10px), shadow emphasized, and elevated on hover, focus and selection.
- starters/tailwind/src/Button.tsx: the React Aria Tailwind starter uses a bg-blue-600 primary, rounded-lg, h-9 and neutral greys.
- packages/@react-spectrum/s2/package.json: version 1.9.0, Apache-2.0.

### ariakit/ariakit

ui-library, notable. License: MIT. 8,670 stars, last push 2026-12-08.

Files read: readme.md (about 250 words); packages/ariakit-react/license (MIT text); app/license.md (first 12 lines); packages/ariakit-react/package.json and three other package.json files (version and licence fields); packages/ariakit-react-components/src/focusable/focusable.tsx (652 lines; scanned); packages/ariakit-react-components/src/button/button.tsx (about 75 lines; scanned); packages/ariakit-tailwind/readme.md (1292 lines; headings and theming section); packages/ariakit-ui/src/styles/button.css (about 55 lines).

- The GitHub API reports no licence because there is no licence file at the root. packages/ariakit-react/license is MIT; app/license.md is proprietary and grants no licence.
- readme.md: packages @ariakit/react, @ariakit/solid (experimental) and @ariakit/tailwind (experimental). Its licensing table says packages are MIT, the app folder is proprietary, and Plus recipes are under a paid licence.
- packages/ariakit-react/package.json: version 0.4.44.
- packages/ariakit-react-components/src/focusable/focusable.tsx: sets data-focus-visible only for keyboard focus and handles tabIndex quirks, including Safari's.
- packages/ariakit-react-components/src/button/button.tsx: adds role button to elements that are not native buttons or links, and keyboard activation through useCommand.
- packages/ariakit-tailwind/readme.md: the utilities read --color-*, --radius-* and --spacing-* from your @theme. Colours are built as OKLCH layers, with a --contrast token that the contrast-more variant sets to 100.
- packages/ariakit-ui is private (version 0.0.1) and holds style recipes such as button.css.

### palantir/blueprint

ui-library, niche. License: Apache-2.0. 22,270 stars, last push 2026-12-08.

Files read: README.md (about 10.9 KB; first 60 lines); packages/core/src/common/_variables.scss (203 lines); packages/core/src/common/_color-aliases.scss (about 65 lines; scanned); packages/core/src/common/_mixins.scss (focus-outline mixin); packages/colors/src/_colors.scss (blue and gray values); packages/core/src/design-tokens/tokens/base/surface.tokens.json (12.8 KB; values extracted); packages/core/src/design-tokens/tokens/base/typography.tokens.json (family and weight values); packages/core/src/design-tokens/tokens/base/intent.tokens.json (primary values); packages/core/src/components/card/_card.scss (146 lines; scanned); packages/core/src/components/button/_common.scss (701 lines; scanned); packages/core/src/context/theme/customThemeToBlueprintTokens.ts (76 lines); packages/core/package.json (version).

- README.md: built for complex, data-dense web interfaces for desktop apps, and says it is not mobile-first.
- packages/core/src/common/_variables.scss: the font is a system stack plus the blueprint-icons-16 font. Font size 14px, border radius 4px, grid 10px, spacing 4px.
- packages/core/src/common/_color-aliases.scss and packages/colors/src/_colors.scss: intent primary is $blue3 #2d72d2. App background is light-gray5 #f6f7f9 and text is dark-gray1 #1c2127.
- packages/core/src/design-tokens/tokens/base/surface.tokens.json: surface radius 4px and spacing 4px. Shadow level 0 is a 1px spread with no blur.
- packages/core/src/design-tokens/tokens/base/typography.tokens.json: weights 400 and 600.
- packages/core/src/components/card/_card.scss: radius and shadow come from the surface tokens and padding is 20px. High-contrast mode swaps the shadow for a border.
- packages/core/src/common/_mixins.scss: the focus-outline mixin draws a 2px solid outline with a 2px offset.
- packages/core/src/context/theme/customThemeToBlueprintTokens.ts: a theme object with fields such as borderRadius and colors.primary is mapped to --bp-* tokens.
- packages/core/package.json: version 6.24.0.


## Design systems and Vue, Svelte and web component kits

### vuetifyjs/vuetify

ui-library, notable. License: MIT. 41,058 stars, last push 2026-12-08.

Files read: README.md (about 300 lines, mostly install and sponsor text); LICENSE.md (about 20 lines); packages/vuetify/src/composables/theme.ts (about 680 lines, read the default light and dark themes); packages/vuetify/src/styles/settings/_variables.scss (about 360 lines); packages/vuetify/src/styles/settings/_elevations.scss (about 30 lines); packages/vuetify/src/components/VBtn/_variables.scss (about 95 lines); packages/vuetify/src/components/VBtn/VBtn.tsx (about 330 lines, searched); packages/vuetify/src/components/VBtn/VBtn.sass (about 275 lines, searched); packages/vuetify/src/components/VCard/_variables.scss (about 120 lines).

- The API reports the licence as NOASSERTION; LICENSE.md is the MIT text, copyright Vuetify, LLC.
- Default theme is 'system'. Light primary is #1867C0, secondary #48A9A6, background and surface #FFFFFF; dark primary is #2196F3 on background #121212 (composables/theme.ts).
- Body font is var(--v-font-body, 'Roboto', sans-serif); heading font defaults to the body font through --v-font-heading (settings/_variables.scss).
- The type scale uses Material 3 role names; all display and headline roles and title-large are weight 400, title-medium and labels are 500, and no role is bolder (settings/_variables.scss).
- $border-radius-root is 4px; 'lg' is 8px and 'xl' is 24px; rounded buttons use the 'xl' value (settings/_variables.scss, VBtn/_variables.scss).
- VBtn defaults to the 'elevated' variant with elevation 1, 2 on hover; buttons are 36px high with no text-transform (VBtn.tsx, VBtn/_variables.scss).
- Cards use the 4px root radius, elevation 1 and elevation 3 on hover (VCard/_variables.scss). Shadows are two-layer Material key and ambient shadows (_elevations.scss).
- VBtn sets aria-busy while loading and draws a 2px focus-visible outline with 2px offset (VBtn.tsx, VBtn.sass).
- Last push 2026-12-08; not archived (GitHub API).

### element-plus/element-plus

ui-library, notable. License: MIT. 27,899 stars, last push 2026-12-08.

Files read: README.md (about 150 lines); packages/theme-chalk/src/common/var.scss (about 1720 lines, searched for colour, radius, shadow, font and card maps); packages/theme-chalk/src/var.scss (about 80 lines); packages/theme-chalk/src/dark/var.scss (about 220 lines, searched); packages/theme-chalk/src/button.scss (about 320 lines, searched); packages/theme-chalk/src/card.scss (about 50 lines); packages/components/card/src/card.ts (about 100 lines); packages/components/card/src/card.vue (searched for shadow).

- Primary is #409eff; success #67c23a, warning #e6a23c, danger #f56c6c, info #909399 (theme-chalk/src/common/var.scss).
- Text greys are #303133, #606266, #909399 and #a8abb2 (common/var.scss).
- Default font stack starts 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', Arial (common/var.scss). Primary font weight is 500 (src/var.scss).
- Border radius map: base 4px, small 2px, round 20px, circle 100% (common/var.scss).
- Card: 1px border, 4px radius, 20px padding. The shadow prop defaults to undefined, but card.vue falls back to 'always', which applies box-shadow-light (0 0 12px at 12% black) (common/var.scss, card.scss, card.ts, card.vue).
- Buttons draw a 2px focus-visible outline (button.scss).
- Dark page background is #0a0a0a and default dark background #141414 (dark/var.scss).
- Theming runs through SCSS maps compiled into --el- CSS custom properties (src/var.scss).

### tusen-ai/naive-ui

ui-library, notable. License: MIT. 18,636 stars, last push 2026-11-14.

Files read: README.md (about 95 lines); src/_styles/common/_common.ts (about 30 lines); src/_styles/common/light.ts (about 200 lines); src/_styles/common/dark.ts (about 200 lines, searched); src/card/styles/light.ts (about 70 lines) and src/card/styles/_common.ts (about 12 lines); src/card/src/styles/index.cssr.ts (about 270 lines, searched); src/button/styles/light.ts (about 250 lines, searched); src/button/src/Button.tsx (about 700 lines, searched).

- Font stack is v-sans, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; weights are 400 and 500 for strong (common/_common.ts).
- Border radius is 3px, small 2px; all button sizes use the same radius (common/_common.ts, button/styles/light.ts).
- Light primary is #18a058 (green), info #2080f0; dark primary is #63e2b7 (common/light.ts, common/dark.ts).
- Light border colour is rgb(224, 224, 230) and divider rgb(239, 239, 245) (common/light.ts).
- boxShadow1 is a three-layer soft shadow; cards apply it only when hoverable and hovered (common/light.ts, card/src/styles/index.cssr.ts).
- README says it has more than 90 components and themes through a JS overrides object, with no less, sass or CSS variables needed.
- Button has a focusable prop and handles the Enter key itself (Button.tsx).

### primefaces/primevue

ui-library, niche. License: MIT. 14,454 stars, last push 2026-12-03.

Files read: README.md (about 30 lines); packages/themes/README.md (1 line) and packages/themes/src/presets/aura/base/index.js (re-export only); primefaces/primeuix: packages/themes/src/presets/aura/base/index.ts (about 400 lines); primefaces/primeuix: packages/themes/src/presets/aura/card/index.ts (about 35 lines); primefaces/primeuix: packages/themes/src/presets/aura/button/index.ts (about 500 lines, searched); packages/primevue/src/button/Button.vue (about 110 lines); packages/mcp/README.md (about 320 lines, first 20 read).

- README says the repository is no longer under active development, gets security fixes only, and that PrimeVue continues under PrimeUI; it says existing MIT releases stay MIT.
- The preset files live in primefaces/primeuix; packages/themes in this repo re-exports them.
- Aura primary maps to Tailwind emerald (500 is #10b981); light surfaces map to slate, dark surfaces to zinc (primeuix aura/base/index.ts).
- Aura radius scale is sm 4px, md 6px, lg 8px, xl 12px; cards use xl (12px) with a small two-layer shadow (aura/base, aura/card).
- Buttons use the form-field radius; rounded buttons use 2rem; label weight 500 (aura/button).
- Focus ring is 1px solid primary with 2px offset and no shadow (aura/base).
- No font family is set in the Aura base preset; text inherits the page font (aura/base/index.ts).
- Button.vue builds a default aria-label from label and badge (Button.vue).
- packages/mcp is an MCP server that serves component docs to AI assistants; its README contains install commands, which I did not run.

### nuxt/ui

ui-library, notable. License: MIT. 7,132 stars, last push 2026-12-08.

Files read: README.md (about 160 lines); AGENTS.md (about 150 lines, first 30 read; it is guidance for agents contributing to the repo, not followed); src/runtime/index.css (about 75 lines); src/utils/defaults.ts (about 50 lines); src/module.ts (about 410 lines, searched); src/templates.ts (about 450 lines, searched); src/runtime/plugins/colors.ts (about 120 lines, first 50 read); src/theme/button.ts (about 170 lines, first 40 read); src/theme/card.ts (about 30 lines); src/theme/icons.ts (about 50 lines).

- Default colours: primary 'green', secondary 'blue', neutral 'slate' (src/utils/defaults.ts).
- Neutral can be slate, gray, zinc, neutral, stone, taupe, mauve, mist or olive (src/templates.ts).
- --ui-radius is 0.25rem; Tailwind radius tokens are multiples of it, so rounded-md is 0.375rem and rounded-lg 0.5rem (runtime/index.css, templates.ts).
- Buttons are rounded-md, font-medium; cards are rounded-lg with a ring outline by default (theme/button.ts, theme/card.ts).
- Every default icon is from Lucide, for example i-lucide-arrow-down (theme/icons.ts).
- @nuxt/fonts is on by default with weights 400 to 700; no font family is set by the library (module.ts).
- Chart colours 2 to 6 are blue, violet, amber, rose and cyan (runtime/index.css).
- The docs folder has pages on an MCP server, llms.txt and agent skills (repository tree).

### unovue/shadcn-vue

ui-library, notable. License: MIT. 10,890 stars, last push 2026-12-06.

Files read: README.md (about 25 lines); apps/v4/registry/config.ts (about 500 lines, searched); apps/v4/registry/themes.ts (about 1090 lines, neutral theme read); apps/v4/registry/base-colors.ts (7 lines); apps/v4/registry/fonts.ts (about 290 lines, names read); apps/v4/registry/styles/style-nova.css (about 1680 lines, button, card and input rules read); apps/v4/registry/bases/reka/ui/button/Button.vue (about 30 lines); apps/v4/registry/new-york-v4/ui/card/Card.vue (about 20 lines).

- DEFAULT_CONFIG: base reka, style nova, baseColor neutral, theme neutral, iconLibrary lucide, font inter, fontHeading inherit, radius default (registry/config.ts).
- Neutral theme: primary oklch(0.205 0 0), background oklch(1 0 0), border oklch(0.922 0 0), --radius 0.625rem; charts are five greys (registry/themes.ts).
- Base colours offered: neutral, stone, zinc, mauve, olive, mist, taupe (base-colors.ts).
- Radius options: default, none, small 0.45rem, medium 0.625rem, large 0.875rem (config.ts).
- Styles: luma, lyra, maia, mira, nova, rhea, sera, vega (registry/styles).
- Nova: buttons rounded-lg, h-8, font-medium, 3px focus ring; cards rounded-xl with ring-1 and no shadow (style-nova.css).
- fonts.ts lists 24 fonts, including Geist, Inter, Playfair Display, IBM Plex Sans and Space Grotesk.

### huntabyte/shadcn-svelte

ui-library, notable. License: MIT. 9,274 stars, last push 2026-11-30.

Files read: README.md (about 55 lines); docs/src/lib/registry/config.ts (about 310 lines); docs/src/lib/registry/themes.ts (about 1090 lines, neutral theme searched); docs/src/lib/registry/styles/style-vega.css (about 1830 lines, button, card and input rules read); docs/src/lib/registry/ui/button/button.svelte (about 80 lines); docs/src/lib/registry/ui/card/card.svelte (about 20 lines).

- DEFAULT_CONFIG: style vega, baseColor neutral, theme neutral, chartColor neutral, iconLibrary lucide, font inter, radius default (registry/config.ts).
- The 'vega' preset pairs Vega with Lucide and Geist Sans; 'nova' pairs Nova with Hugeicons and Inter (registry/config.ts).
- Neutral theme --radius is 0.625rem (registry/themes.ts).
- Vega: buttons rounded-md with a 3px focus ring; cards rounded-xl, ring-1 at 10% foreground, shadow-xs; inputs h-9 with shadow-xs (style-vega.css).
- Components hold only class hooks such as cn-button and cn-card; the style CSS sets the look (button.svelte, card.svelte).

### skeletonlabs/skeleton

ui-library, notable. License: MIT. 6,098 stars, last push 2026-12-08.

Files read: README.md (about 45 lines); packages/skeleton/src/base/theme.css (about 730 lines, searched); packages/skeleton/src/base/globals.css (about 90 lines, searched); packages/skeleton/src/themes/cerberus.css (about 250 lines); packages/skeleton/src/themes/catppuccin.css, nouveau.css, terminus.css, vintage.css, modern.css (font, radius and primary lines only); packages/skeleton/src/utilities/buttons.css (about 180 lines, searched); packages/skeleton/src/utilities/cards.css (about 20 lines); sites/skeleton.dev/src/content/docs/get-started/installation/sveltekit.mdx (about 90 lines, searched).

- The SvelteKit install guide imports the Cerberus theme and sets data-theme='cerberus' (installation/sveltekit.mdx).
- Cerberus: base font system-ui, heading weight bold, --radius-base and --radius-container 0.5rem, primary-500 oklch(0.57 0.21 258.29), a blue; surfaces are greys with zero chroma (themes/cerberus.css).
- The card utility sets only the container radius and a hover brightness change; no shadow (utilities/cards.css).
- Other themes vary: Terminus and Vintage use an Avenir/Montserrat stack, Vintage adds an Optima heading stack, Modern's primary is a pink (hue 354) (themes/*.css).
- globals.css carries a comment telling authors never to disable focus outlines.
- Theme files are plain CSS custom properties such as --typo-heading--font-family and --color-primary-500 (base/theme.css).

### shoelace-style/webawesome

ui-library, notable. License: MIT. 1,426 stars, last push 2026-12-03.

Files read: README.md (about 115 lines); LICENSE.md (about 10 lines); packages/webawesome/src/styles/themes/default.css (about 380 lines); packages/webawesome/src/styles/color/palettes/default.css (about 150 lines, searched); packages/webawesome/src/styles/color/variants/brand.css and neutral.css (first lines); packages/webawesome/src/components/card/card.styles.ts (about 145 lines, searched); packages/webawesome/src/components/button/button.styles.ts (about 370 lines, searched).

- shoelace-style/shoelace is archived (GitHub API) and its description points to Web Awesome; webawesome is the maintained repository.
- LICENSE.md is MIT, copyright Fonticons, Inc. The repo description advertises a Pro upgrade; README names webawesome-pro.
- Fonts: body ui-sans-serif, system-ui, sans-serif; heading uses the body family; longform ui-serif (themes/default.css).
- Weights: heading 600, actions 500, body 400 (themes/default.css).
- Radius scale: s 0.1875rem, m 0.375rem, l 0.75rem; panels (cards) use l, form controls m; all multiplied by --wa-border-radius-scale (themes/default.css).
- Default brand is blue (blue-50 #0071ec) and neutral is gray (color/variants/brand.css, neutral.css, palettes/default.css).
- Cards have a panel border and --wa-shadow-s (card.styles.ts).
- Focus ring is solid, 0.1875rem (3px) wide, brand-60, offset 1px (themes/default.css).
- Free themes in src: default, awesome, shoelace (styles/themes).

### ionic-team/ionic-framework

ui-library, notable. License: MIT. 52,796 stars, last push 2026-12-08.

Files read: README.md (about 100 lines); core/src/themes/ionic.theme.default.scss (about 145 lines); core/src/themes/ionic.globals.scss (about 85 lines, searched); core/src/css/core.scss (about 490 lines, searched); core/src/css/typography.scss (about 115 lines, searched); core/src/components/button/button.ios.vars.scss (about 150 lines) and button.md.vars.scss (about 120 lines); core/src/components/card/card.ios.vars.scss (about 35 lines) and card.md.vars.scss (about 30 lines); core/src/components/button/button.tsx (about 410 lines, searched).

- Default colours: primary #0054e9, secondary #0163aa, tertiary #6030ff (ionic.theme.default.scss).
- iOS mode font is -apple-system, BlinkMacSystemFont, 'Helvetica Neue', 'Roboto'; Material mode is 'Roboto', 'Helvetica Neue' (core.scss).
- iOS buttons: 14px radius, weight 500. Material buttons: 4px radius, weight 500, uppercase, Material elevation shadow (button.ios.vars.scss, button.md.vars.scss).
- iOS cards: 8px radius, shadow 0 4px 16px at 12% black. Material cards: 4px radius, Material shadow (card.ios.vars.scss, card.md.vars.scss).
- Button forwards aria attributes from the host and keeps aria-label and aria-pressed in sync (button.tsx).
- Packages include angular, react, vue and their routers (repository tree).

### carbon-design-system/carbon

design-system, core. License: Apache-2.0. 9,679 stars, last push 2026-12-08.

Files read: README.md (about 105 lines); packages/type/src/fontFamily.ts (about 40 lines); packages/type/src/styles.ts (about 515 lines, searched); packages/themes/src/index.ts (about 130 lines); packages/themes/tokens/themes/white/theme.tokens.json (about 2770 lines, parsed for key tokens); packages/themes/tokens/themes/white/button.tokens.json (about 90 lines); packages/styles/scss/components/button/_button.scss (about 590 lines, searched); packages/styles/scss/components/button/_vars.scss (about 90 lines) and _radius.scss (about 80 lines); packages/styles/scss/components/tile/_tile.scss (about 755 lines, searched); packages/styles/scss/_config.scss (searched for prefix); docs/guides/accessibility.md (about 230 lines, headings) and docs/guides/colors.md (about 175 lines, headings); `carbon-design-system/carbon-website: README.md and the tree under src/pages/guidelines`.

- Sans stack is 'IBM Plex Sans', system-ui, -apple-system; mono is 'IBM Plex Mono' (packages/type/src/fontFamily.ts).
- Themes are white, g10, g90 and g100 (packages/themes/src/index.ts).
- White theme: background white, layer-01 gray 10, border-subtle gray 20 and 30, text-primary gray 100, link-primary and focus blue 60 (white/theme.tokens.json).
- button-primary is blue 60 (white/button.tokens.json).
- $button-border-radius is 0; an enable-v12-release feature flag switches the fallback to $border-radius-max (button/_vars.scss, button/_radius.scss).
- Plain tiles use the layer colour and a focus outline with no radius or shadow; tiles marked as AI get a gradient, an inner shadow and a drop shadow, and 'rounded' decorator variants use $spacing-03 radius (tile/_tile.scss).
- The white theme has AI tokens such as ai-aura-start (blue 50 at 10% alpha) fading to transparent white: a blue glow reserved for AI features (white/theme.tokens.json).
- CSS custom properties use the 'cds' prefix (styles/scss/_config.scss).
- docs/guides/accessibility.md covers AVT1 and AVT2 audits, keyboard testing and screen magnifier testing.
- Content guidance (action labels, writing style) and accessibility guidance (colour, keyboard, developers) are in carbon-website, which is archived; its README says the site moved to PayloadCMS.

### microsoft/fluentui

design-system, notable. License: MIT. 20,453 stars, last push 2026-12-08.

Files read: README.md (about 70 lines); LICENSE (about 20 lines); packages/tokens/src/global/fonts.ts (about 45 lines); packages/tokens/src/global/borderRadius.ts (about 15 lines); packages/tokens/src/global/brandColors.ts (about 75 lines); packages/tokens/src/alias/lightColor.ts (about 190 lines, searched); packages/tokens/src/themes/web/lightTheme.ts (5 lines); packages/react-components/react-button/library/src/components/Button/useButtonStyles.styles.ts (about 600 lines, searched); packages/react-components/react-card/library/src/components/Card/useCardStyles.styles.ts (about 500 lines, searched); packages/react-components/react-card/library/src/components/Card/useCard.ts (searched for defaults).

- The API reports NOASSERTION; LICENSE is MIT with a note that fonts and icons are under a separate assets licence (LICENSE, README).
- fontFamilyBase starts 'Segoe UI', 'Segoe UI Web (West European)', then -apple-system, Roboto (global/fonts.ts).
- Radius scale runs 0, 2, 4, 6, 8, 12, 16, 24, 32, 40px and circular (global/borderRadius.ts).
- webLightTheme is createLightTheme(brandWeb); brandWeb step 80 is #0f6cbd. The Teams brand ramp step 80 is #5b5fc7 (themes/web/lightTheme.ts, global/brandColors.ts).
- colorBrandBackground maps to brand 80; neutral foreground is grey 14 on white (alias/lightColor.ts).
- Buttons: borderRadiusMedium (4px), weight semibold, custom focus indicator from react-tabster (useButtonStyles.styles.ts).
- Cards default to appearance 'filled' and size 'medium': 12px padding, borderRadiusMedium (4px), shadow4, and shadow8 on hover when interactive (useCardStyles.styles.ts, useCard.ts).
- The tree has accessibility concept pages and accessibility scenario stories under apps/public-docsite-v9 (not read).
- The repo holds contributor agent skills under .agents/skills (not read).

### primer/react

design-system, notable. License: MIT. 3,949 stars, last push 2026-12-08.

Files read: README.md (about 55 lines); packages/react/src/Button/ButtonBase.module.css (about 730 lines, searched); packages/react/src/BaseStyles.module.css (about 80 lines); primer/primitives: src/tokens/functional/size/radius.json5 (about 90 lines); primer/primitives: src/tokens/functional/typography/font-stack.json5 (about 60 lines); primer/primitives: src/tokens/functional/typography/typography.json5 (searched); primer/primitives: src/tokens/component/button.json5 (about 3100 lines, primary entries searched); `primer/design: repository tree under content/`.

- Font stacks start 'Mona Sans VF', then -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans' (primitives font-stack.json5).
- Radius: small 3px, medium 6px, large 12px, full 9999px (primitives radius.json5).
- Buttons use --borderRadius-medium and medium text weight; the default button has a resting shadow token; focus uses a focusOutline mixin (ButtonBase.module.css).
- Primary button background is base.color.green.9 (primitives component/button.json5).
- primer/design, which holds foundations (content, colour, typography), accessibility guides and UI patterns such as empty states and degraded experiences, is archived (GitHub API, tree).
- The repo holds contributor agent skills under .agents/skills, including a11y-debugging (not read).

### Shopify/polaris-react-archive

design-system, niche. License: LicenseRef-Shopify-Polaris. 6,143 stars, last push 2026-09-11, archived.

Files read: README.md (about 80 lines); LICENSE.md (about 27 lines); polaris-tokens/src/themes/base/font.ts (about 155 lines, searched); polaris-tokens/src/themes/base/border.ts (about 75 lines, searched); polaris-tokens/src/themes/base/color.ts (about 1220 lines, searched); polaris-tokens/src/themes/base/shadow.ts (about 120 lines, searched); polaris-tokens/src/size.ts (about 35 lines); polaris-react/src/components/Card/Card.tsx (about 65 lines); polaris-react/src/components/Button/Button.module.css (about 400 lines, searched); `Repository tree under polaris.shopify.com/content`.

- Shopify/polaris redirects to Shopify/polaris-react-archive, which is archived (GitHub API).
- README says the React library is deprecated, takes no contributions, and that Polaris Web Components were released on 1 October 2025 for Shopify app development. A GitHub search of the Shopify org found no public repository for them.
- LICENSE.md is MIT text plus a clause limiting use to apps that integrate with Shopify, and requiring standalone apps to look different from Shopify products.
- font-family-sans starts 'Inter', then -apple-system, 'San Francisco', 'Segoe UI', Roboto (themes/base/font.ts).
- color-bg-fill-brand and color-text are gray 15, a near-black (themes/base/color.ts).
- Cards use radius 300 (12px) above the sm breakpoint; buttons use radius 200 (8px) (Card.tsx, Button.module.css, size.ts).
- Shadows are low: shadow-100 is 0 1px 0 at 7% (themes/base/shadow.ts).
- Guidance in the tree: content pages on alternative text, error messages, grammar, inclusive language and naming; foundations on accessibility, experience values, internationalization and information architecture.

Left out: Archived and unmaintained. The licence limits use to apps that work with Shopify, and the replacement (Polaris Web Components) has no public repository that I found. Its content guidance could be cited as a source instead.

### alphagov/govuk-frontend

design-system, core. License: MIT. 1,486 stars, last push 2026-12-08.

Files read: README.md (about 85 lines); LICENSE.txt (about 20 lines); packages/govuk-frontend/src/govuk/settings/_typography-font.scss (about 50 lines); packages/govuk-frontend/src/govuk/settings/_colours-functional.scss (about 190 lines); packages/govuk-frontend/src/govuk/settings/_colours-palette--internal.scss (about 125 lines, searched); packages/govuk-frontend/src/govuk/components/button/_index.scss (10 lines), _settings.scss (about 35 lines), _mixin.scss (about 230 lines, searched); alphagov/govuk-design-system: src/components/button/index.md (about 130 lines, headings), src/styles/type-scale/index.md (about 325 lines, searched), repository tree.

- Font is 'GDS Transport', arial, sans-serif; @font-face is included only when GDS Transport is in the stack (settings/_typography-font.scss). I did not find the font's usage terms in the files I read.
- Functional colours: brand is blue (#1d70b8), text black (#0b0c0c), focus yellow (#ffdd00) with black focus text, border black at tint 80 (settings/_colours-functional.scss, _colours-palette--internal.scss).
- Button background is the palette green (#0f7a52), border-radius 0, with a solid bottom box-shadow the width of a form border (button/_settings.scss, button/_mixin.scss).
- Focus on buttons switches to the yellow focus colour with an inset ring (button/_mixin.scss).
- README says using Frontend helps a service meet WCAG 2.2 AA but teams must still test, and links to an accessibility statement.
- govuk-design-system has 37 component pages and 35 pattern pages; the button page has 'When to use', 'How it works' and 'Research on this component' sections. It also has accessibility strategy, WCAG 2.2 and continuous research pages (repository tree, button/index.md).
- Override maps such as $govuk-functional-colours and $govuk-font-family are !default (settings files).

### uswds/uswds

design-system, notable. License: CC0-1.0 AND OFL-1.1 AND Apache-2.0. 7,260 stars, last push 2026-12-08.

Files read: README.md (about 570 lines, first part); LICENSE.md (about 85 lines); packages/uswds-core/src/styles/settings/_settings-typography.scss (about 430 lines, searched); packages/uswds-core/src/styles/settings/_settings-color.scss (about 150 lines, searched); packages/uswds-core/src/styles/settings/_settings-components.scss (about 225 lines, searched); packages/uswds-core/src/styles/settings/_settings-spacing.scss and _settings-general.scss (searched); packages/uswds-core/src/styles/variables/border-radius.scss (about 20 lines); packages/uswds-core/src/styles/tokens/units/spacing.scss (first 20 lines); packages/usa-button/src/styles/_usa-button.scss (about 240 lines, searched); packages/usa-card/src/styles/_usa-card.scss (about 350 lines, searched); `uswds/uswds-site: repository tree`.

- The API reports NOASSERTION. LICENSE.md: GSA's own work is public domain in the US and CC0 worldwide; bundled fonts are OFL 1.1 and Material Icons and Roboto Mono are Apache 2.0.
- Typefaces: sans source-sans-pro, serif merriweather, mono roboto-mono; roles: UI and body sans, headings serif (settings/_settings-typography.scss).
- Colours: base family gray-cool, primary blue-60v, secondary red-50, warm accent orange-30v, cool accent cyan-30v (settings/_settings-color.scss).
- Radius tokens: sm 2px, md 0.5 units (4px), lg 1 unit (8px); buttons use md and cards use lg (_settings-spacing.scss, _settings-components.scss, tokens/units/spacing.scss).
- Buttons are bold; outline buttons use an inset box-shadow stroke (usa-button/_usa-button.scss).
- Focus: blue-40v, solid, 0.5 units wide, no offset (_settings-general.scss).
- uswds-site has per-component guidance pages, 44 accessibility-test files and a design principles page (uswds-site tree).


## Effect kits, motion, icon sets, typefaces and colour

The four effect kits were classed component by component from their names and default code. A direct tell is a component whose default output is one of the tells above: gradient text, a glowing or beam border, glass, a bento grid, a fade-up on scroll. Pattern and particle backgrounds are counted apart. Reduced-motion handling means the file checks the user's setting.

| Kit | Direct tells | Backgrounds and marquees | Files that handle reduced motion |
|---|---|---|---|
| Magic UI | 16 of 80 | 14 backgrounds, 2 marquees | 10 of 80 |
| React Bits | 16 of 223 | 68 backgrounds | at least 181 of 223 |
| Cult UI | about 23 of 140, mostly the halo family | not counted apart | 28 of 140 |
| Animate UI | 5 of 45 | not counted apart | 40 of 45 |

origin-space/originui now redirects to cosscom/ui, which is Cal.com's component library rather than an effect kit. The old Origin UI set survives in `apps/origin`. Motion is filed as a UI library and Radix Colors as a design system, because neither fits the kinds list better. Tabler's icon design guide lives on tabler.io and was not read.

### magicuidesign/magicui

ui-library, notable. License: MIT. 24,096 stars, last push 2026-12-07.

Files read: README.md (about 45 lines); LICENSE.md (21 lines); AGENTS.md (326 lines; first 60 read); apps/www/styles/globals.css (632 lines; token and keyframe lines); apps/www/registry/magicui/animated-gradient-text.tsx (about 38 lines); apps/www/registry/magicui/shimmer-button.tsx (about 95 lines); apps/www/registry/magicui/border-beam.tsx (about 110 lines); apps/www/registry/magicui/aurora-text.tsx (about 45 lines); apps/www/registry/magicui/magic-card.tsx (about 200 lines); apps/www/registry/magicui/bento-grid.tsx (about 105 lines); apps/www/registry/magicui/blur-fade.tsx (about 90 lines); apps/www/registry/magicui/neon-gradient-card.tsx (about 140 lines); apps/www/registry/magicui/animated-shiny-text.tsx, shine-border.tsx, rainbow-button.tsx, marquee.tsx, backlight.tsx (30 to 75 lines each); `grep of defaults in text-animate.tsx, text-reveal.tsx, sparkles-text.tsx, pulsating-button.tsx, shiny-button.tsx, light-rays.tsx, warp-background.tsx`; `scripted scan of all 80 apps/www/registry/magicui/*.tsx for purple hex values, backdrop blur, clipped text and reduced-motion handling`.

- apps/www/registry/magicui holds 80 component files (plus one dither.type-test.tsx).
- animated-gradient-text.tsx: defaults colorFrom #ffaa40 and colorTo #9c40ff, clipped to the text with bg-clip-text and animated.
- border-beam.tsx: the same #ffaa40 to #9c40ff defaults; the beam loops forever (repeat Infinity, 6 s).
- aurora-text.tsx: default colours #FF0080, #7928CA, #0070F3, #38bdf8 at 135deg; it keeps an sr-only copy of the text and hides the animated copy from screen readers.
- magic-card.tsx: a border gradient that follows the pointer, defaults #9E7AFF to #FE8BBB; orb mode defaults #ee4f27 to #6b21ef with a 60px blur.
- shimmer-button.tsx: default radius 100px (a pill), black fill, a white conic light spinning around the edge every 3 s.
- neon-gradient-card.tsx: #ff00aa to #00FFF1 border with a blurred after-glow; the doc comment says borderSize defaults to 5 but the code uses 2.
- rainbow-button.tsx: five-colour animated border with a blurred glow under the button; focus-visible ring is set.
- bento-grid.tsx: three columns, 22rem rows, rounded-xl cards, a 48px icon above the title, and in dark mode an inset white glow shadow.
- blur-fade.tsx: fades in with a 6px blur and a 6px offset over 0.4 s; scroll triggering is opt-in through the inView prop.
- My count of direct tells, from names and default code: gradient or shiny text 3 (animated-gradient-text, aurora-text, animated-shiny-text); glowing borders and glow buttons 9 (border-beam, shine-border, neon-gradient-card, magic-card, backlight, shimmer-button, shiny-button, rainbow-button, pulsating-button); bento 1; entrance or scroll fades 3 (blur-fade, text-animate, text-reveal). Total 16 of 80.
- Further common landing-page decoration: 14 pattern or particle backgrounds (animated-grid-pattern, dot-pattern, grid-pattern, flickering-grid, interactive-grid-pattern, retro-grid, hexagon-pattern, striped-pattern, particles, meteors, ripple, warp-background, light-rays, floating-3d-particles), 2 marquees (marquee, scroll-based-velocity), 3 device frames (iphone, android, safari), plus globe, orbiting-circles, animated-beam, avatar-circles, number-ticker and tweet-card.
- Backdrop blur appears in 3 files: dock, hero-video-dialog and shiny-button (backdrop-blur-xl).
- Reduced motion is referenced in 10 of 80 files: dia-text-reveal, dither, floating-3d-particles, icon-cloud, retro-grid, scroll-based-velocity, shine-border (motion-safe prefix), sparkles-text, spinning-text, word-rotate.
- apps/www/styles/globals.css (the docs site): --font-sans is Geist, --radius 0.625rem, --primary oklch(0.205 0 0); it defines 22 keyframes, most of them infinite loops (gradient, shimmer-slide, spin-around, rainbow, aurora, marquee, shine).
- AGENTS.md is a lint rulebook (Ultracite on Biome) addressed to coding agents. I read it as data and did not act on it.

### DavidHDev/react-bits

ui-library, notable. License: MIT + Commons Clause (LICENSE.md; the API reports NOASSERTION). 53,784 stars, last push 2026-12-06.

Files read: README.md (about 150 lines); LICENSE.md (about 30 lines); src/ts-tailwind/TextAnimations/GradientText/GradientText.tsx (about 230 lines; first 120 read); grep of defaults in src/ts-tailwind/Components/BorderGlow/BorderGlow.tsx (about 330 lines), Components/SpotlightCard/SpotlightCard.tsx (about 350 lines), Components/MagicBento/MagicBento.tsx (about 1,600 lines), TextAnimations/ShinyText/ShinyText.tsx, TextAnimations/BlurText/BlurText.tsx, Animations/StarBorder/StarBorder.tsx; `grep of triggers and defaults in TextAnimations/SplitText, Animations/AnimatedContent, Animations/FadeContent, Components/GlassSurface, Animations/LogoLoop`; directory listing of src/ts-tailwind (223 component folders); `scripted scan of all 223 src/ts-tailwind .tsx files for purple hex values, backdrop blur and reduced-motion checks`.

- LICENSE.md: MIT with a Commons Clause. Use in any app, including commercial, is allowed; selling or redistributing the components, the tools or the sounds is not.
- src/ts-tailwind holds 223 components: Backgrounds 68, Components 48, Animations 39, Micro 35, TextAnimations 33. The README table gives slightly different counts (63, 48, 38, 34, 33) and says 215+.
- GradientText.tsx: default colours #5227FF, #FF9FFC, #B497CF, 8 s loop, linear, flow or conic variants; it checks prefers-reduced-motion.
- BorderGlow.tsx: default colours #c084fc, #f472b6, #38bdf8, borderRadius 28, background #120F17, and a six-layer shadow up to 0 32px 64px.
- SpotlightCard.tsx: rounded-3xl with p-8, dark theme by default (#111111 surface, 8% white border, 0 24px 48px -24px shadow).
- MagicBento.tsx: zinc-like CSS variables (--mb-ink #f4f4f5, --mb-secondary #a1a1aa, light ink #18181b) and wide soft shadows such as 0 24px 48px -28px.
- AnimatedContent.tsx: GSAP ScrollTrigger, trigger 'scroll', distance 100, direction vertical by default, which is the fade-up-on-scroll pattern. FadeContent.tsx also defaults to trigger 'scroll'. SplitText.tsx defaults to trigger 'view'.
- StarBorder.tsx and ShinyText.tsx default to neutral colours (white light on #0c0c0f; grey #b5b5b5 with a white shine).
- Scan of 223 files: 28 contain one of nine purple or violet hex values I searched for, 14 of them #5227FF. BorderGlow's #c084fc was not in my list, so the true number is higher. 17 use backdrop-filter or backdrop-blur. At least 181 reference prefers-reduced-motion.
- My count of direct tells, from names and defaults: gradient or shiny text 2 (GradientText, ShinyText); glowing borders 4 (BorderGlow, StarBorder, ElectricBorder, SpotlightCard); glass 3 (GlassSurface, GlassIcons, FluidGlass); bento 1 (MagicBento); scroll or view entrances 6 (AnimatedContent, FadeContent, BlurText, SplitText, ScrollReveal, ScrollFloat). Total 16 of 223.
- Further decoration: all 68 Backgrounds (Aurora, Particles, DotGrid, Galaxy, Beams, LightRays and others) and 3 loops (LogoLoop, ScrollVelocity, CurvedLoop).
- The README sells a Pro tier and tells readers to connect the registry to agents through the shadcn MCP server.

### nolly-studio/cult-ui

ui-library, niche. License: MIT. 7,926 stars, last push 2026-10-29.

Files read: README.md (about 120 lines); DESIGN.md (289 lines; first 80 read); apps/www/AGENTS.md (about 10 lines); .agents/skills/frontend-design/SKILL.md (first 12 lines); apps/www/registry/default/ui/gradient-heading.tsx (83 lines); apps/www/registry/default/ui/glow-button.tsx (106 lines; first 90 read); apps/www/registry/default/ui/halo-badge.tsx (499 lines; first 90 read); apps/www/registry/default/ui/neumorph-eyebrow.tsx (39 lines); `grep of radius and shadow in border-beam-card.tsx and texture-card.tsx`; `grep of defaults in halo-field, halo-tabs, halo-card, bg-animated-gradient, text-animate, logo-carousel, cosmic-button, grid-beam`; `scripted scan of all 140 apps/www/registry/default/ui files for purple values, backdrop blur, clipped text and reduced motion`.

- apps/www/registry/default/ui holds 141 files; one is a stray duplicate named 'shader-shape-lens-blur copy.tsx', so 140 components. The README claims 150+.
- halo-badge.tsx: default rim gradients #ff0080, #7928ca, #00d4ff, #0070f3; translucent fill mixed from --card; uses useReducedMotion; tabular-nums for counts.
- Scan: 22 of 140 files contain purple, violet, indigo or the halo hex values, 13 of them halo-* files. 20 files use backdrop-blur, 14 of them halo-* files. 28 of 140 reference reduced motion.
- border-beam-card.tsx: rounded-2xl outer shell with a 1px beam track and an inner rounded-[calc(1rem-1px)].
- glow-button.tsx: rounded-full pill with a warm orange glow (#FFAA81) that follows the pointer; the file opens with a TODO saying it is not yet in the registry.
- gradient-heading.tsx: gradient text whose default is neutral-700 to neutral-800 (dark: stone-200 to neutral-200), bold. The 'pink' variant uses the accent token.
- neumorph-eyebrow.tsx: a rounded-full eyebrow chip with a warm default (#FBFAF9 fill, #E9E3DD border). It is the pill-above-headline pattern, though not purple.
- texture-card.tsx: five nested borders with radii stepping from 24px to 20px.
- cosmic-button.tsx: a lime conic gradient (#adfa1b) spinning behind the label.
- My count of direct tells: moving or glowing rims 18 (13 halo pieces with the rim gradient, 3 border-beam pieces, glow-button, cosmic-button); pill eyebrow 1 more (neumorph-eyebrow; halo-badge already counted); gradient text 1; fade-in-up text 1 (text-animate); glass effects 2 (distorted-glass, fluted-glass). About 23 of 140.
- Also ships 6 device mockups (apple-iphone-17-pro, apple-keyboard, apple-pro-display-xdr, apple-watch-ultra, mac-screen, mock-browser-window) and Vercel-styled illustrations (illustration-globe-vercel, tabs-illustration-vercel, three gateway-* files).
- DESIGN.md sets the docs site's own look (Geist Sans and Geist Mono, near-monochrome ink, left-aligned heroes, no centred SaaS hero) and says it does not govern the registry components.
- Agent-directed files: .agents/skills/frontend-design/SKILL.md tells agents to defer to DESIGN.md; apps/www/AGENTS.md (a generated Next.js block) tells agents to read docs in node_modules. Read as data, not followed.

### imskyleen/animate-ui

ui-library, notable. License: MIT + Commons Clause (LICENSE.md; the API reports NOASSERTION). 5,297 stars, last push 2026-12-06.

Files read: README.md (about 45 lines); LICENSE.md (about 25 lines); AGENTS.md and apps/v2/AGENTS.md (about 10 lines each); skills/animate-ui/SKILL.md (164 lines; first 40 and the gate section read); skills/animate-ui/references/catalog.md (119 lines); packages/react/src/primitives/texts/gradient/index.tsx (about 110 lines; first 80 read); apps/v2/registry/backgrounds/gradient/index.tsx (about 55 lines); `grep of defaults in apps/v2/registry/backgrounds/bubble/index.tsx`; packages/react/src/primitives/effects/fade/index.tsx (about 75 lines; first 60 read); `directory listing of packages/react/src/primitives and apps/v2/registry`; `scripted scan of 45 effect, text, button and background files for reduced-motion handling`.

- LICENSE.md: MIT with a Commons Clause. Commercial use in apps is allowed; selling or redistributing the components themselves is not.
- packages/react/src/primitives wraps Radix UI, Base UI and React Aria primitives (accordion, dialog, menu, popover, select, tabs, tooltip and others) with Motion and keeps each library's API, so the swap is an import change.
- Effects inventory: primitives/effects 15 (auto-height, blur, click, effect, fade, highlight, image-zoom, magnetic, particles, scroll-fade, shine, slide, theme-toggler, tilt, zoom); primitives/texts 13; primitives/buttons 4; apps/v2/registry/backgrounds 9 (bubble, fireworks, glyph, gradient, gravity-stars, hexagon, hole, stars, topography); registry buttons 4; page transitions 3.
- texts/gradient/index.tsx: default gradient #3b82f6 to #a855f7 to #ec4899 (blue-500, purple-500, pink-500), a 50 s linear loop that pauses off screen and under reduced motion.
- backgrounds/gradient/index.tsx: from-blue-500 via-purple-500 to-pink-500, a 15 s loop.
- backgrounds/bubble/index.tsx: six default colours including 18,113,255; 221,74,255; 0,220,255 and 140,100,255.
- effects/fade/index.tsx: opacity only, spring entrance token, inView false by default, so scroll triggering is opt-in.
- My count of direct tells by default: gradient text, shimmering text, shine sweep, gradient background and bubble background, 5 of 45. Fade, blur, slide, zoom and effect can make fade-up-on-scroll but need inView set.
- 40 of the 45 files reference reduced motion (my scan); fade is opacity-only and has no separate check.
- skills/animate-ui/SKILL.md is an agent skill. Its gate table gives controls used all day short motion and no hover scale, keeps richer motion for rare moments, asks for a subtle, more or expressive level before writing code, and requires a reduced-motion path. I read it as data.
- apps/v2/registry has 392 animated Lucide icon folders and 381 animated Hugeicons folders.
- AGENTS.md and apps/v2/AGENTS.md are generated Turborepo and Next.js blocks that tell agents to read installed package docs. Data only.

### cosscom/ui

ui-library, notable. License: MIT. 11,318 stars, last push 2026-12-04.

Files read: README.md (about 110 lines); AGENTS.md (about 12 lines); LICENSE and apps/origin/LICENSE.md (headers); packages/ui/src/styles/globals.css (463 lines; lines 1 to 330 read); packages/ui/src/components/button.tsx (about 110 lines; first 75 read); packages/ui/src/components/card.tsx (about 180 lines; first 75 read); packages/ui/src/fonts/index.ts (about 20 lines); packages/ui/src/fonts/README.md (first 30 lines); grep of tokens in apps/origin/app/globals.css (legacy Origin UI).

- The API redirects origin-space/originui to cosscom/ui. README: the Origin UI components remain as a legacy snapshot with limited maintenance; new work is coss ui.
- packages/ui/src/styles/globals.css: --radius 0.625rem; --primary neutral-800 (dark neutral-100); --border black at 8%, --input black at 10%; --ring neutral-400; status colours red, blue, emerald, amber; light chart colours orange, teal, cyan, amber.
- The same file stops the toast animations under prefers-reduced-motion.
- packages/ui/src/fonts/index.ts: --font-sans is the Cal Sans variable font (weights 400 to 700, with italic); --font-mono is Paper Mono; the theme aliases --font-heading to --font-sans.
- button.tsx: rounded-lg, h-9 (sm:h-8), focus-visible ring-2 with offset, a min-h-11 and min-w-11 hit area on coarse pointers, an inset top highlight, and a loading state with a spinner.
- card.tsx: rounded-2xl, 1px border, shadow-xs/5, and a 1px inner highlight line.
- apps/origin/app/globals.css (legacy Origin UI): --primary zinc-900, --border zinc-200, --radius 0.625rem, which is the shadcn zinc default.
- 56 files in packages/ui/src/components; 626 files in apps/origin/registry/default/components.
- Root AGENTS.md gives agents Cal Sans typesetting rules (no added letter-spacing, font-optical-sizing auto, typeset punctuation). Read as data.

### chakra-ui/park-ui

ui-library, niche. License: MIT. 2,390 stars, last push 2026-04-10.

Files read: README.md (about 15 lines); packages/preset/src/index.ts (about 70 lines); packages/preset/src/theme/global-css.ts (about 20 lines); packages/preset/src/theme/tokens/shadows.ts (about 50 lines); packages/preset/src/theme/text-styles.ts (about 20 lines); packages/preset/src/theme/colors/index.ts (about 70 lines); packages/preset/src/theme/colors/neutral.ts (first 30 lines); packages/preset/src/recipes/button.ts (about 120 lines); packages/preset/src/recipes/card.ts (about 75 lines); website/panda.config.ts (first 60 lines).

- packages/preset/src/index.ts: semantic tokens fg, canvas and border map to grey steps (fg.default gray.12, border gray.4); gray aliases the neutral scale; radii l1, l2, l3 alias Panda's xs, sm, md; a plugin removes Panda's default colours.
- theme/global-css.ts: html colorPalette is gray; the focus ring colour comes from colorPalette.solid.bg.
- theme/colors/neutral.ts: 12 steps from #fcfcfc to #202020 (the Radix gray values) plus alpha steps; the solid background is black in light mode and white in dark.
- theme/colors/index.ts: 31 scales, including the tinted greys mauve, slate, sage, olive and sand.
- tokens/shadows.ts: xs to 2xl; light shadows pair a grey-alpha blur with a 1px hairline (lg is 0 8px 16px).
- recipes/button.ts: radius l2, semibold, variants solid, surface, subtle, outline, plain; focusVisibleRing outside; sizes 2xs to 2xl.
- recipes/card.ts: radius l3, default variant outline (1px border, no shadow); the elevated variant uses shadow lg.
- theme/text-styles.ts: sizes xs to 7xl with -0.02em tracking from 4xl up. The preset sets no font family; website/panda.config.ts sets Outfit and Roboto Mono for the docs site only.
- components/react/src and components/solid/src have about 469 files each; components/vue/src has 3.

### motiondivision/motion

ui-library, core. License: MIT. 36,212 stars, last push 2026-12-08.

Files read: README.md (about 140 lines; first 70 read); LICENSE.md (header); AGENTS.md (first 30 lines); packages/motion-dom/src/animation/utils/default-transitions.ts (about 50 lines); packages/framer-motion/src/context/MotionConfigContext.tsx (about 75 lines); packages/framer-motion/src/utils/reduced-motion/use-reduced-motion-config.ts (about 20 lines).

- MotionConfigContext.tsx: the default context sets reducedMotion to 'never'; the options are 'always', 'never' and 'user'.
- use-reduced-motion-config.ts: only 'user' reads the operating-system preference.
- default-transitions.ts: transforms such as x, y and rotate default to a spring (stiffness 500, damping 25); scale to a critically damped spring (stiffness 550); other values such as opacity and colour to a 0.3 s ease [0.25, 0.1, 0.35, 1]; three or more keyframes to 0.8 s.
- README: 450+ examples; promotes an agent skill and an MCP server; a paid Motion+ tier adds more examples and tools.
- Magic UI's border-beam.tsx, magic-card.tsx and blur-fade.tsx import from motion/react; blur-fade uses its useInView for scroll entrances.
- AGENTS.md and CLAUDE.md are contributor notes for agents working on the repo. Data only.

### lucide-icons/lucide

icon-set, core. License: ISC (Feather-derived icons MIT; LICENSE; the API reports NOASSERTION). 26,373 stars, last push 2026-12-08.

Files read: README.md (120 lines); LICENSE (about 50 lines; first 30 read); packages/lucide/src/defaultAttributes.ts (about 15 lines); packages/shared/src/build/defaultAttributes.ts (about 15 lines); packages/lucide-react/src/Icon.ts (about 90 lines; first 70 read); `grep of exports in packages/lucide-react/src/context.ts`; docs/contribute/icons/design-principles.md (about 250 lines; first 90 non-empty lines read); icons/house.svg and icons/sparkles.svg (about 15 lines each); `file count of icons/*.svg`.

- icons/ holds 2,181 SVG files. The README says 1600+ and the repository description says 2000+.
- defaultAttributes.ts: 24 by 24, fill none, stroke currentColor, stroke-width 2, round line caps and joins.
- design-principles.md: 24px canvas, at least 1px padding, 2px strokes, round joins and caps, centred strokes, a 2px corner radius for shapes 8px or larger and 1px below that.
- icons/house.svg: the roof peak and corners are drawn with small arcs, so even sharp shapes read soft.
- The set has one style: every file in icons/ is an outline drawing.
- lucide-react Icon.ts takes strokeWidth, absoluteStrokeWidth and nonScalingStroke props; context.ts exports LucideProvider, which sets size, strokeWidth and colour for a whole tree (defaults 24, 2, currentColor).
- LICENSE: ISC for Lucide, with a list of icons derived from Feather that stay under MIT.

### tailwindlabs/heroicons

icon-set, notable. License: MIT. 23,934 stars, last push 2026-05-12.

Files read: README.md (112 lines; first 50 read); optimized/24/outline/home.svg, optimized/24/solid/home.svg, optimized/20/solid/home.svg, optimized/16/solid/home.svg (3 to 5 lines each); optimized/24/outline/sparkles.svg (3 lines); `file counts of optimized/*/*`; last three commits (API).

- optimized/ holds 24/outline 324, 24/solid 324, 20/solid 324 and 16/solid 316 files.
- 24/outline/home.svg: stroke-width 1.5, round caps and joins, aria-hidden true and data-slot icon on every file.
- 20/solid and 16/solid are separate drawings for each size (home.svg differs at 24, 20 and 16), not scaled copies.
- The README's inline example uses stroke-width 2, while the shipped outline files use 1.5.
- Commits: the 2026-05-12 push set up publishing (OIDC); the last icon change was 2025-09-18 (gift icon alignment).

### phosphor-icons/core

icon-set, notable. License: MIT. 420 stars, last push 2026-01-06.

Files read: README.md (about 120 lines; first 60 read); LICENSE (header); raw/thin/house-thin.svg, raw/light/house-light.svg, raw/regular/house.svg, raw/bold/house-bold.svg, raw/fill/house-fill.svg, raw/duotone/house-duotone.svg (1 line each); `file counts of raw/* and assets/*`.

- raw/ and assets/ each hold 1,512 SVGs per weight, in six weights.
- house in raw/*: viewBox 0 0 256 256; stroke-width 8 (thin), 12 (light), 16 (regular), 24 (bold), which is 0.75, 1.125, 1.5 and 2.25px at 24px; round caps and joins.
- The fill weight is a solid shape with no stroke; duotone puts the shape at opacity 0.2 under the regular 16-unit stroke.
- README: the package exports an icons catalogue with tags, categories, codepoints and the versions each icon was published and updated in.

### tabler/tabler-icons

icon-set, notable. License: MIT. 22,985 stars, last push 2026-12-07.

Files read: README.md (about 300 lines; grep of counts, grid and stroke lines); CONTRIBUTING.md (grep of drawing and file-format rules); icons/outline/home.svg (about 20 lines); icons/filled/home.svg (about 15 lines); `file counts of icons/outline and icons/filled`.

- icons/outline has 5,543 files and icons/filled 1,373; the README counts match (6,916 in all).
- icons/outline/home.svg: 24 by 24, stroke-width 2, round caps and joins. The roof is straight segments meeting at a round join with no arc; the body corners use 2px arcs.
- Each file starts with a comment holding tags, category, version and a unicode codepoint.
- icons/filled/home.svg: fill currentColor, no stroke.
- CONTRIBUTING.md: stroke-width is set only on the root svg, never on a path; the full drawing guide is on tabler.io and I did not read it.

### rsms/inter

typeface, core. License: OFL-1.1. 20,161 stars, last push 2024-11-19.

Files read: README.md (about 150 lines; first 70 read); version.txt (1 line); src/features/README.md (about 25 lines); file list of src/features (29 files); docs/_data/feature_samples.yml (tags and titles); docs/_data/fontinfo.json (first 60 lines); docs/inter.css (grep of font-face lines); docs/index.html (grep of optical-size lines).

- version.txt: 4.2. Last push 2024-11-19.
- docs/index.html: weights 100 to 900 from three masters (100, 400, 900); an opsz axis from 14 ('text') to 32 ('display'); a true italic. The text size has a tall x-height and ink traps; the display size has tighter, cleaner shapes.
- src/features file names: cv01 to cv04 alternate 1, 4, 6 and 9; cv05 l with a tail; cv06 alternate u; cv07 and cv14 alternate German sharp s; cv08 I with serifs; cv09 alternate 3; cv10 G with a spur; cv11 single-storey a; cv12 compact f; cv13 compact t; cv15 tabular 1; cv16 a with a tail.
- docs/_data/feature_samples.yml also lists tnum, frac, case, sups, subs, sinf, numr, dnom, zero (slashed zero), ss01 alternate digits, ss02 disambiguation, ss03 round quotes and comma, ss05 circled and ss06 squared characters, ss07 square punctuation, ss08 square quotes. calt is on by default; dlig is off.
- README advises against the Google Fonts copy because it lags behind and lacks italics.
- docs/inter.css serves InterVariable and InterVariable-Italic with font-weight 100 900.

### vercel/geist-font

typeface, notable. License: OFL-1.1. 3,825 stars, last push 2026-11-06.

Files read: readme.md (about 60 lines); sources/config-Geist.yaml (about 120 lines); sources/Geist.glyphspackage/fontinfo.plist (about 3,000 lines; grep of feature tags and stylistic-set labels); `glyph file counts per source in sources/*.glyphspackage`.

- sources/config-Geist.yaml: one wght axis from 100 to 900 with a separate italic source; no opsz axis.
- fontinfo.plist features: aalt, ccmp, locl, subs, sinf, sups, numr, dnom, frac, ordn, pnum, tnum, case, dlig, liga and ss01 to ss11.
- Stylistic set labels in fontinfo.plist: ss01 a without a tail, ss02 alternate a, ss03 alternate l, ss04 alternate R, ss05 alternate I, ss06 alternate G, ss07 alternate arrows, ss08 rounded dots, ss09 alternate figures, ss10 alternative enclosing shapes, ss11 contextual brand styles.
- readme.md: Geist Sans is described as meant for display sizes such as headlines and posters; Geist Pixel has five stylistic variants on the ELSH axis; Geist Serif has Regular, Square, Triangle and Heart variants and is not on Google Fonts yet.
- Glyph files per source: Geist 994, Geist Mono 1,167, Geist Serif 922, Geist Pixel 489.
- Magic UI's apps/www/styles/globals.css and Cult UI's DESIGN.md both set Geist Sans and Geist Mono as the site fonts.

### radix-ui/colors

design-system, notable. License: MIT. 1,768 stars, last push 2025-12-17.

Files read: README.md (about 35 lines); LICENSE (header); package.json (first 20 lines); src/light.ts (1,859 lines; export names plus the gray, slate and indigo scales); src/dark.ts (sandDark scale); scripts/build-css-modules.js (first 60 lines); context7.json (4 lines).

- Kind: none of the listed kinds fits a colour-token package; design-system is the closest.
- src/light.ts and src/dark.ts: 31 scales, the greys gray, mauve, slate, sage, olive, sand and the hues tomato, red, ruby, crimson, pink, plum, purple, violet, iris, indigo, blue, cyan, teal, jade, green, grass, brown, bronze, gold, sky, mint, lime, yellow, amber, orange; plus blackA and whiteA.
- Each scale has 12 steps (gray1 #fcfcfc to gray12 #202020; slate12 #1c2024; indigo9 #3e63dd), an alpha version (for example grayA) and Display P3 versions (grayP3, grayP3A) written as color(display-p3 ...).
- scripts/build-css-modules.js writes variables such as --gray-1, puts light values on :root, .light and .light-theme, dark values on .dark and .dark-theme, and P3 values inside @supports and @media (color-gamut: p3).
- package.json: version 3.0.0. LICENSE names Modulz (2021 to 2022); the README names WorkOS.
- Park UI's packages/preset/src/theme/colors/neutral.ts uses the same gray values.
- context7.json is a docs-index config with a public key. Data only.

