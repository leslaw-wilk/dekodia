# bitmap-ga-engine website

A static page about bitmap-ga-engine, the engine under bitmap-GA, and the nine registered studies of its defaults. It is part of the Dekodia site. It loads the root `../styles.css` and `../script.js`, then `../bitmap-GA/styles.css`, so it shares the look of the bitmap-GA page, including both themes, the toggle and the section rail. Its own `styles.css` and `engine.js` add what only this page needs. There is no build step.

## Preview

Serve the repository root with any static file server (for example `python3 -m http.server` run from the root) and open `/bitmap-ga-engine/`. Opening `index.html` directly also works. Serving only this folder breaks the `../` links.

## Files

| file | what it is |
|---|---|
| `index.html` | the whole page: hero with the live figure, what the engine is, how a study is registered, the nine studies with a glossary and FIG. 02, the advice by task family, caveats, lineage |
| `styles.css` | page-only additions: the frequency-vector figure, the glossary, the FIG. 02 ratio plot, the advice cards, the closing button row |
| `engine.js` | FIG. 01, described below |
| `../styles.css`, `../script.js`, `../bitmap-GA/styles.css`, `../fonts/`, `../favicon.svg` | shared with the root and bitmap-GA pages |
| `README.md` | this file |

## The figures

FIG. 01 is a compact GA on 32-bit OneMax with convergence restarts. Each bar is one bit's probability of being 1. Each generation samples two genomes and moves every bit where they differ by 1/K toward the winner. When every probability has converged and the best result has not improved, K doubles and the probabilities restart from 1/2, keeping the champion. The row under the bars is the champion.

The generator is seeded (mulberry32, seed 20261226). Every visit replays the same run: two restarts (K 4 → 8 → 16), then the optimum at 528 evaluations. With reduced motion the figure shows that final state at once. The animation runs only while the figure is on screen. The figure is a schematic of the restart rule, not the engine's code, and the page labels it so.

FIG. 02, at the head of the studies, is static HTML and CSS. Each row is the headline cost ratio its study reports, the first-named configuration's ERT or mean evaluations divided by the second's, drawn as a range on a log axis from 0.04 to 2.5. Blue ranges lie below 0.91, grey ones overlap the band from 0.91 to 1.10, and warm ones lie above 1.10. Study 01 gives counts, not a ratio, so its row is text. The caption says the rows are not comparable effect sizes, because their tasks, budgets and baselines differ. Each position in `index.html` is a percentage of the axis: `100 × (log10 r − log10 0.04) / (log10 2.5 − log10 0.04)`.

## Source selection

The copy was written from these documents in the `bitmap-ga-engine` repository. Every number on the page was checked against them.

| page section | sources |
|---|---|
| Hero, "What it is" | `README.md` (introduction, contents), the `ConvergenceRestartCGA` docstring in `bitmap_ga.py` |
| Method | `README.md` "Strict experiments" and the registration rules at the head of "Registered studies" |
| Studies 01 to 05 (baselines-v1, k-restart-v1, reactive-k-v1 to v3) | `README.md` "Registered studies" |
| Studies 06 to 09 (reactive-k-v4, reactive-k-v5, gap-ablation-v1, advice-check-v1) | `README.md` "Registered studies", with the counts and readings checked in `archive/reactive_k_v4/RESULTS.md`, `archive/reactive_k_v5/RESULTS.md`, `archive/gap_ablation_v1/RESULTS.md` and `archive/advice_check_v1/RESULTS.md` |
| FIG. 02 | `README.md` "Registered studies", the ratio each study's entry gives. The 09 range against R is the reciprocal of R's 3.84 to 7.23 times N3c's mean evaluations |
| Advice | `README.md` "Which to use", as recorded on 2026-12-10 |
| Caveats | the limits each study records in the same sources, and the k-restart-v1 audit defect as `README.md` discloses it |
| Licence line | `LICENSE` (proprietary) |

The advice-check-v1 study proposes new wording for the advice. That change has not been decided, so the page shows the advice as recorded and says that a change is pending.

Deliberately left out: source code, run directories and records, commit hashes, the name of the private repository bitmap-GA began in, review notes, plans and handoff files, and the protocol documents beyond the figures cited.

## Keeping it in sync

When a study is added, or when the advice is decided, update the thread list, FIG. 02, the advice cards and the hero and intro counts together (studies, cells, audits). As on the bitmap-GA page, keep each result's qualifications next to its number, and narrow a claim rather than drop its qualification.
