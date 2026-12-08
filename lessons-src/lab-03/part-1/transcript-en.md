# Lab 03 · Part 1 — The five rules (EN draft)

## Slide 1 — From grid to rules

Lab 02 gave us the grid in one sentence: sites, rows, footprints, bounds. Now the formal test: five rules decide whether a placement is legal.

## Slide 2 — Row and site

Rule one, ROW: every cell sits on a row bottom. Rule two, SITE: every x is a whole number of sites. On this chip that means y zero, two or four, and integer x.

## Slide 3 — Bounds and overlap

Rule three, BOUNDS: the whole rectangle stays inside the chip. Rule four, OVERLAP: on the same row, two cells must not share a site interior. Here the seed stacks A, B and C on the same spot, so every pair overlaps.

## Slide 4 — Pause and predict

Cell B reports x four point five, y two. Everything else is fine. Which rule does it break?

## Slide 5 — Site, and the fifth rule

SITE: four point five is not a whole site. The fifth rule, FIXED: cell D is bolted at x eight, y four, and a legalizer must never move it. All five rules pass, or the placement is illegal.
