# Lab 11 · Part 2 — The decisive benchmark row: macro_jam (EN draft)

## Slide 1 — The instance that separates the pipelines

The macro-jam instance: width-three M starts at (6, 4) against locked D at (8, 4). This is the benchmark row that separates global from detailed.

## Slide 2 — Global fails here

The global row search pushes M past D to x ten, but ten plus width three exceeds the chip, so the clamp leaves M at x nine, still overlapping D: ILLEGAL, one overlap pair, HPWL sixteen.

## Slide 3 — Detailed succeeds

Detailed moves M to (6, 2): LEGAL, displacement two, HPWL fourteen. The hand reference edge-touches D at (5, 4): LEGAL, displacement one, HPWL fourteen.

## Slide 4 — Pause and predict

The harness also records runtime. On the toy both pipelines are instant — but which pipeline does more work per cell, and why?

## Slide 5 — Cells times rows

Detailed tries every row per cell — cells times rows candidates — so it costs more runtime and buys less displacement. Evidence in hand, Lab 12 wraps the path.
