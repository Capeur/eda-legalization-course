# Lab 10 · Part 1 — Two pipelines on one chip (EN draft)

## Slide 1 — From one instance to two pipelines

Lab 09 compared two packings on one toy instance. A real flow must choose between two whole pipelines: the global one and the detailed one.

## Slide 2 — The global pipeline

The global pipeline is fast: snap every cell to its nearest site and row, then pack each row left to right in one pass. On the toy it lands A at (4, 2), B at (6, 2), C at (8, 2): legal, displacement six, HPWL thirty-two.

## Slide 3 — The detailed pipeline

The detailed pipeline is thorough: Abacus tries every row for every cell and packs the cheapest cluster. On the same toy it pays displacement four but HPWL thirty-eight: B drops to (4, 0), C rises to (4, 4).

## Slide 4 — Pause and predict

Global records displacement six and HPWL thirty-two. Detailed records displacement four and HPWL thirty-eight. Which pipeline wins when the budget is displacement?

## Slide 5 — Detailed wins displacement

Detailed wins on displacement, four against six — but it pays six more wirelength, thirty-eight against thirty-two. Same legality, different quality. Quality versus runtime is part 2.
