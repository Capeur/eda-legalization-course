# Lab 06 · Part 2 — Why four is minimal (EN draft)

## Slide 1 — The Abacus result

The result on the starter: A at four, two; B at four, zero; C at four, four. Legal with zero overlaps, total displacement four, wirelength thirty-eight.

## Slide 2 — Clusters compact toward the row origin

On each row the placed cells form clusters that compact toward the row origin, sliding past obstacles. The fixed macro D blocks the interval eight to ten on the top row, and cells pack around it without moving D.

## Slide 3 — The minimum is four

The result is certified: an exact CP-SAT search over all legal placements gives minimum total displacement four, reached by forty-eight different placements, with smallest possible largest per-cell move of two.

## Slide 4 — Pause and predict

Abacus reached displacement four. Is that the minimum over all legal placements, or just what this greedy pass found?

## Slide 5 — Certified minimum, and Lab 07

It is the certified minimum: four, with forty-eight optimal placements. Abacus re-assigns rows optimally — Lab 07 shows the Tetris-style alternative that freezes the row assignment and packs in placement order.
