# Lab 05 · Part 2 — The price of pushing right (EN draft)

## Slide 1 — Legal now

The packed row reads A at x four, B at x six, C at x eight. The verdict is legal, zero overlaps, wirelength thirty-two.

## Slide 2 — Displacement six

B moved two sites and C moved four sites: total displacement six, measured as L1 on the lower-left corners. Displacement is how far the cells moved; wirelength is how long the wires are. Two different prices.

## Slide 3 — Rows are frozen

Push-right never changes a row: the row assignment from the snap is frozen, and the fixed macro D keeps blocking its own sites on the top row. Only the x coordinate moves.

## Slide 4 — Pause and predict

B and C both started at x four, and the pack kept their order: B landed at six, C at eight. If the pack had processed C first instead, where would B land?

## Slide 5 — Order is preserved

B would land at x eight: C would take six and the cursor would move to eight first. The left-to-right order of the row is always preserved. That costs displacement six — Lab 06 tries changing rows instead, and moves the cells less.
