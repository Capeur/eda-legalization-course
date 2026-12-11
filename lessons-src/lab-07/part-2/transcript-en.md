# Lab 07 · Part 2 — Same cells as push-right, different mechanism (EN draft)

## Slide 1 — Recap

Tetris assigned the nearest row, then filled the slots in original x order: A at four, B at six, C at eight on row y two. Displacement six, wirelength thirty-two, legal.

## Slide 2 — Tetris vs push-right

Lab 05's push-right packed the same row in snapped-x order and landed on the same cells, so the wirelength is the same here. The difference is the mechanism: Tetris froze the rows first and packed in placement order, while push-right packed whatever the snap produced.

## Slide 3 — Rows frozen, macro fixed

After the assignment no cell changes row: E stays at y four, F at y zero, and the fixed macro D keeps blocking its own sites on the top row. Only the x coordinate moves during the slot fill.

## Slide 4 — Pause and predict

A, B and C all have original x equal to four. The slot fill must order them somehow — which rule breaks the tie?

## Slide 5 — The id tie-break

The tie goes to the cell id: A first, then B, then C. So A takes x four, B takes x six, C takes x eight. All packers so far treated the chip as empty — Lab 08 bolts a macro down.
