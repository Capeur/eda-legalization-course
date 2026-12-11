# Lab 11 · Part 1 — The offline benchmark harness (EN draft)

## Slide 1 — Anecdotes are not evidence

Lab 10 ran two pipelines on one chip. A benchmark harness runs both on every shared course instance and records the numbers: legality, displacement, HPWL, and runtime.

## Slide 2 — The course instances

Four instances ship with the course: the tiny toy, a half-site tie instance, a fixed-macro wall, and a macro jam. Same starter discipline, same metrics, same clock.

## Slide 3 — One row of the table

On the toy the harness records: global is legal with displacement six and HPWL thirty-two; detailed is legal with displacement four and HPWL thirty-eight; the hand reference has displacement fourteen and HPWL fifty.

## Slide 4 — Pause and predict

On the macro-jam instance the global pipeline's row search fails and stays illegal. What does the harness record for the detailed pipeline there?

## Slide 5 — Legal with displacement two

Detailed records LEGAL with displacement two and HPWL fourteen on the jam instance — reproducible evidence instead of anecdotes. With the numbers in hand, Lab 12 wraps the course.
