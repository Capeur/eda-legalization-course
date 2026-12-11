# Lab 07 · Part 1 — Nearest row first, then pack (EN draft)

## Slide 1 — From Lab 06 to Tetris

Lab 06's Abacus moved cells across rows to win displacement. Tetris never does that: it assigns each cell to its nearest row first, and that assignment is frozen.

## Slide 2 — Assign, then pack

Tetris-style packing has two phases. Phase one assigns every movable cell to its nearest row bottom; a tie goes to the lower row. Phase two fills each row's slots from left to right, in original x order, with ties by cell id. No cross-row move happens after the assignment.

## Slide 3 — The trace on our starter

On the starter, A, B and C all sit at x four, y two, so all three are assigned to row y two. E stays on row y four and F on row y zero. The slot fill then lands A at four, B at six and C at eight: displacement six, wirelength thirty-two.

## Slide 4 — Pause and predict

The assignment is done and Tetris is filling row y two. Can it still move a cell to another row to save displacement?

## Slide 5 — Never: the rows are frozen

No. Once the nearest row is assigned, the row never changes. That is exactly the move Abacus makes and Tetris refuses: on this seed both land the same cells, but by different mechanisms.
