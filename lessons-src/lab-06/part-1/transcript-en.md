# Lab 06 · Part 1 — Try every row: Abacus (EN draft)

## Slide 1 — From Lab 05 to Abacus

Lab 05 pushed right inside one row and paid displacement six. Abacus instead asks, for every cell: which row is cheapest?

## Slide 2 — The Abacus algorithm

Abacus processes the movable cells by increasing original x, ties by cell id. For each cell it tries every row; per row the candidate start is the first feasible spot among the snapped x, or zero. The cost is the L1 movement from the original spot. The cheapest row wins, and a tie within one e minus twelve goes to the smaller x.

## Slide 3 — The trace on our starter

In order: E, A, B, C, F. E lands at zero, four with cost zero. A lands at four, two with cost zero. B lands at four, zero: every row costs two, a tie, so the smaller x wins. C lands at four, four for the same reason. F lands at ten, zero with cost zero.

## Slide 4 — Pause and predict

For B, the rows zero, two and four all cost two: row zero offers x four, row two offers x six past A, row four offers x four. Which slot does the tie-break choose?

## Slide 5 — The smaller x wins the tie

The slot at four, zero. A tie within one e minus twelve is broken by the smaller candidate x, so B goes to four, zero — not six, two.
