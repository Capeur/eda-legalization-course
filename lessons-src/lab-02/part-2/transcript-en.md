# Lab 02 · Part 2 — Footprints, edges and bounds (EN draft)

## Slide 1 — Width is footprint

Part 1 gave us sites and rows. Part 2: how much floor does a cell occupy? Its width in sites is its footprint: cells A to D cover two sites, E and F cover one.

## Slide 2 — Half-open footprints

A cell at x covers the half-open interval from x to x plus its width. A at x three covers three to five, not including five. The edge is not shared area.

## Slide 3 — Edge touch

So B at x five next to A at x three shares only the edge x five: zero shared sites, zero shared area. Touching is fine geometrically.

## Slide 4 — Pause and predict

A has width two and sits at x three. B has width two and sits at x five, same row. Do A and B overlap?

## Slide 5 — Bounds, then Lab 03

No overlap: they touch at the edge, and a half-open interval does not include it. Last constraint: the whole rectangle must stay inside the chip, so a width-two cell may start at x ten at most. Now that we have the grid, how do we formally test whether a placement is legal? That test is Lab 03.
