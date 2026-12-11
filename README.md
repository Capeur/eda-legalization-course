# eda-legalization-course

Unified standalone build of the 12-lab **learn_legalization** course (Lab 01 → Lab 12), lessons-only,
published as GitHub Pages from `docs/`. Lab boundaries come from the course-level
`tools/legalization-synthesis/CURRICULUM_MAP.md` in the workspace (vendored copy: `tools/CURRICULUM_MAP.md`).

This repo is self-contained: `eda-learning/` and `eda-legalization-module-lab2/` are NOT modified —
the Lab 02 standalone site stays untouched as the backup; code/patterns were ported read-only.

## Layout

```
eda-legalization-course/
├── docs/                     # GitHub Pages output (EN-first; /fr/ and /zh/ added later as docs/fr/, docs/zh/)
│   ├── index.html            #   course landing: 12 labs in order with Active / Coming soon badges
│   └── assets/               #   site.css · nav.js (shared top nav + theme toggle) · course-data.js (generated)
├── shared/
│   ├── instances.json        # the standard instances (single source of truth for instance data)
│   ├── legalization-core.js  # canonical engine (ES module) — both upstream bugs FIXED
│   └── legalization_core.py  # Python twin
├── tests/
│   ├── js_probe.mjs          # node runner for the JS core
│   ├── test_core_parity.py   # Node-vs-Python parity: 0 DELTA on all standard instances
│   └── smoke_site.py         # Playwright smoke test of docs/index.html (0 console errors, both themes)
└── tools/
    ├── build_site.py         # builds docs/ from CURRICULUM_MAP.md + labs-status.json
    ├── CURRICULUM_MAP.md     # vendored copy of the workspace course map
    └── labs-status.json      # per-lab build status ("active" | "coming-soon")
```

## The canonical engine fixes (see CURRICULUM_MAP.md → "Shared Engine Check")

`shared/legalization-core.js` fixes both bugs still present in
`eda-learning/platform/assets/legalization-core.js` on upstream main:

- **(a) canonical Abacus** — `abacusLite`: increasing original x (ties by id), candidate starts
  `[snap(x), 0]` only, min L1 cost, tie within `1e-12` → smaller x. On the tiny_legal overlap starter:
  disp **4**, HPWL **38**, cost **42/58**, B(4,0), C(4,4) — not the divergent 44 / 48/64 / B(2,2) / C(4,0).
- **(b) round-half-even snapping** — `snapX`/`snapY` use `roundHalfEven` (Python `round()`):
  `snapX(2.5) = 2`, `snapX(3.5) = 4` — not `Math.round` half-up (`2.5 → 3`).
- **(c) explicit 5-rule legality** — `legalityReport` / `ruleChecks`: ROW, SITE, BOUNDS, FIXED, OVERLAP
  (half-open intervals: edge-touch is legal), validation first, canonical reason strings.

## Commands

```bash
python3 tests/test_core_parity.py     # node vs python: 0 DELTA + goldens (needs node on PATH)
python3 tools/build_site.py           # rebuild docs/ (site + lab pages + widgets + engine copy)
python3 tools/voice_lessons.py        # voice all EN lesson parts with edge-tts (en-US-AndrewMultilingualNeural,
                                      # --rate=-4%, exact word timings) into build/lessons/*/lesson-en.m4a +
                                      # timing-en.json; rerun after a stall, finished sentences are cached
python3 tools/build_lessons.py        # rebuild docs/labs/*/lessons (voiced audio when present, else silent
                                      # draft timing + player, engine v5.5)
python3 tests/smoke_site.py           # landing smoke test (playwright + chromium)
python3 tests/test_batch1.py          # batch-1 e2e (labs 01-03): nav, auto-load, SA-hidden sandbox,
                                      # checkpoints, theme sync, widgets, anti-gaming
python3 tests/test_batch2.py          # batch-2 e2e (labs 04-06): same + snap stepper 0,0,1,3,3,3,
                                      # push-right golden A(4,2)B(6,2)C(8,2) disp 6 / HPWL 32,
                                      # Abacus disp 4 / HPWL 38 / B(4,0) C(4,4) + step-trace, no lambda slider
python3 tests/test_batch3.py          # batch-3 e2e (labs 07-09): same + Tetris assign-then-pack golden disp 6 /
                                      # HPWL 32, macro_jam failed-search (M clamped to 9, illegal) + FIXED toggle,
                                      # λ slider 0-10 (quick 1/5) winner flip tetris->tie@3->abacus, before/after metrics
python3 tests/test_batch4.py          # batch-4 e2e (labs 10-12): same + full Prev/Next chain Home <-> Lab 01 <-> ...
                                      # <-> Lab 12, Lab 10 side-by-side Apply Global/Detailed runner (6/32 vs 4/38),
                                      # Lab 11 benchmark table (4 instances x global/detailed/reference, legality/
                                      # disp/HPWL/runtime; macro_jam global ILLEGAL), Lab 12 wrap = no lab widget
SK=~/.vibe/skills/lesson-animator
python3 $SK/scripts/check_lesson.py docs/labs/lab-{01,02,03,04,05,06,07,08,09,10,11,12}/lessons/part-*/index.html --sheets build/check --no-perf   # 0 errors, 0 warnings
```

## Conventions for lab pages (built in later steps)

Each `docs/labs/lab-NN/` page includes `../../assets/{site.css,course-data.js,nav.js}`, sets
`window.COURSE_BASE = "../../"` before nav.js, and `<body data-lab="NN">` so the shared nav fills
Prev/Next lab links. Theme is `localStorage["site-theme"]` (`light`/`dark`), applied early by the
inline bootstrap in `<head>`, toggled by `#theme-toggle`, synced via the `storage` event (same
convention as the lesson-animator pages, so lesson iframes follow later).
