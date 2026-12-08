# UI kits and design systems: reading notes

Notes behind the UI kits area, written on 2026-12-08. Research agents read each library through the GitHub API: the README, then the files that set the default look (the theme or token file, the base styles, two or three core components). Nothing was cloned, installed or run. Large files were searched for the key values rather than read line by line, and each "Files read" line says which.

Each library was judged against the tells of a generated interface that the design sources agree on: Inter or the system sans everywhere, an indigo or violet primary, zinc or slate neutrals with one accent, large radius with soft wide shadows, glass panels, icon-in-a-tinted-square feature cards, a pill badge over the headline and fade-up on every section. The question for each library is how far its defaults push toward that look, and what to change first.

Evidence is `none` for every entry in this area. These libraries make no claim to avoid generic output, so there is nothing of that kind to test.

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

