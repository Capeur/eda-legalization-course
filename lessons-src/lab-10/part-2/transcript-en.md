# Lab 10 · Part 2 — Quality versus runtime: when each pipeline wins (EN draft)

## Slide 1 — Count the work

Both pipelines finish instantly on the toy, so count the work instead of the clock: global snaps once and packs each row in a single pass, while detailed tries every row for every cell.

## Slide 2 — When global wins

When the flow needs speed — huge designs, early floorplan iterations — the global pipeline wins: one pass per row, no search, predictable runtime.

## Slide 3 — When detailed wins

When displacement is budgeted tightly — timing-critical cells that must not move far — the detailed pipeline wins: on the toy, four against six.

## Slide 4 — Pause and predict

A design with ten thousand cells and a hard displacement budget, with runtime relaxed: which pipeline do you pick, and why?

## Slide 5 — Record the choice

Global for speed, detailed for displacement — and on hard instances the global row search can even fail while detailed still finds a legal spot. But toy runs are anecdotes: Lab 11 puts both pipelines on the shared benchmark suite.
