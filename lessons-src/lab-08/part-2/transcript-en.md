# Lab 08 · Part 2 — A failed search is not infeasibility (EN draft)

## Slide 1 — The jam

On the macro-jam instance a width-three macro M starts at (6, 4), right against the locked D at (8, 4). The top row is blocked on [8, 10).

## Slide 2 — Push right and fail

The row-preserving pack pushes M right past D to x ten. But ten plus width three is thirteen, outside the twelve-wide chip. The clamp pulls M back to x nine, and there it still overlaps D. The search failed — and a failed search is not infeasibility.

## Slide 3 — The legal candidate push-right misses

M at (5, 4) covers [5, 8) and only edge-touches D at x eight — legal by the half-open rule, with displacement one. The detailed legalizer changes rows instead and finds M at (6, 2): legal, displacement two.

## Slide 4 — Pause and predict

M, width three, is placed at (6, 4) while D covers [8, 10) on the same row. What is the length of their shared interior?

## Slide 5 — One site

The shared interior is [8, 9): length one. Move M one site left to (5, 4) and the shared length drops to zero — edge touch is legal. Legal around macros, but every legalizer so far minimized displacement only: Lab 09 adds wirelength.
