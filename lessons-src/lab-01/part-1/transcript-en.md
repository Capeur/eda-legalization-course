# Lab 01 · Part 1 — Welcome to legalization for EDA (EN draft)

## Slide 1 — From placement to legalization

Global placement gives every cell floating-point coordinates. A real chip accepts none of that: cells must sit on sites and rows. Legalization turns those floating coordinates into a legal on-grid placement, in two steps: snap, then remove overlaps.

## Slide 2 — Two tracks, twelve labs

Every lab in this course has two tracks. Track A: implement the idea on a tiny instance. Track B: play with the browser lab right here. This course is twelve labs, one idea each.

## Slide 3 — The running toy

We always work on the same toy chip: twelve sites wide, six high, three rows, six cells A to F, six nets. You can drag the cells on this floor and watch the wirelength change.

## Slide 4 — Pause and predict

The placer says cell A floats near x three point seven, y one point two. Can those floating coordinates go straight onto the chip, exactly as they are?

## Slide 5 — No: first the grid

No. A cell must land on a whole site and a row bottom, and two cells must not cover the same site. Before we can legalize a chip, we need the exact grid rules: sites, rows, and footprints. That grid is Lab 02.
