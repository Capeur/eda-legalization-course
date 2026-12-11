# Lab 05 · Part 1 — Push right: overlap removal in a row (EN draft)

## Slide 1 — From Lab 04 to overlap removal

Lab 04's snap left A, B and C stacked on one spot. Lab 05 removes overlaps inside each row, keeping every cell on its snapped row.

## Slide 2 — The overlap starter

The starter stacks A, B and C at x four, y two. Lab 03's overlap rule counts three pairs: A with B, A with C, B with C. Touching edges stay legal — only shared site interiors count.

## Slide 3 — The cursor pack

Overlap removal walks each row from left to right with a cursor. Each cell keeps its snapped spot when free, otherwise it shifts right past the occupied sites. A keeps x four; the cursor then reads six. B shifts to x six, the cursor advances to eight, and C shifts to x eight.

## Slide 4 — Pause and predict

A is at x four with width two, so the cursor sits at six. B wants x four and lands at six; the cursor moves to eight. Where does C land?

## Slide 5 — C lands at x eight

C lands at x eight: A at four, B at six, C at eight on row y two. No pair shares a site interior any more, and the packing is legal.
