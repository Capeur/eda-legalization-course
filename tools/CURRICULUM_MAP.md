# CURRICULUM_MAP — `learn_legalization` (Lab 01 → Lab 12)

Course-level boundary map for the whole legalization sequence. Sources: `eda-learning/courses/learn_legalization/`
(module READMEs + `docs/MODULES.md`, read from `origin/main` 2026-12-08), `eda-learning/platform/courses/learn_legalization/labs/`
(lab numbers) and `platform/tools/` (browser labs), plus `legalization-sources/` and `tools/legalization-synthesis/CURATION_REPORT.md`.

**How this file is used (auto-lab skill, standing rules added 2026-12-08):** every lab build of this course MUST read
this map **before Stage 2 (transcript) and before Stage 4 (interactive lab)**. Each lab must pass three standing gates:
**(a) Proper Introduction** — Part 1 opens with the lab's *Intro bridge* (from Lab N−1's takeaway);
**(b) Zero Overlap** — nothing in *Prerequisites* is re-taught (one-sentence reference max), and no widget in
*Owned widgets* is duplicated (one home lab per widget); **(c) Clean Handoff** — the final part closes with the lab's
*Handoff hook* (the exact limitation Lab N+1 solves).

## Lab sequence at a glance

| Lab | Title (module · platform lab) | Owns exclusively (one line) | Owned widget(s) | Handoff to |
|-----|-------------------------------|-----------------------------|-----------------|------------|
| 01 | Welcome to legalization (module00-00-intro · `intro`) | The two learning tracks; legalization = snap + overlap removal after global placement | None (welcome page, links) | 02 |
| 02 | Site and row model (module01-01 · `site-row-model`) | Site pitch, row height / row bottoms, cell width in sites = footprint, half-open intervals, whole-rectangle bounds | Draggable cell board on the site/row grid + live HPWL counter (placement scene, no SA) | 03 |
| 03 | Legality metrics (module01-03 · `legality-metrics`) | The 5 legality rules + verdict (ROW / SITE / BOUNDS / FIXED / OVERLAP) and the legality report | Live rule-checklist badges (5 rules) + legality verdict panel | 04 |
| 04 | Greedy site/row snap (module02-01 · `greedy-snap`) | Greedy snap float → nearest site / row bottom, per-cell snap cost, half-site tie rule; **snap ≠ legal** | "Snap all" + per-cell before/after + snap-prefix replay stepper | 05 |
| 05 | Overlap removal in rows (module02-03 · `overlap-removal`) | In-row push-right / shift-until-no-overlap, left-to-right cursor pack keeping order (disp 6 / HPWL 32 on the seed) | "Apply overlap removal" + row push-right animation | 06 |
| 06 | Abacus row packing (module02-05 · `abacus-row-pack`) | Abacus: per-cell trial of every row, min L1 displacement, smaller-x tie-break, cluster compaction (disp 4 / HPWL 38, B(4,0), C(4,4); 4 is provably minimal) | "Apply Abacus" + Abacus step-trace table (candidate rows / L1 costs / tie-break / chosen slot) | 07 |
| 07 | Tetris-style row packing (module02-07 · `tetris-row-pack`) | Tetris: nearest-row assignment first, then left-to-right slot fill in original-x order, no cross-row moves after assignment (disp 6 / HPWL 32) | "Apply Tetris" + row-assign-then-pack animation | 08 |
| 08 | Fixed macros (module03-01 · `fixed-macros`) | Fixed macro obstacles locked at (x, y) (D at (8,4)): forbidden zone, FIXED rule, failed search ≠ infeasible | Hatched locked-macro forbidden zone + fixed toggle on the board | 09 |
| 09 | Displacement vs HPWL (module03-03 · `displacement-hpwl`) | L1 displacement (lower-left) vs HPWL on centers, before/after; cost = HPWL + λ·disp and the λ flip (38/42 at λ=1 → 58/62 at λ=5); reference packing (HPWL 50 / disp 14) | λ trade-off slider with live winner badge + before/after metrics panel | 10 |
| 10 | Detailed vs global (module04-01 · `detailed-vs-global`) | Global (fast snap/pack) vs detailed (multi-row Abacus) pipeline contrast: quality vs runtime, when each wins | Side-by-side "Apply global" / "Apply detailed" runner with metrics | 11 |
| 11 | Offline benchmark compare (module05-01 · `offline-benchmark-compare`) | Shared benchmark harness: legality, displacement, HPWL, runtime vs a reference (offline, **planned**) | Benchmark results table / compare harness (no board) | 12 |
| 12 | Wrap (module99-00 · `wrap`) | Course takeaway (snap vs pack vs macros) + next course (learn_routing / congestion-aware) | None (wrap page) | course end |

---

## Per-lab spec

### Lab 01 — Welcome to legalization for EDA (`module00-00-intro`, lab `intro`)
- **Prerequisites (do NOT re-teach):** `learn_placement` — global placement and its float output coordinates; basic HPWL.
- **Intro bridge:** course start — "global placement hands you *floating* coordinates; a chip only accepts cells on its grid. This course turns float into legal."
- **Core concepts owned exclusively here:** the dual-track model (Track A implement on `tiny_legal.json`, Track B browser lab); what legalization is (site/row snapping + overlap removal after global placement); the course map (Labs 02–12).
- **Unique interactive widget(s) owned here:** none — welcome page linking the labs and the two tracks.
- **Handoff hook to Lab 02:** float coordinates are meaningless until you know the grid they must land on — Lab 02 builds the site/row model.

### Lab 02 — Site and row model (`module01-01-site-row-model`, lab `site-row-model`)
- **Prerequisites:** Lab 01 (legalization exists; GP float coords). Do not re-teach HPWL or global placement.
- **Intro bridge:** "Lab 01 left you with float coordinates — Lab 02 gives them a home: the chip's invisible site/row grid."
- **Core concepts owned exclusively here:** chip sites and site pitch; row height (`rowH`) and row bottoms; cell width in sites = footprint (A–D = 2 sites, E–F = 1); half-open intervals (edge-touching is legal); whole-rectangle-in-bounds (anchor-inside ≠ cell-inside); the running toy instance (12×6 chip, rows y ∈ {0,2,4}, D fixed at (8,4), illegal seed A,B,C stacked at (4,2), float starter).
- **Unique interactive widget(s) owned here:** the draggable cell board on the site/row grid (lesson-animator *placement scene* with runs of `moves: 0` — after engine v5.5 the "Your try" sandbox shows only the chip floor + live HPWL counter, no SA widgets) + the browser-lab board with drag/place and Check.
- **Handoff hook to Lab 03:** being on the grid is not enough — Lab 03 defines the five rules that make a placement *legal* and how to check them.

### Lab 03 — Legality metrics (`module01-03-legality-metrics`, lab `legality-metrics`)
- **Prerequisites:** Lab 02's grid model (sites, rows, widths, half-open, bounds) — referenced, not re-taught.
- **Intro bridge:** "Lab 02 put cells on the grid; here is what 'legal' actually means on it — five checkable rules."
- **Core concepts owned exclusively here:** the legality verdict and report: ROW (on a row bottom), SITE (site-aligned x), BOUNDS (whole rectangle inside the chip), FIXED (macro unmoved), OVERLAP (pairwise, half-open); first-reason vs full reason list; legality as a *checker*, not a repair.
- **Unique interactive widget(s) owned here:** the live rule-checklist bar (ROW/SITE/BOUNDS/FIXED/OVERLAP badges lighting up per placement) + legality verdict panel with reasons.
- **Handoff hook to Lab 04:** a checker can only say *illegal* — Lab 04 gives float coordinates their first legal-ish step: the greedy snap.

### Lab 04 — Greedy site/row snap (`module02-01-greedy-snap`, lab `greedy-snap`)
- **Prerequisites:** Labs 02–03 (grid + legality rules). Snap's *definition* is here; legality is only invoked.
- **Intro bridge:** "Lab 03's verdict on a raw global placement is 'illegal' for everything — Lab 04 performs the first repair: snap each cell to the nearest site and row bottom."
- **Core concepts owned exclusively here:** greedy snap (float → nearest site x, nearest row y), per-cell snap L1 cost (float starter: 4.4 all-cell / 3.8 movable-only), the half-site tie rule (round-half-**even** to match the Python checkers; JS `Math.round` half-up is the known trap), and the key result **snap ≠ legal** (snapped float still has 3 overlap pairs, HPWL 32).
- **Unique interactive widget(s) owned here:** "Snap all" action + per-cell before/after table + the snap-prefix replay stepper (per-cell greedy snap replayed one cell at a time, overlaps forming).
- **Handoff hook to Lab 05:** snapping fixes rows and sites but leaves overlaps — Lab 05 removes them inside each row.

### Lab 05 — Overlap removal in rows (`module02-03-overlap-removal`, lab `overlap-removal`)
- **Prerequisites:** Labs 02–04 (grid, legality, snap). The OVERLAP *rule* is Lab 03's; the *removal algorithm* is here.
- **Intro bridge:** "After Lab 04's snap, A/B/C still sit on top of each other — Lab 05 pushes them apart along the row."
- **Core concepts owned exclusively here:** in-row overlap removal by shifting (push-right), left-to-right cursor pack preserving relative order, row assignment frozen after snap; golden on the seed: disp 6, HPWL 32 (A@4, B@6, C@8 on y=2).
- **Unique interactive widget(s) owned here:** "Apply overlap removal" + the row push-right animation (cells sliding right one by one until no interior overlap).
- **Handoff hook to Lab 06:** push-right never changes rows and costs displacement 6 — Lab 06's Abacus tries *every* row and gets 4.

### Lab 06 — Abacus row packing (`module02-05-abacus-row-pack`, lab `abacus-row-pack`)
- **Prerequisites:** Labs 02–05 (grid, legality, snap, push-right). L1 displacement metric on lower-lefts is assumed from Lab 05's golden; the formal metrics lab is 09.
- **Intro bridge:** "Lab 05 pushed right and paid disp 6 — Abacus instead asks, for every cell, which row is cheapest, and packs clusters toward the row origin: disp 4."
- **Core concepts owned exclusively here:** Abacus legalization — per-cell trial of all rows, feasible-site search past obstacles, min L1 cost with smaller-x tie-break, cluster compaction; canonical golden: disp 4, HPWL 38, B(4,0), C(4,4); minimality argument (CP-SAT optimum = 4, 48 optimal placements — uniqueness is NOT required).
- **Unique interactive widget(s) owned here:** "Apply Abacus" + the Abacus step-trace table (per cell: candidate rows, L1 costs, tie-break, chosen slot) — the hand-checkable decision table.
- **Handoff hook to Lab 07:** Abacus re-assigns rows optimally but is a detailed move; Lab 07 shows the Tetris-style alternative that freezes row assignment and packs in placement order.

### Lab 07 — Tetris-style row packing (`module02-07-tetris-row-pack`, lab `tetris-row-pack`)
- **Prerequisites:** Labs 02–06. Abacus (Lab 06) is referenced in one sentence max.
- **Intro bridge:** "Abacus moves cells across rows to win displacement — Tetris never does: it assigns the nearest row, then fills slots in original-x order."
- **Core concepts owned exclusively here:** Tetris-style packing: nearest-row assignment, then left-to-right slot fill by original x (placement order), no cross-row moves after assignment; golden disp 6 / HPWL 32; the Abacus-vs-Tetris contrast on the same seed (same HPWL as push-right here, different mechanism).
- **Unique interactive widget(s) owned here:** "Apply Tetris" + the row-assign-then-pack animation (row assignment highlighted first, then the slot fill).
- **Handoff hook to Lab 08:** all packers so far treat the chip as empty — Lab 08 locks a fixed macro into the floor and legalizes around it.

### Lab 08 — Fixed macros during legalization (`module03-01-fixed-macros`, lab `fixed-macros`)
- **Prerequisites:** Labs 02–07 (grid, rules, snap, both packers). The FIXED rule's *definition* is Lab 03's; the *obstacle handling* is here.
- **Intro bridge:** "Real chips have macros bolted down — Lab 08 fixes D at (8,4) and legalizes the movable cells around it."
- **Core concepts owned exclusively here:** fixed macro obstacles locked at (x, y); the forbidden zone (hatched, locked); cells packed around blocked intervals; rightward jump past a macro can leave the chip (BOUNDS) — failed search ≠ infeasible; width-3 macro M example with cost ≤ 2 that push-right misses.
- **Unique interactive widget(s) owned here:** hatched locked-macro forbidden zone on the board + fixed-object toggle (challenges: compute shared length, find the legal candidate the push-right rule misses).
- **Handoff hook to Lab 09:** every legalizer so far minimizes *displacement* only — Lab 09 adds wirelength and the λ trade-off between them.

### Lab 09 — Displacement vs HPWL trade-off (`module03-03-displacement-hpwl`, lab `displacement-hpwl`)
- **Prerequisites:** Labs 02–08. HPWL itself comes from `learn_placement` — one-sentence reference only; the *comparison under legality* is here.
- **Intro bridge:** "Lab 08 made placements legal around macros — but legal ≠ good. Lab 09 measures the result two ways and weighs them."
- **Core concepts owned exclusively here:** L1 total displacement (lower-left corners) vs HPWL on cell centers (legal-only comparison — illegal layouts can't win even at HPWL 26); cost = HPWL + λ·disp with the live flip (λ=1: Tetris 38 < Abacus 42; λ=5: Abacus 58 < Tetris 62); the hand reference packing (legal, HPWL 50, disp 14) vs algorithm results; sum vs max per-cell displacement (min-max = 2).
- **Unique interactive widget(s) owned here:** the λ trade-off slider with live winner badge (Tetris vs Abacus) + the before/after metrics panel (disp, HPWL, cost at current λ).
- **Handoff hook to Lab 10:** one toy instance is an anecdote — Lab 10 contrasts the whole global vs detailed pipelines, and Lab 11 benchmarks them.

### Lab 10 — Detailed vs global legalize (`module04-01-detailed-vs-global`, lab `detailed-vs-global`)
- **Prerequisites:** Labs 02–09 (all algorithms + both metrics). Global = snap/pack (Labs 04/05/07), detailed = Abacus (Lab 06) — referenced, not re-taught.
- **Intro bridge:** "Lab 09 compared two packings on one instance — Lab 10 compares the two *pipelines* a real flow would choose between."
- **Core concepts owned exclusively here:** global legalization (fast snap + row pack, Tetris) vs detailed legalization (multi-row, Abacus); quality vs runtime trade-off; when each wins (tight displacement budget → detailed; speed → global); goldens detailed disp 4 vs global disp 6, HPWL 38.
- **Unique interactive widget(s) owned here:** the side-by-side "Apply global" / "Apply detailed" pipeline runner with per-run metrics (legality, disp, HPWL, runtime).
- **Handoff hook to Lab 11:** toy runs are still toy runs — Lab 11 puts legalizers on shared offline benchmarks with a reference.

### Lab 11 — Offline benchmark compare (`module05-01-offline-benchmark-compare`, offline harness, **planned**)
- **Prerequisites:** Labs 02–10 (all algorithms and metrics).
- **Intro bridge:** "Lab 10 ran two pipelines on one chip — Lab 11 runs them on a shared benchmark suite and records the numbers."
- **Core concepts owned exclusively here:** the offline compare harness: shared instances, recorded legality / displacement / HPWL / runtime against ≥ 1 reference; reproducible evidence instead of anecdotes.
- **Unique interactive widget(s) owned here:** the benchmark results table / compare harness (offline — no browser board; the platform lab is a shell until shipped).
- **Handoff hook to Lab 12:** with evidence in hand, Lab 12 wraps the path and points to the next course.

### Lab 12 — Legalization path complete (`module99-00-wrap`, lab `wrap`)
- **Prerequisites:** Labs 01–11.
- **Intro bridge:** "You have snapped, packed, dodged macros and measured costs — Lab 12 puts the whole path in one paragraph."
- **Core concepts owned exclusively here:** the course-level takeaway (snap vs pack vs macro obstacles in your own words); checklist; next course: `learn_routing` / congestion-aware flows (prereq `learn_placement` complete).
- **Unique interactive widget(s) owned here:** none (wrap page).
- **Handoff hook:** course end — points to `learn_routing`.

---

## Audit notes

### (1) Lab 02 Overlap Audit
The upgraded Lab 02 (`eda-legalization-module-lab2`, 5 lesson parts + browser lab) currently teaches material whose
true home is a later lab. Under the zero-overlap gate, decide per item — light preview vs. move to home lab:

| Currently in upgraded Lab 02 | True home | Recommendation |
|---|---|---|
| Part 1 "The site and row grid" (grid, drag, HPWL counter) | **Lab 02** | **Stays** — this is Lab 02's core. |
| Half-open / edge-touching definition (in Part 1–3) | Lab 02 (geometry) + Lab 03 (OVERLAP rule) | **Stays as definition** — but only stated, never re-derived later. |
| Part 2 "Width is footprint; snap is not legalizing" (greedy snap, per-cell snap replay) | **Lab 04** | **Move** the snap algorithm + snap-prefix stepper widget to Lab 04; Lab 02 keeps at most one sentence: "a later lab snaps floats to the grid". |
| Part 3 "Touching is legal, push right" (push-right replay, disp 6 / HPWL 32) | **Lab 05** | **Move** the push-right algorithm + animation to Lab 05; Lab 02 keeps only the overlap *definition*. |
| Part 4 "Abacus, and why four is minimal" | **Lab 06** | **Move** Abacus + the step-trace table + minimality proof to Lab 06 (its golden 38 / disp 4 / B(4,0) / C(4,4) belongs there). |
| Part 5 "Cost, the two metrics and the reference packing" (λ flip 38/42 → 58/62, HPWL 50/disp 14 reference) | **Lab 09** | **Move** cost/λ/metrics to Lab 09; Lab 02 must not teach the λ slider. |
| Browser-lab widget `rule-bar` (5-rule checklist) | **Lab 03** | Move to Lab 03 (the rules are its content); Lab 02's board shows the grid only. |
| Browser-lab widget snap-replay stepper (`snap-canvas`, prev/next/replay) | **Lab 04** | Move. |
| Browser-lab widget `abacus-table` (candidate rows / L1 / tie-break) | **Lab 06** | Move. |
| Browser-lab widget `lambda-slider` + winner badge | **Lab 09** | Move. |
| Hatched fixed-macro D forbidden zone | **Lab 08** | Move (Lab 02's toy instance still *has* D fixed, but the forbidden-zone widget is Lab 08's). |
| Same overlap exists on the platform side: `platform/tools/site-row-model/site-row-model.js` bundles a λ panel and a snap-canvas in `lab-widgets` | Labs 04 / 09 | Trim the platform `site-row-model` tool the same way when its turn comes. |

Net effect for Lab 02 after trimming: Part 1 only (grid, footprint, half-open, bounds, drag + wirelength), rule
*definitions* as text, and a closing handoff that names Lab 03's legality rules — no algorithms, no λ, no Abacus.

### (2) Shared Engine Check
**Yes — the bug is still on current `main` (verified 2026-12-08 by executing `platform/assets/legalization-core.js` in Node):**

- `abacusLegalize` (default order `CELLS` A–F, candidate starts `[prefer, 0, prefer−2, prefer−4]`, smaller-x tie-break)
  returns on `OVERLAP_PLACEMENT` (D fixed): **HPWL 44, cost 48/64, B(2,2), C(4,0)** — while `GOLDENS` in the same file
  say **HPWL 38, cost 42/58, B(4,0), C(4,4)**. The canonical Python (`abacus_lite`, `common/test_solvers.py`) uses
  increasing-x order and first feasible of `[snap(x), 0]`. Consequence: Labs **06** (`abacus-row-pack`), **09**
  (`displacement-hpwl`) and **10** (`detailed-vs-global`) challenge `hpwl() === 38`, `cost === 42/58`, `B = (4,0)`,
  `C.y === 4` after "Apply Abacus" — **unreachable if they call the shared core**. The upgraded Lab 02 already works
  around this by re-implementing the canonical rules in its own lab folder; Labs 06/09/10 must do the same (or the
  shared core must be fixed first).
- `snapX` still uses **`Math.round` (half-up)**: `snapX(2.5) = 3`, while Python rounds half-to-even (`round(2.5) = 2`).
  Half-site ties therefore diverge between the shared JS core and the Python checkers (lesson-04's `engine.mjs` already
  works around this with `roundEven`). Any later lab that snaps floats (04, and everything downstream) must use
  round-half-even, not the shared `snapX`.
- Also still present: `common/legalizationutil.py` `legalize_cost` computes HPWL with width 1 for every cell
  (disagrees with `totalHpwl` on mixed widths); `packRowAvoiding` overflow clamps to `CHIP_W − w` and leaves the
  packing illegal (undocumented); `legalityReport.reason` returns only the first reason; row membership by exact float
  equality in JS vs 1e-6 in Python; the false "Actual golden computed by Abacus" comment above `GOLDEN_PLACEMENT`
  (it is a hand reference: disp 14, HPWL 50).

**Rule for later labs:** do not rebuild goldens through the shared core — either fix `legalization-core.js` first
(order/candidates of `abacusLegalize`, round-half-even in `snapX`) or keep per-lab model folders (Lab 02 pattern) with a
Python twin cross-checked on the fixture set.
