# Dekodia AB website concept

A responsive, single-page website concept for a B2B binary decoding and protocol engineering studio. It uses plain HTML, CSS, and JavaScript; the hero network and byte visualization are rendered in canvas without a 3D library.

Section 01, Research, sits right after the hero. It introduces bitmap-GA and links to its own page in `bitmap-GA/`, which reuses this stylesheet and script. The section's figure (FIG. 02) is a live schematic drawn by the second block in `script.js`. A single-bit-flip search evolves a 16×10 bitmap toward a planted circle and square. Next to it, random search runs on the same number of evaluations as a budget-matched null. The generator is seeded, so every visit replays the same runs. With reduced motion, the figure shows the finished run instead. The bitmap-GA page shows the same figure in its hero as FIG. 01.

The section also links to `bitmap-ga-engine/`, a page about the engine under bitmap-GA and the nine registered studies of its defaults. That page reuses this stylesheet and the bitmap-GA one. Its hero figure, a seeded compact GA with convergence restarts, is drawn by its own `engine.js`. The bitmap-GA page links to it from its engine thread and its closing section. Each page folder has a README that lists its sources.

Section 03, How we work, carries FIG. 03, a packet inspector built in HTML and driven by the last block in `script.js`. It shows a made-up 30-byte audio packet as hex next to a tree of its fields. Pointing at a byte or focusing a field highlights that field's bytes and decodes them in the readout. The last two bytes are a real CRC-16/CCITT-FALSE of the 28 before them. While the figure is on screen and nobody has used it, it steps through the fields every 2.4 s. With reduced motion it stays on `sample_rate`.

## Shared look

All three pages take their colours, fonts and page furniture from this folder's `styles.css` and `script.js`.

- Colours. The dark theme is the default. The top of `styles.css` defines every colour as a variable: the blue accent, the cyan and warm triples, the semantic `--ink`, `--paper`, `--muted` and so on, and one `--g-RRGGBB` triple for each neutral grey, named after its dark-theme value. The `[data-theme="light"]` block redefines them, and a copy of it inside `@media (scripting: none) and (prefers-color-scheme: light)` does the same for visitors without JavaScript; change both together. The text greys have the same contrast against the light page as they have against the dark page in the dark theme. Figure panels stay dark in both themes.
- Theme toggle. A page follows the system's light or dark setting until the visitor uses the 0/1 switch in the top bar. The switch sets `data-theme` on `<html>` and stores the choice in `localStorage` under `dk-theme`; from then on the stored choice wins. A short script in each page's `<head>` applies the theme before the first paint.
- Reading progress and section rail. A row of bit cells along the top fills as the page is read. On screens at least 1100 px wide, a rail at the right edge marks the current section and shows the progress in binary. When the current section's label would reach into the content column, as it does below roughly 1,500 to 1,700 px depending on the label's length, the rail shows only the marker; hovering the rail still shows the labels. The rail is hidden from screen readers, because the nav already lists the sections.
- Fonts. JetBrains Mono and Space Grotesk, self-hosted in `fonts/` with their SIL Open Font License texts. The files are the variable WOFF2 subsets Google Fonts serves: latin and latin-ext for both, and Greek for JetBrains Mono, which the engine page needs for λ. A browser downloads a subset only when a page uses a character in its range. Each page preloads the two latin files. The pages make no third-party requests.
- Fallback fonts. Until the web fonts arrive, text is set in local Arial or Liberation Sans and in Courier New or Liberation Mono, through the `Space Grotesk Fallback` and `JetBrains Mono Fallback` faces at the top of `styles.css`. Their `size-adjust` and ascent, descent and line-gap overrides match the web fonts' metrics, so lines do not rewrap or move when the swap happens. The values were measured from the font files with fontTools.
- Without JavaScript. The page follows the system's light or dark setting, the theme switch, the live figures (the FIG. 02 bitmap search and the two research-page hero figures) and the inspector hint are hidden, the packet inspector shows its static sample_rate reading with its field buttons disabled, and the sections are shown without the fade-in. These rules use the `scripting` media feature (Chrome 120, Firefox 113 and Safari 17 or later); older browsers without JavaScript get the dark theme.

## Preview

Open `index.html` directly in a browser, or serve this folder with any static file server. There is no build step or dependency installation.

The three pages were last checked in current Firefox, Chromium and WebKit (Safari's engine), at 1280 and 390 px wide, in both themes and with JavaScript turned off.

## Before publishing

This is concept copy based on the short company description provided. Confirm the service descriptions before publishing. The contact button in `index.html` writes to leslaw.wilk@dekodia.com.
