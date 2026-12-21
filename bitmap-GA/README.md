# bitmap-GA website

A static page describing the bitmap-GA research sandbox, part of the Dekodia site. It loads the root `../styles.css` and `../script.js`, so it shares the Dekodia look (the dark and light themes, the theme toggle, the reading progress bar and the section rail) and the animated bitmap-search figure, shown here as FIG. 01 in the hero. The root `README.md` describes the shared parts. There is no build step.

## Preview

Open `index.html` in a browser, or serve the repository root with any static file server (for example `python3 -m http.server` run from the root) and open `/bitmap-GA/`. Serving only this folder breaks the `../` links.

## Files

| file | what it is |
|---|---|
| `index.html` | the whole page: hero with the live figure, what the sandbox is and its house method, five research threads, recurring laws, caveats and refutations, reproduction note |
| `styles.css` | page-only additions on top of `../styles.css`: larger body text, thread rows, the laws band, the caveats table. Its colours use the root theme variables, so both themes apply |
| `../styles.css`, `../script.js`, `../fonts/`, `../favicon.svg` | shared with the root Dekodia page |
| `README.md` | this file: the source selection below |

## Source selection

The copy was written from these documents in the `bitmap-GA/` folder of the private research repository it began in. Figures were checked against the source text, and where a later study superseded an earlier headline, the later figure is used.

| page section | sources |
|---|---|
| Hero, intro strip, "What it is", house method | `README.md` (entry point, framework summary, cross-cutting lessons), `REPORT-usage-and-comparison.md` (executive summary) |
| Forgetting thread | `README.md` §1 (established findings and refutations) |
| Hybrid mask thread, caveats | `README-hybrid.md` (summary, "What the arc established"), `PREREG-regularised.md` (the −0.0335 reversal at n = 64), `README-basic.md` ("The honest-N finding", 30-seed table, which cites `PREREG-honest-n-30.md`) |
| Retina and XOR thread | `README-retina.md` (design table, verdict, XOR section) |
| Basic-algorithm thread | `README-basic.md` (summary, "What the arc established") |
| Elite re-evaluation thread | `PAPER-elite-reevaluation.md` (abstract), `README.md` lesson 6 |
| Recurring laws | `README.md` "Cross-cutting lessons", with the scope notes it carries |
| Honest-N table | `REPORT-usage-and-comparison.md` §2.2 for the committed and 10-seed figures; `README-basic.md` for the 30-seed figures, which the page uses |
| Refutations | `README.md` §1 "Refuted here", `README-basic.md` |
| Licence line | `LICENSE` (proprietary, copyright holder named there) |

Deliberately left out: source code, `results/` logs and plots (gitignored there), pre-registration documents beyond the figures cited above, the internal plans and handoff notes (`PLAN-*`, `HANDOFF*`, `NOTE-*`), the LaTeX draft, and the external fact-check files.

## Keeping it in sync

When a result changes in the source docs, update the matching card and the caveats table together. The page keeps the qualifications the source documents carry, so edits should narrow claims rather than drop them.
