window.COURSE_DATA = {
 "course": "learn_legalization",
 "lang": "en",
 "labs": [
  {
   "id": "01",
   "num": 1,
   "title": "Welcome to legalization",
   "module": "module00-00-intro",
   "tool": "intro",
   "concept": "The two learning tracks; legalization = snap + overlap removal after global placement",
   "href": "labs/lab-01/",
   "status": "coming-soon"
  },
  {
   "id": "02",
   "num": 2,
   "title": "Site and row model",
   "module": "module01-01",
   "tool": "site-row-model",
   "concept": "Site pitch, row height / row bottoms, cell width in sites = footprint, half-open intervals, whole-rectangle bounds",
   "href": "labs/lab-02/",
   "status": "coming-soon"
  },
  {
   "id": "03",
   "num": 3,
   "title": "Legality metrics",
   "module": "module01-03",
   "tool": "legality-metrics",
   "concept": "The 5 legality rules + verdict (ROW / SITE / BOUNDS / FIXED / OVERLAP) and the legality report",
   "href": "labs/lab-03/",
   "status": "coming-soon"
  },
  {
   "id": "04",
   "num": 4,
   "title": "Greedy site/row snap",
   "module": "module02-01",
   "tool": "greedy-snap",
   "concept": "Greedy snap float → nearest site / row bottom, per-cell snap cost, half-site tie rule; **snap ≠ legal**",
   "href": "labs/lab-04/",
   "status": "coming-soon"
  },
  {
   "id": "05",
   "num": 5,
   "title": "Overlap removal in rows",
   "module": "module02-03",
   "tool": "overlap-removal",
   "concept": "In-row push-right / shift-until-no-overlap, left-to-right cursor pack keeping order (disp 6 / HPWL 32 on the seed)",
   "href": "labs/lab-05/",
   "status": "coming-soon"
  },
  {
   "id": "06",
   "num": 6,
   "title": "Abacus row packing",
   "module": "module02-05",
   "tool": "abacus-row-pack",
   "concept": "Abacus: per-cell trial of every row, min L1 displacement, smaller-x tie-break, cluster compaction (disp 4 / HPWL 38, B(4,0), C(4,4); 4 is provably minimal)",
   "href": "labs/lab-06/",
   "status": "coming-soon"
  },
  {
   "id": "07",
   "num": 7,
   "title": "Tetris-style row packing",
   "module": "module02-07",
   "tool": "tetris-row-pack",
   "concept": "Tetris: nearest-row assignment first, then left-to-right slot fill in original-x order, no cross-row moves after assignment (disp 6 / HPWL 32)",
   "href": "labs/lab-07/",
   "status": "coming-soon"
  },
  {
   "id": "08",
   "num": 8,
   "title": "Fixed macros",
   "module": "module03-01",
   "tool": "fixed-macros",
   "concept": "Fixed macro obstacles locked at (x, y) (D at (8,4)): forbidden zone, FIXED rule, failed search ≠ infeasible",
   "href": "labs/lab-08/",
   "status": "coming-soon"
  },
  {
   "id": "09",
   "num": 9,
   "title": "Displacement vs HPWL",
   "module": "module03-03",
   "tool": "displacement-hpwl",
   "concept": "L1 displacement (lower-left) vs HPWL on centers, before/after; cost = HPWL + λ·disp and the λ flip (38/42 at λ=1 → 58/62 at λ=5); reference packing (HPWL 50 / disp 14)",
   "href": "labs/lab-09/",
   "status": "coming-soon"
  },
  {
   "id": "10",
   "num": 10,
   "title": "Detailed vs global",
   "module": "module04-01",
   "tool": "detailed-vs-global",
   "concept": "Global (fast snap/pack) vs detailed (multi-row Abacus) pipeline contrast: quality vs runtime, when each wins",
   "href": "labs/lab-10/",
   "status": "coming-soon"
  },
  {
   "id": "11",
   "num": 11,
   "title": "Offline benchmark compare",
   "module": "module05-01",
   "tool": "offline-benchmark-compare",
   "concept": "Shared benchmark harness: legality, displacement, HPWL, runtime vs a reference (offline, **planned**)",
   "href": "labs/lab-11/",
   "status": "coming-soon"
  },
  {
   "id": "12",
   "num": 12,
   "title": "Wrap",
   "module": "module99-00",
   "tool": "wrap",
   "concept": "Course takeaway (snap vs pack vs macros) + next course (learn_routing / congestion-aware)",
   "href": "labs/lab-12/",
   "status": "coming-soon"
  }
 ],
 "i18n": {
  "en": {
   "courseTitle": "Legalization for EDA",
   "tagline": "From floating global-placement coordinates to legal cells on the site/row grid — 12 labs, one running chip.",
   "prereq": "Prerequisite: learn_placement (global placement). Read this course after it.",
   "home": "Course Home",
   "prevLab": "← Prev lab",
   "nextLab": "Next lab →",
   "themeDark": "Dark",
   "themeLight": "Light",
   "statusActive": "Active",
   "statusSoon": "Coming soon",
   "labsHeading": "The 12 labs",
   "labsSub": "One idea per lab, in order. Boundaries come from the course CURRICULUM_MAP.",
   "conceptLabel": "Owns",
   "footerNote": "eda-legalization-course — lessons-only GitHub Pages build. Canonical engine: shared/legalization-core.js (Node/Python parity: 0 DELTA).",
   "langName": "English"
  }
 }
};
