/**
 * legalization-core.js — the course's ONE canonical legalization engine (ES module).
 *
 * Ported from the upgraded Lab 02 backup (docs/tools/site-row-model/site-row-model-lab-model.js)
 * and pinned to the Python twin (shared/legalization_core.py) by tests/test_core_parity.py (0 DELTA).
 *
 * It fixes both upstream bugs found in tools/legalization-synthesis/CURRICULUM_MAP.md ("Shared Engine
 * Check"), which are still present in eda-learning/platform/assets/legalization-core.js on main:
 *
 *   (a) abacusLite is the CANONICAL Abacus (common/solvers.py abacus_lite): process non-fixed cells by
 *       increasing ORIGINAL x, ties by id; per row the candidate is the first feasible start among
 *       [snap(x), 0] ONLY (no prefer-2 / prefer-4); min L1 cost, a tie within TIE=1e-12 goes to the
 *       smaller x, a full tie keeps the first row tried. On the tiny_legal overlap starter this gives
 *       disp 4, HPWL 38, B(4,0), C(4,4) — NOT the divergent HPWL 44 / cost 48/64 / B(2,2) / C(4,0).
 *   (b) snapX / snapY use roundHalfEven (Python round()): snapX(2.5)=2, snapX(3.5)=4 — NOT Math.round
 *       half-up (snapX(2.5)=3).
 *   (c) legalityReport / ruleChecks are the EXPLICIT five-rule check: ROW, SITE, BOUNDS, FIXED, OVERLAP
 *       (half-open intervals: edge-touch is legal), with input validation first.
 *
 * Instance-driven: every function takes `inst` (last parameter, default TINY = instances.tiny_legal).
 * INSTANCES mirrors shared/instances.json (the parity test asserts they are deep-equal, so the JSON
 * stays the single source of truth for instance data).
 */

export const EPS = 1e-6;   // site / row / same-row tolerance
export const TIE = 1e-12;  // Abacus cost tie

/* ------------------------------------------------------------------ instances */

export const INSTANCES = {
  tiny_legal: {
    chip: { W: 12, H: 6, siteW: 1, rowH: 2, rows: [0, 2, 4] },
    cells: { A: 2, B: 2, C: 2, D: 2, E: 1, F: 1 },
    nets: [["A", "B"], ["C", "D"], ["A", "C"], ["B", "D"], ["A", "B", "C", "D"], ["E", "F"]],
    fixed: { D: { x: 8, y: 4 } },
    starters: {
      overlap: { A: { x: 4, y: 2 }, B: { x: 4, y: 2 }, C: { x: 4, y: 2 }, D: { x: 8, y: 4 }, E: { x: 0, y: 4 }, F: { x: 10, y: 0 } },
      float: { A: { x: 3.7, y: 1.2 }, B: { x: 4.1, y: 1.4 }, C: { x: 5.2, y: 2.3 }, D: { x: 8.4, y: 3.8 }, E: { x: 0.3, y: 4.6 }, F: { x: 10.2, y: 0.4 } },
    },
    reference: { A: { x: 0, y: 0 }, B: { x: 2, y: 0 }, C: { x: 0, y: 2 }, D: { x: 8, y: 4 }, E: { x: 0, y: 4 }, F: { x: 10, y: 0 } },
    notes: "The course's running toy: 12x6 chip, rows y in {0,2,4}, rowH 2, siteW 1, macro D fixed at (8,4). overlap starter = A,B,C stacked at (4,2); float starter = sloppy global place.",
  },
  half_site: {
    chip: { W: 8, H: 4, siteW: 1, rowH: 2, rows: [0, 2] },
    cells: { A: 2, B: 2, C: 2, D: 2, E: 1 },
    nets: [["A", "B"], ["C", "D"], ["A", "E"]],
    fixed: {},
    starters: {
      overlap: { A: { x: 2.5, y: 0.4 }, B: { x: 3.5, y: 1.6 }, C: { x: 7.6, y: 0.2 }, D: { x: -0.4, y: 2.0 }, E: { x: 1.0, y: 1.0 } },
      float: { A: { x: 2.5, y: 0.4 }, B: { x: 3.5, y: 1.6 }, C: { x: 7.6, y: 0.2 }, D: { x: -0.4, y: 2.0 }, E: { x: 1.0, y: 1.0 } },
    },
    reference: null,
    notes: "Half-site ties: snapping rounds HALF-TO-EVEN (Python round): 2.5 -> 2 (not 3), 3.5 -> 4; clamp to [0, W-w]: 7.6 -> 8 -> 6, -0.4 -> 0. nearest_row breaks ties to the LOWER row: y=1.0 with rows [0,2] -> 0.",
  },
  macro_block: {
    chip: { W: 8, H: 6, siteW: 1, rowH: 2, rows: [0, 2, 4] },
    cells: { A: 2, B: 2, C: 2, M: 2 },
    nets: [["A", "B"], ["B", "C"], ["A", "M"]],
    fixed: { M: { x: 2, y: 0 } },
    starters: {
      overlap: { A: { x: 0, y: 0 }, B: { x: 1, y: 0 }, C: { x: 4, y: 0 }, M: { x: 2, y: 0 } },
      float: { A: { x: 0.2, y: 0.1 }, B: { x: 1.1, y: 0.0 }, C: { x: 4.3, y: 0.2 }, M: { x: 2.0, y: 0.0 } },
    },
    reference: null,
    notes: "A fixed macro is a WALL on its row: M locked at (2,0) covering [2,4); the packer reserves that segment as blocked and pushes B past it without moving M.",
  },
  macro_jam: {
    chip: { W: 12, H: 6, siteW: 1, rowH: 2, rows: [0, 2, 4] },
    cells: { M: 3, A: 2, B: 2, D: 2 },
    nets: [["M", "A"], ["A", "B"], ["M", "D"]],
    fixed: { D: { x: 8, y: 4 } },
    starters: {
      overlap: { M: { x: 6, y: 4 }, A: { x: 0, y: 0 }, B: { x: 2, y: 0 }, D: { x: 8, y: 4 } },
      float: { M: { x: 6.3, y: 4.2 }, A: { x: 0.2, y: 0.1 }, B: { x: 2.4, y: 0.3 }, D: { x: 8.4, y: 3.8 } },
    },
    reference: { M: { x: 5, y: 4 }, A: { x: 0, y: 0 }, B: { x: 2, y: 0 }, D: { x: 8, y: 4 } },
    notes: "M (width 3) at (6,4) covers [6,9) and overlaps fixed D on [8,10) of the top row. Push-right lands at x=10 but 10+3=13 > W=12: the row-preserving search FAILS and the clamp leaves the packing illegal — a failed search is NOT infeasibility. Abacus changes rows and finds the legal spot. The reference shows edge-touch against a fixed macro: M at (5,4) covers [5,8), D covers [8,10) — shared edge x=8 is legal (half-open).",
  },
};

/** The course's running toy instance (12x6 chip, macro D fixed at (8,4)). */
export const TINY = INSTANCES.tiny_legal;

/* Toy-bound aliases so lab code reads naturally on the running instance. */
export const CELLS = Object.keys(TINY.cells);
export const WIDTHS = TINY.cells;
export const NETS = TINY.nets;
export const CHIP_W = TINY.chip.W;
export const CHIP_H = TINY.chip.H;
export const SITE_W = TINY.chip.siteW;
export const ROW_H = TINY.chip.rowH;
export const ROW_YS = TINY.chip.rows;
export const FIXED_MACROS = TINY.fixed;
export const OVERLAP_PLACEMENT = TINY.starters.overlap;
export const FLOAT_PLACEMENT = TINY.starters.float;
export const GOLDEN_PLACEMENT = TINY.reference;

/** Deterministic goldens on the tiny_legal starters (checked by the parity test). */
export const GOLDENS = {
  snapFloat: { legal: false, overlaps: 3, disp: 4.4, dispMovable: 3.8 },
  overlapRemove: { positions: { A: [4, 2], B: [6, 2], C: [8, 2], D: [8, 4], E: [0, 4], F: [10, 0] }, legal: true, disp: 6, hpwl: 32, costL1: 38, costL5: 62 },
  tetris: { positions: { A: [4, 2], B: [6, 2], C: [8, 2], D: [8, 4], E: [0, 4], F: [10, 0] }, legal: true, disp: 6, hpwl: 32, costL1: 38, costL5: 62 },
  abacus: { positions: { A: [4, 2], B: [4, 0], C: [4, 4], D: [8, 4], E: [0, 4], F: [10, 0] }, legal: true, disp: 4, hpwl: 38, costL1: 42, costL5: 58 },
  reference: { legal: true, hpwl: 50, dispFromOverlap: 14 },
};

/* ------------------------------------------------------------------ helpers */

export function clonePositions(pos) {
  const out = {};
  for (const [id, p] of Object.entries(pos)) out[id] = { x: p.x, y: p.y };
  return out;
}

export function cellWidth(inst, id) {
  return (inst.cells[id] ?? 1);
}

export function near(a, b, eps = EPS) {
  return Math.abs(a - b) <= eps;
}

/** Format a number the way Python prints a float ("2.0", "3.7", "-0.4") — parity with the Python twin. */
export function pyFloat(x) {
  return Number.isInteger(x) ? `${x}.0` : String(x);
}

/**
 * Python round(): round-half-to-even. JS Math.round is half-up — that upstream bug is fixed here:
 * roundHalfEven(2.5) === 2, roundHalfEven(3.5) === 4, roundHalfEven(-0.5) === 0.
 */
export function roundHalfEven(x) {
  const f = Math.floor(x);
  const d = x - f;
  if (Math.abs(d - 0.5) <= 1e-12) return f % 2 === 0 ? f : f + 1;
  return Math.round(x);
}

/** snap x to a site and clamp into the chip: clamp(roundHalfEven(x/siteW)*siteW, 0, W-w). */
export function snapX(x, w = 1, inst = TINY) {
  const { W, siteW } = inst.chip;
  const s = roundHalfEven(x / siteW) * siteW;
  return Math.max(0, Math.min(W - w, s));
}

/** Nearest row bottom; a tie goes to the lowest row (first minimum), like Python's min(). */
export function nearestRow(y, rows) {
  let best = rows[0];
  let bestD = Math.abs(y - best);
  for (let i = 1; i < rows.length; i++) {
    const d = Math.abs(y - rows[i]);
    if (d < bestD) { bestD = d; best = rows[i]; }
  }
  return best;
}

export function snapY(y, inst = TINY) {
  return nearestRow(y, inst.chip.rows);
}

/** Half-open intervals [a0,a1) x [b0,b1): edge touch at a1==b0 is LEGAL. */
export function intervalsOverlap(a0, a1, b0, b1) {
  return a0 < b1 && b0 < a1;
}

export function sameRow(y1, y2, eps = EPS) {
  return Math.abs(y1 - y2) <= eps;
}

/** In-chip test is exact (no epsilon). */
export function inChip(inst, x, w, y) {
  const { W, H, rowH } = inst.chip;
  return 0 <= x && x + w <= W && 0 <= y && y + rowH <= H;
}

/**
 * Input validation first: missing / unknown / duplicate / non-finite -> problems list.
 * `positions` is an object {id:{x,y}}; an array of [id, pos] pairs is also accepted (duplicates).
 */
export function validatePositions(inst, positions) {
  const problems = [];
  let entries;
  if (Array.isArray(positions)) {
    entries = positions.map(([id, p]) => [String(id), p]);
    const seen = new Set();
    for (const [id] of entries) {
      if (seen.has(id)) problems.push(`duplicate cell ${id}`);
      seen.add(id);
    }
  } else {
    entries = Object.entries(positions);
  }
  const ids = entries.map(([id]) => id);
  for (const id of Object.keys(inst.cells).sort()) if (!ids.includes(id)) problems.push(`missing cell ${id}`);
  for (const id of [...new Set(ids)].sort()) if (!(id in inst.cells)) problems.push(`unknown cell ${id}`);
  for (const [id, p] of [...entries].sort((a, b) => (a[0] < b[0] ? -1 : 1))) {
    const x = p ? p.x : undefined;
    const y = p ? p.y : undefined;
    if (typeof x !== "number" || typeof y !== "number" || !Number.isFinite(x) || !Number.isFinite(y)) {
      problems.push(`non-finite position for ${id}`);
    }
  }
  return problems;
}

/**
 * The EXPLICIT five-rule legality report (rule c). Reasons in canonical order: validation first
 * ("invalid: ..."), then per-cell in sorted-id order (SITE, ROW, BOUNDS, FIXED), then OVERLAP pairs
 * in sorted-id order. fixedMode=false drops only the FIXED rule (the lab's toggle); fixed cells still
 * occupy their row segment for the overlap test.
 */
export function legalityReport(inst, positions, { fixedMode = true } = {}) {
  const fixed = inst.fixed || {};
  const problems = validatePositions(inst, positions);
  if (problems.length) {
    const reasons = problems.map((p) => `invalid: ${p}`);
    return { legal: false, reasons, reason: reasons[0], overlaps: 0, pairs: [] };
  }
  const { siteW, rows } = inst.chip;
  const reasons = [];
  const ids = Object.keys(positions).sort();
  for (const id of ids) {
    const p = positions[id];
    const w = cellWidth(inst, id);
    if (Math.abs(p.x / siteW - roundHalfEven(p.x / siteW)) > EPS) {
      reasons.push(`${id}: x=${pyFloat(p.x)} not site-aligned`);
    }
    if (!rows.some((r) => Math.abs(p.y - r) <= EPS)) {
      reasons.push(`${id}: y=${pyFloat(p.y)} not on a row bottom [${rows.map(pyFloat).join(", ")}]`);
    }
    if (!inChip(inst, p.x, w, p.y)) {
      reasons.push(`${id}: outside chip`);
    }
    if (fixedMode && fixed[id] && (Math.abs(p.x - fixed[id].x) > EPS || Math.abs(p.y - fixed[id].y) > EPS)) {
      reasons.push(`${id}: fixed macro moved`);
    }
  }
  const pairs = [];
  for (let i = 0; i < ids.length; i++) {
    for (let j = i + 1; j < ids.length; j++) {
      const a = ids[i], b = ids[j];
      const pa = positions[a], pb = positions[b];
      if (!sameRow(pa.y, pb.y)) continue;
      if (intervalsOverlap(pa.x, pa.x + cellWidth(inst, a), pb.x, pb.x + cellWidth(inst, b))) {
        pairs.push([a, b]);
        reasons.push(`overlap ${a} vs ${b} on row y=${pyFloat(pa.y)}`);
      }
    }
  }
  return { legal: reasons.length === 0, reasons, reason: reasons.length === 0 ? "ok" : reasons[0], overlaps: pairs.length, pairs };
}

/** The five rules as individual boolean checks (the lab's badge bar): ROW, SITE, BOUNDS, FIXED, OVERLAP. */
export function ruleChecks(inst, positions, { fixedMode = true } = {}) {
  const problems = validatePositions(inst, positions);
  if (problems.length) {
    return { SITE: false, ROW: false, BOUNDS: false, FIXED: false, OVERLAP: false, invalid: problems };
  }
  const { siteW, rows } = inst.chip;
  const fixed = inst.fixed || {};
  const ids = Object.keys(positions).sort();
  let site = true, row = true, bounds = true, fixedOk = true;
  for (const id of ids) {
    const p = positions[id];
    const w = cellWidth(inst, id);
    if (Math.abs(p.x / siteW - roundHalfEven(p.x / siteW)) > EPS) site = false;
    if (!rows.some((r) => Math.abs(p.y - r) <= EPS)) row = false;
    if (!inChip(inst, p.x, w, p.y)) bounds = false;
    if (fixedMode && fixed[id] && (Math.abs(p.x - fixed[id].x) > EPS || Math.abs(p.y - fixed[id].y) > EPS)) fixedOk = false;
  }
  return { SITE: site, ROW: row, BOUNDS: bounds, FIXED: fixedOk, OVERLAP: legalityReport(inst, positions, { fixedMode }).pairs.length === 0, invalid: [] };
}

export function isLegal(inst, positions, opts) {
  return legalityReport(inst, positions, opts).legal;
}

/* ------------------------------------------------------------------ solvers */

/** greedy snap: snap only, no overlap repair; fixed macros keep their exact position. */
export function greedySnap(inst, positions) {
  const fixed = inst.fixed || {};
  const out = clonePositions(positions);
  for (const [id, p] of Object.entries(out)) {
    if (fixed[id]) { out[id] = { x: fixed[id].x, y: fixed[id].y }; continue; }
    out[id] = { x: snapX(p.x, cellWidth(inst, id), inst), y: snapY(p.y, inst) };
  }
  return out;
}

function tryPlace(inst, start, occupied, w) {
  const W = inst.chip.W;
  let xx = start;
  for (let guard = 0; guard < W + 2; guard++) {
    let hit = null;
    for (const [o0, o1] of occupied) {
      if (intervalsOverlap(xx, xx + w, o0, o1)) { hit = o1; break; }
    }
    if (hit === null) return xx + w <= W ? xx : null;
    xx = hit;
  }
  return null;
}

/**
 * overlap removal (= Tetris-lite): snap, group non-fixed cells by nearest row (first row on tie),
 * per row sort by (snapped x, id) and pack left to right past blocked intervals (fixed macros on
 * that row + already placed cells); overflow clamps to W-w and the packing STAYS illegal.
 */
export function overlapRemove(inst, positions) {
  const fixed = inst.fixed || {};
  const { W, rows } = inst.chip;
  const snapped = greedySnap(inst, positions);
  const byRow = rows.map(() => []);
  for (const id of Object.keys(snapped)) {
    if (fixed[id]) continue;
    const y = snapped[id].y;
    let ri = 0;
    for (let i = 1; i < rows.length; i++) if (Math.abs(rows[i] - y) < Math.abs(rows[ri] - y)) ri = i;
    byRow[ri].push(id);
  }
  const out = clonePositions(snapped);
  for (const [fid, fp] of Object.entries(fixed)) out[fid] = { x: fp.x, y: fp.y };
  for (let ri = 0; ri < rows.length; ri++) {
    const rowY = rows[ri];
    const ids = byRow[ri];
    if (!ids.length) continue;
    let blocked = [];
    for (const [fid, fp] of Object.entries(fixed)) {
      if (Math.abs(fp.y - rowY) <= EPS) blocked.push([fp.x, fp.x + cellWidth(inst, fid)]);
    }
    blocked.sort((a, b) => a[0] - b[0]);
    let cursor = 0;
    const sorted = [...ids].sort((a, b) => snapped[a].x - snapped[b].x || (a < b ? -1 : a > b ? 1 : 0));
    for (const id of sorted) {
      const w = cellWidth(inst, id);
      let x = Math.max(cursor, snapX(snapped[id].x, w, inst));
      let moved = true;
      while (moved) {
        moved = false;
        for (const [b0, b1] of blocked) {
          if (intervalsOverlap(x, x + w, b0, b1)) { x = b1; moved = true; }
        }
      }
      if (x + w > W) x = Math.max(0, W - w); // overflow clamp: stays illegal
      out[id] = { x, y: rowY };
      cursor = x + w;
      blocked = [...blocked, [x, x + w]].sort((a, b) => a[0] - b[0]);
    }
  }
  return out;
}

/**
 * Tetris-style packing (Lab 07): NEAREST-ROW ASSIGNMENT FIRST, frozen after — no cross-row
 * moves. Then per row a left-to-right slot fill in ORIGINAL-x order (ties by id = placement
 * order, NOT snapped-x order like overlapRemove). Slot start = max(cursor, snap(original x));
 * push past blocked intervals (fixed macros on the row + already placed cells); overflow
 * clamps to W-w and the packing STAYS illegal. On the tiny_legal overlap starter:
 * A(4,2), B(6,2), C(8,2) — disp 6, HPWL 32.
 */
export function tetrisPack(inst, positions) {
  const fixed = inst.fixed || {};
  const { W, rows } = inst.chip;
  const out = clonePositions(positions);
  for (const [fid, fp] of Object.entries(fixed)) out[fid] = { x: fp.x, y: fp.y };
  const byRow = rows.map(() => []);
  for (const [id, p] of Object.entries(positions)) {
    if (fixed[id]) continue;
    byRow[rows.indexOf(nearestRow(p.y, rows))].push(id);
  }
  for (let ri = 0; ri < rows.length; ri++) {
    const rowY = rows[ri];
    const ids = byRow[ri];
    if (!ids.length) continue;
    let blocked = [];
    for (const [fid, fp] of Object.entries(fixed)) {
      if (Math.abs(fp.y - rowY) <= EPS) blocked.push([fp.x, fp.x + cellWidth(inst, fid)]);
    }
    blocked.sort((a, b) => a[0] - b[0]);
    let cursor = 0;
    const sorted = [...ids].sort((a, b) => positions[a].x - positions[b].x || (a < b ? -1 : a > b ? 1 : 0));
    for (const id of sorted) {
      const w = cellWidth(inst, id);
      let x = Math.max(cursor, snapX(positions[id].x, w, inst));
      let moved = true;
      while (moved) {
        moved = false;
        for (const [b0, b1] of blocked) {
          if (intervalsOverlap(x, x + w, b0, b1)) { x = b1; moved = true; }
        }
      }
      if (x + w > W) x = Math.max(0, W - w); // overflow clamp: stays illegal
      out[id] = { x, y: rowY };
      cursor = x + w;
      blocked = [...blocked, [x, x + w]].sort((a, b) => a[0] - b[0]);
    }
  }
  return out;
}

/**
 * CANONICAL Abacus (bug fix a — = common/solvers.py abacus_lite): process non-fixed cells by
 * increasing ORIGINAL x, ties by id; for each row (in rows order) the candidate is the FIRST
 * feasible start among [snap(x), 0] (0 only as fallback); keep the min L1 cost vs the original
 * position; a tie within TIE=1e-12 goes to the smaller x; a full tie keeps the first row tried.
 * On the tiny_legal overlap starter: disp 4, HPWL 38, B(4,0), C(4,4).
 */
export function abacusLite(inst, positions) {
  const fixed = inst.fixed || {};
  const { rows } = inst.chip;
  const origin = clonePositions(positions);
  const free = Object.keys(inst.cells).filter((id) => !fixed[id] && origin[id]);
  const order = [...free].sort((a, b) => origin[a].x - origin[b].x || (a < b ? -1 : a > b ? 1 : 0));
  const placed = {};
  for (const [fid, fp] of Object.entries(fixed)) placed[fid] = { x: fp.x, y: fp.y };
  for (const id of order) {
    const w = cellWidth(inst, id);
    let best = null;
    let bestCost = Infinity;
    for (const rowY of rows) {
      const occupied = Object.entries(placed)
        .filter(([, p]) => Math.abs(p.y - rowY) <= EPS)
        .map(([oid, p]) => [p.x, p.x + cellWidth(inst, oid)])
        .sort((a, b) => a[0] - b[0]);
      const prefer = snapX(origin[id].x, w, inst);
      let cand = tryPlace(inst, prefer, occupied, w);
      if (cand === null) cand = tryPlace(inst, 0, occupied, w);
      if (cand === null) continue;
      const cost = Math.abs(cand - origin[id].x) + Math.abs(rowY - origin[id].y);
      if (cost < bestCost - TIE || (Math.abs(cost - bestCost) <= TIE && (best === null || cand < best.x))) {
        bestCost = cost;
        best = { x: cand, y: rowY };
      }
    }
    if (best === null) best = { x: snapX(origin[id].x, w, inst), y: snapY(origin[id].y, inst) };
    placed[id] = best;
  }
  const snapped = greedySnap(inst, positions);
  const out = {};
  for (const id of Object.keys(inst.cells)) out[id] = placed[id] || snapped[id];
  return out;
}

/* ------------------------------------------------------------------ metrics */

/** L1 displacement on lower-left corners. movableOnly=true skips fixed cells (rule D side view). */
export function totalDisplacement(inst, from, to, movableOnly = false) {
  const fixed = inst.fixed || {};
  let s = 0;
  for (const [id, p0] of Object.entries(from)) {
    if (movableOnly && fixed[id]) continue;
    const p1 = to[id];
    if (!p1) continue;
    s += Math.abs(p1.x - p0.x) + Math.abs(p1.y - p0.y);
  }
  return s;
}

/** Max over cells of the L1 move (min-max probe). */
export function maxPerCellDisplacement(inst, from, to) {
  let m = 0;
  for (const [id, p0] of Object.entries(from)) {
    const p1 = to[id];
    if (!p1) continue;
    m = Math.max(m, Math.abs(p1.x - p0.x) + Math.abs(p1.y - p0.y));
  }
  return m;
}

/** HPWL on cell CENTERS (x + w/2, y + rowH/2), every net once. */
export function hpwlNet(inst, net, positions) {
  const { rowH } = inst.chip;
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const id of net) {
    const p = positions[id];
    if (!p) continue;
    const cx = p.x + cellWidth(inst, id) / 2;
    const cy = p.y + rowH / 2;
    if (cx < minX) minX = cx;
    if (cx > maxX) maxX = cx;
    if (cy < minY) minY = cy;
    if (cy > maxY) maxY = cy;
  }
  if (minX === Infinity) return 0;
  return maxX - minX + (maxY - minY);
}

export function totalHpwl(inst, positions) {
  return inst.nets.reduce((s, n) => s + hpwlNet(inst, n, positions), 0);
}

/** cost = HPWL + lambda * displacement. */
export function cost(inst, positions, origin, lambda = 1) {
  return totalHpwl(inst, positions) + lambda * totalDisplacement(inst, origin, positions);
}

/* ------------------------------------------------------------------ toy-bound conveniences (running instance) */

export function snapXToy(x, w = 1) { return snapX(x, w, TINY); }
export function snapYToy(y) { return snapY(y, TINY); }
export function legalityReportToy(positions, opts) { return legalityReport(TINY, positions, opts); }
export function ruleChecksToy(positions, opts) { return ruleChecks(TINY, positions, opts); }
export function greedySnapToy(positions) { return greedySnap(TINY, positions); }
export function overlapRemoveToy(positions) { return overlapRemove(TINY, positions); }
export function tetrisPackToy(positions) { return tetrisPack(TINY, positions); }
export function abacusLiteToy(positions) { return abacusLite(TINY, positions); }
export function totalHpwlToy(positions) { return totalHpwl(TINY, positions); }
export function totalDisplacementToy(from, to, movableOnly = false) { return totalDisplacement(TINY, from, to, movableOnly); }
export function costToy(positions, origin, lambda = 1) { return cost(TINY, positions, origin, lambda); }
