# Lab 09 · Part 1 — Two prices: displacement vs HPWL (EN draft)

## Slide 1 — From Lab 08 to metrics

Lab 08 made placements legal around macros. But legal is not good — Lab 09 measures a legal placement two ways.

## Slide 2 — Displacement vs wirelength

Displacement is the L1 distance cells moved, measured on lower-left corners from the global-placement spot. Wirelength is the HPWL of the nets, measured on cell centers. The starter is illegal with HPWL thirty-two; only legal layouts enter the comparison.

## Slide 3 — Before and after

Before: the starter stacks A, B, C at (4, 2) — HPWL 32, displacement zero, illegal. Tetris after: HPWL 32, displacement six. Abacus after: HPWL 38, displacement four. Same legality, different prices.

## Slide 4 — Pause and predict

The hand reference packs A at (0, 0), B at (2, 0), C at (0, 2): legal, HPWL fifty. Its total displacement is fourteen — what is its largest single-cell move?

## Slide 5 — Six

The largest single move is six, by A from (4, 2) to (0, 0). Sum and max are two views of the same displacement — the next part weighs them against wirelength with lambda.
