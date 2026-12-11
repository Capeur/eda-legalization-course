# Lab 08 · Part 1 — The forbidden zone of a fixed macro (EN draft)

## Slide 1 — From Lab 07 to fixed macros

Every packer so far treated the chip as empty. Real chips have macros bolted down: Lab 08 locks a macro at its exact spot and legalizes the movable cells around it.

## Slide 2 — The forbidden zone

A fixed macro forbids its exact footprint: D locked at (8, 4) covers the half-open rectangle from x eight to ten, y four to six — the hatched zone. The FIXED rule from Lab 03 says D may not move, and no cell may enter the zone: the packer treats it as a blocked interval on its row.

## Slide 3 — Pack around the wall

On the macro-block instance, M is locked at (2, 0) and blocks the interval [2, 4) on row y zero. A keeps x zero, then the cursor meets the wall. B wants x one and is pushed past the macro.

## Slide 4 — Pause and predict

A occupies [0, 2), the locked M blocks [2, 4). B, width two, wants x one. Where does the slot fill put B?

## Slide 5 — Past the wall

B lands at x four, and C follows at x six: the row is packed around the forbidden zone. Edge-touching the zone is legal — only a shared interior counts. But a macro can also jam the row — that is the next part.
