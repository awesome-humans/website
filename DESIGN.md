# Design

These rules set how awesome-humans.net looks. They're canonical for the look: follow them when you change the theme, a template override, or a shared page. [`pages/stylesheets/awesome-humans.css`](pages/stylesheets/awesome-humans.css) holds every value as an `--ah-*` custom property, so this file names tokens and never repeats a value. To change a value, change it in the stylesheet. To change a rule, change it here in the same pull request.

The brand is crisp and technical: a reference you trust because every claim is cited.

## Colour

- **Build the page from neutrals.** Set `--ah-ink` on `--ah-bg`. Use `--ah-surface` for the metadata strip, `--ah-code` for code blocks, and `--ah-line` for hairline borders. A border that has a meaning takes that meaning's colour: a state chip's border takes its state's colour, a house note's takes `--ah-house`, and a preview note's takes `--ah-muted`.
- **Green is the one brand hue.** `--ah-brand` is for links, the fresh state, the hero kicker, and the full stop that ends the hero's heading. A button is `--ah-ink` on `--ah-bg` inside a hairline, and turns `--ah-brand` on hover: no button has a brand fill. Text on a brand fill, where the theme draws one, is `--ah-on-brand`. `--ah-brand` also tints the hero's heads under the pointer. `--ah-brand-mark` is for the logo, the focus ring, and large graphics only.
- **Each section has one accent.** An ecosystem's section takes its own token, such as `--ah-dotnet`, and every other page takes `--ah-brand`. `overrides/partials/head.js` sets it from the URL, as `--ah-eco`.
- **The accent fills the header bar and tints the page.** The bar is `--ah-header-bg` with `--ah-header-ink` on it: the accent itself in light mode, and the accent mixed into `--ah-bg` in dark mode. The accent also tints `--ah-bg`, `--ah-surface`, and `--ah-raised`, faintly in light mode and fainter still in dark mode. Code blocks keep the plain `--ah-code`, because the syntax colours are set against it.
- **Otherwise the accent appears in four places only:** the tick under the page title, the active navigation link, the ecosystem chip, and an ecosystem card. A card takes it on its top rule, its border on hover and focus, its link label, and the wash behind it. Never use an ecosystem colour for any other link, for body text, or for the logo.
- **States always have a word as well as a colour.** `--ah-house` marks a house profile's opinions and the ageing state. `--ah-stale` marks stale content and "Before" code. Each has a `-tint` token, such as `--ah-house-tint`, for the background behind it.

## Diagrams

- **Each lane takes a lane token:** `--ah-lane-sources`, `--ah-lane-research`, `--ah-lane-opinions`, or `--ah-lane-reports`. Draw a solid bar in the lane's colour, and a band of the same colour mixed faintly into `--ah-bg`.
- **Lane colours never mark a gate or a state.** In a diagram, `--ah-brand` marks the CI gate and the outcome the agents work towards, and `--ah-house` marks the owner's gate. Ecosystem accents never appear in a diagram.
- **Never set a label in a lane colour.** Labels are `--ah-ink` or `--ah-muted`, and a subtitle takes `--ah-ink-2` in light mode, where muted reads too faint. A gate's label takes its gate's colour: `--ah-house` or `--ah-brand`.

## Type

- **Use Geist for everything read,** from the hero to small print, through `--ah-font-sans`. Headings are weight 600 with slight negative tracking. The home page's hero heading is the one display size, `--ah-display`, tightly tracked, in two tones: its second phrase in `--ah-muted`. Body text is weight 400, at `--ah-text-body`. Tables, admonitions, and details take `--ah-text-small`, and the navigation and table of contents `--ah-text-nav`. The content column runs wide on a large screen so the widest diagram fits, so cap the measure where prose stands alone: the hero's text, and prose beside a diagram.
- **Use Geist Mono for everything machine-shaped,** through `--ah-font-mono`: code, chips, and uppercase labels.
- **Serve the fonts from `pages/assets/fonts/`.** Don't load them from a font CDN. The site serves upstream Geist and Geist Mono, not a Nerd Font build, because the patch adds only icon glyphs and the site's icons are SVG.

## Space and shape

- **Space on the one scale,** from `--ah-space-1` to `--ah-space-12`, in even steps. The header bar's insets are the one exception: `--ah-header-gap` and `--ah-header-inset` are in rem, so they grow with the root as the page's grid and sidebar do, and the logo stays lined up with the sidebar on a wide screen.
- **Keep corners tight.** Use `--ah-radius-xs` for chips, and `--ah-radius-sm` for code, cards, notes, and buttons. Only the header's pill is round, with `--ah-radius-pill`. The hero has no box, so it has no corners.
- **Keep the home page in an inner page's column.** It hides its table of contents, and keeps the space the table takes, `--ah-toc-space` or `--ah-toc-space-wide` by width, so its content lines up with every other page's.
- **Build structure from borders, not shadows.** Use `--ah-hairline` borders on `--ah-line`. Only two heavier rules exist. `--ah-tick` draws the tick under the page title, a card's top rule, and the left edge of a house or preview note. `--ah-stripe` draws the focus ring.
- **The header bar is the one element with a shadow.** It lifts off the page with `--ah-header-shadow`, which is deeper in dark mode because a light shadow doesn't show on a near-black page. Nothing else casts a shadow. Each line of the hero's heading and introduction has `--ah-bg` behind it, with a soft edge drawn as a `box-shadow`, which hides the heads round the text and lifts nothing. The search button's key hint draws its hairline with an inset `box-shadow`, which is a border, not a shadow.

## Logo and icons

- **The logo is the cited human:** a person inside square brackets, which reads as both a citation and code. Use [`pages/assets/brand/mark-cited-human.svg`](pages/assets/brand/mark-cited-human.svg) in `--ah-brand-mark`, beside the name in Geist 600.
- **On the header bar, reverse the mark out in white,** in both themes. Its green would disappear on the green bar of a page outside an ecosystem.
- **Use Zensical's bundled Lucide icons** (`lucide/...`) at 16px to 20px in `--ah-ink-2`, stroke style only. The header's repository link is the one exception: it shows Git's own logo, `fontawesome/brands/git-alt`, which `zensical.toml` sets as `icon.repo`. The mark's brackets can appear as the literal text `[ ]` in the hero kicker. Don't build other icons from them.

## Header

- **Where the theme shows tabs, they sit in the header bar,** beside the home link, with no row under it. The bar is `--ah-header-height` tall, and doesn't swap the site name for the page's title on scroll. Below that width the theme's drawer holds the navigation.
- **The mark and the name are one link to the home page,** which is marked as the current page there. It stands in for a Home tab. The drawer keeps its Home entry.
- **One pill marks the current page's tab.** It's `--ah-header-pill`, a flat, faint tint of the bar's ink, inside a hairline of `--ah-header-line`, with no blur or shadow. The tint is as strong as the tab's text allows at 4.5:1 on every accent, which is too faint to mark the page alone. So the hairline has a contrast of 3:1 or better against the bar, and the current tab is set at weight 600. The pill is as wide as the tab's padded box, and moves nothing.
- **The bar has one pill, and it glides to the link under the pointer, or with keyboard focus, and back.** The home link and the tabs share it, so it glides between them as it does from tab to tab. While it's away, weight 600 still marks the current tab. It's cut at the edge of the tab list where a tab is scrolled out of view, so it never covers the home link or the buttons, and it's whole on its way to and from the home link. The focus ring draws around the pill. In forced colours, the current tab keeps a thick outline, and the link under the pointer has a thin one.
- **The home link takes the pill, and never keeps it.** On hover and keyboard focus the pill goes round the mark and the name, with `--ah-header-gap` at each end. The home link is the brand and not one of the tabs, so on the home page no pill rests, and nothing in the bar marks the page but `aria-current`, for assistive technology.
- **The repository link shows the whole name,** and is as wide as the longest repository's name on every page, ending at `--ah-header-inset`. The tabs scroll to make room for it.
- **The search box and the light and dark toggle stay put from page to page.** Anything that only some pages show, such as the house picker, sits on the tabs' side of the toggle, so the tabs give up the room. Where a scrollbar takes width, a page too short to scroll insets the bar's right side by that width, so they sit where they do beside one.

## Imagery

- **The site shows no photographs,** and [AGENTS.md](AGENTS.md) forbids committing a portrait. Credit people by name and link their work instead.
- **No stock imagery or illustrations.** The only images are the mark, each ecosystem's own logo, from [`pages/assets/ecosystems/`](pages/assets/ecosystems), and the hero's heads.
- **The hero's heads are nobody.** [`pages/assets/brand/heads.svg`](pages/assets/brand/heads.svg) holds plain shapes drawn for this site: a head and its hair, with no eyes, nose, or mouth. Never draw one from a person or a photograph. Keep the outlines varied, so the heads read as a crowd and not as one repeated icon. Split them evenly between outlines often read as women's and as men's, though hair settles nobody's gender and the heads stand for no one. Use each outline about equally often, keep copies of one at least 140px apart, counting a mirrored head as a copy and measuring across the tile's edges, and keep lookalikes from sitting side by side. About one head in eight is bald, spread out so that no two are neighbours, and not all of them masculine. With no hair to give it a shape, a bald head has slightly stronger skin, with an edge and ears, and stays as quiet as the rest.
- **Only three things draw a gradient:** the hero's scattered heads, the glow along the header bar as its colour fades, and an ecosystem card's wash, a diagonal fade of its accent, faint enough that the card's text and link keep a contrast of 4.5:1 or better. No other surface takes one.
- **The hero's scattered heads are the one texture.** They stand upright and spread evenly, with no rows, clumps, or gaps that draw the eye. At rest the texture is drawn in `--ah-heads`, just darker than a hairline, with the skin fainter than the hair, behind the home page's hero only. It runs the window's full width, from under the header bar, `--ah-hero-reach` above the hero, to a full-width hairline, and fades out from its centre towards the window's edges. Under a hovering pointer, the fade drifts a little towards it, and the heads within `--ah-light-radius` of it light in `--ah-heads-lit`, brand mixed into the resting head's colour, as one soft round group that fades out to the edge. It's the texture's one other colour, and no other surface takes it. Gradients colour both, masked to the heads, and a browser that can't mask them shows no texture. No part of a head shows behind the heading or the introduction, between their lines, or against a letter. The clear space follows each line, so the heads come close beside a short one.
- **Show an ecosystem's logo as its owner supplies it,** on its card and under its section's title. Never draw it smaller than the stylesheet's `.ah-eco-logo` size, and swap to its `-dark` copy in dark mode when it has one.

## Interaction

- **Animate only colour and border changes on hover,** and keep the transition short. Nothing but the header's fade animates on load, and the stylesheet turns transitions off under `prefers-reduced-motion`. There are four exceptions:
  - **Header pill:** it glides from the current tab to the link under the pointer or with focus, taking its width, in about 0.3 seconds, with no overshoot, and glides back. When its target changes on the way, it turns from where it is. On the home page it fades in on the first link and out on leaving. It never moves on load, or on a return to the page, and under `prefers-reduced-motion` it changes place at once.
  - **Header bar fade:** arriving from a page whose header bar had another colour, the bar fades from that colour into this one's, on load, with a faint glow, `--ah-header-glow-fade`, along its bottom edge on the way. Only the bar's colour moves, its labels and the page change at once, and nothing moves under `prefers-reduced-motion`.
  - **Card wash:** a linked ecosystem card's wash fades in on hover and keyboard focus.
  - **Hero heads:** the scattered heads answer a hovering pointer. Their fade drifts a little towards the pointer, eased, and the heads near the pointer light as one group that follows it. When the pointer leaves the heads or the window, or the page scrolls them away from it, the light fades out where it is, in about half a second, and it fades in again where the pointer returns. A touch screen, and a reader who asks for reduced motion, see only the heads at rest, their fade centred.
- **Show focus as a solid `--ah-brand-mark` outline,** as thick as `--ah-stripe` and set slightly off the element, at a contrast of 3:1 or better on every surface in both themes. On the header bar, where the mark's green falls below 3:1, every control takes a `--ah-header-ink` outline instead, the house picker included. The home link and the tabs draw that outline just inside their edges, because the tab list clips anything outside it.
- **Follow the system's colour scheme, with a manual toggle.** Light mode is Zensical's `default` scheme, and dark mode is its `slate` scheme. The root follows the reader's choice too, so the window's scrollbar matches the page: a `--ah-muted` thumb on a `--ah-surface` track, at the system's width. No space is reserved for it on a page that doesn't scroll, so the header bar and the footer run the window's full width.

## Content in the interface

- **Use sentence case** for headings, buttons, and navigation. Ecosystem names keep their own casing: .NET, C#, F#, Kubernetes, Rust, and TypeScript.
- **Set identifiers in a chip or code,** in lowercase mono: source IDs such as `andrew-lock`, targets such as `net10.0`, and skill names. Never title-case them.
- **No emoji** in content or the interface.

For everything else about prose, see [Writing style](pages/conventions/writing-style.md).
