# Lab 04 · Part 1 — Float to grid: the greedy snap (EN draft)

## Slide 1 — From Lab 03 to the first repair

Lab 03's checker said illegal on the raw global placement. Lab 04 performs the first repair: snap every floating cell to the nearest site and the nearest row bottom.

## Slide 2 — The snap rule

Snapping moves each cell to the nearest grid point. The x rounds to the nearest site, then clamps inside the chip. The y jumps to the nearest row bottom; a row tie goes to the lower row. A half-site tie goes to the even site: two point five snaps to two, and three point five snaps to four.

## Slide 3 — The floating starter

The float starter is sloppy: A is at x three point seven, y one point two. B is at four point one, one point four. C is at five point two, two point three. D is at eight point four, three point eight. E at zero point three, four point six. F at ten point two, zero point four.

## Slide 4 — Pause and predict

A cell sits at x two point five, exactly between sites two and three. Which site does the snap choose: two or three?

## Slide 5 — Ties to even, and the snap cost

Two. The tie rounds to the even site, matching Python's round; JavaScript's Math.round would wrongly give three. Snapping all six cells costs four point four in all-cell L1, or three point eight when the fixed macro D is excluded. The result sits on the grid, with wirelength down from thirty-six to thirty-two — part two shows it is still illegal.
