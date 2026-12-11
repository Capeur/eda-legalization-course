# Lab 04 · Part 2 — Snapped, still illegal (EN draft)

## Slide 1 — Did snapping legalize?

We snapped every cell of the float starter. Is the result legal now?

## Slide 2 — Three overlaps appear

Snapping lands A at x four, y two, and B lands there too. C lands at x five, y two. On that one row, A and B share sites, A and C share sites, B and C share sites: three overlap pairs. Lab 03's overlap rule fires. The wirelength drops from thirty-six to thirty-two, yet the placement stays illegal.

## Slide 3 — Watch the overlaps form

Replay the greedy snap one cell at a time, in cell order. Before any snap the report lists zero overlaps. Snapping A alone still gives zero. Snapping B on top of A makes the count one. Snapping C makes it three, and the remaining cells change nothing.

## Slide 4 — Pause and predict

After all six cells are snapped, how many overlap pairs does the report list?

## Slide 5 — Three pairs, and Lab 05 fixes them

Three: A with B, A with C, B with C. Snapping repairs rows, sites, bounds and the fixed macro, but it never separates cells: snap is not legal. Lab 05 removes the overlaps inside each row.
