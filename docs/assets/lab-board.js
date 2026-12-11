/**
 * lab-board.js — shared drag board for the legalization browser labs.
 * Pure view of shared/legalization-core.js: never touches challenge state.
 * Lives in docs/assets/ next to legalization-core.js (import "./legalization-core.js").
 *
 * Options (all optional, defaults keep the 12x6 toy board of Labs 02-07):
 *   positions  initial placement (default TINY float starter)
 *   inst       instance to draw (default C.TINY) — Lab 08 switches macro_block / macro_jam
 *   showNets   boolean | () => bool
 *   markOverlaps  draw red frames on overlapping pairs
 *   fixedMode  () => bool for the FIXED rule in the overlap check (default () => true)
 *   zones      true → hatch the forbidden zone of every fixed macro (Lab 08's widget);
 *              or an explicit list [{x0,y0,x1,y1,label}]
 *   onChange(pos, id)
 */
import * as C from "./legalization-core.js";

const COLORS = { A: "#0f6b5c", B: "#b45309", C: "#9f1239", D: "#5b21b6", E: "#0369a1", F: "#4d7c0f", M: "#be185d" };

export function createBoard(canvas, opts = {}) {
  const ctx = canvas.getContext("2d");
  let INST = opts.inst || C.TINY;
  let W, H, CELLS, ROWS, ROWH;
  const fixedMode = typeof opts.fixedMode === "function" ? opts.fixedMode : () => true;
  const pos = C.clonePositions(opts.positions || INST.starters.float);
  let drag = null;

  function initInstance(inst) {
    INST = inst;
    W = INST.chip.W; H = INST.chip.H;
    CELLS = Object.keys(INST.cells);
    ROWS = INST.chip.rows;
    ROWH = INST.chip.rowH;
  }
  initInstance(INST);

  function scale() { return canvas.width / W; }
  function toChip(ev) {
    const r = canvas.getBoundingClientRect();
    const px = (ev.clientX - r.left) * (canvas.width / r.width);
    const py = (ev.clientY - r.top) * (canvas.height / r.height);
    const s = scale();
    return { x: px / s, y: H - py / s };
  }
  function clampP(id, p) {
    const w = C.cellWidth(INST, id);
    return { x: Math.max(0, Math.min(W - w, Math.round(p.x * 4) / 4)),
             y: Math.max(0, Math.min(H - ROWH, Math.round(p.y * 4) / 4)) };
  }
  function cellAt(q) {
    for (let i = CELLS.length - 1; i >= 0; i--) {
      const id = CELLS[i], p = pos[id], w = C.cellWidth(INST, id);
      if (q.x >= p.x && q.x < p.x + w && q.y >= p.y && q.y < p.y + ROWH) return id;
    }
    return null;
  }
  function notify(id) {
    if (opts.onChange) opts.onChange(C.clonePositions(pos), id);
    draw();
  }
  /** Hatched, dashed "forbidden zone" rects (Lab 08's locked-macro widget). */
  function zones() {
    if (!opts.zones) return [];
    if (opts.zones === true) {
      return Object.entries(INST.fixed || {}).map(([id, p]) => ({
        x0: p.x, y0: p.y, x1: p.x + C.cellWidth(INST, id), y1: p.y + ROWH, label: `locked ${id}`,
      }));
    }
    return opts.zones;
  }
  function drawZones() {
    const s = scale();
    for (const z of zones()) {
      const x0 = z.x0 * s, y1 = (H - z.y1) * s, w = (z.x1 - z.x0) * s, h = (z.y1 - z.y0) * s;
      ctx.save();
      ctx.beginPath(); ctx.rect(x0, y1, w, h); ctx.clip();
      ctx.strokeStyle = "rgba(239, 108, 0, 0.55)";
      ctx.lineWidth = 1.4;
      for (let d = -h; d < w + h; d += 7) {
        ctx.beginPath(); ctx.moveTo(x0 + d, y1 + h); ctx.lineTo(x0 + d + h, y1); ctx.stroke();
      }
      ctx.restore();
      ctx.strokeStyle = "rgba(239, 108, 0, 0.95)";
      ctx.lineWidth = 2;
      ctx.setLineDash([6, 4]);
      ctx.strokeRect(x0, y1, w, h);
      ctx.setLineDash([]);
      ctx.fillStyle = "rgba(239, 108, 0, 0.95)";
      ctx.font = `700 ${Math.max(10, 0.45 * s)}px sans-serif`;
      ctx.fillText(z.label || "forbidden", x0 + 4, y1 + Math.max(12, 0.5 * s));
      ctx.lineWidth = 1;
    }
  }
  function draw() {
    const s = scale();
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    // chip
    ctx.fillStyle = "var(--lab-chip, #efe8db)";
    ctx.fillRect(0, 0, W * s, H * s);
    // row bands
    ctx.fillStyle = "var(--lab-row, rgba(15,107,92,0.08))";
    for (const y of ROWS) ctx.fillRect(0, (H - y - ROWH) * s, W * s, ROWH * s);
    // site grid
    ctx.strokeStyle = "var(--lab-grid, #d5cdc0)";
    ctx.lineWidth = 1;
    for (let x = 0; x <= W; x++) { ctx.beginPath(); ctx.moveTo(x * s, 0); ctx.lineTo(x * s, H * s); ctx.stroke(); }
    for (let y = 0; y <= H; y++) { ctx.beginPath(); ctx.moveTo(0, y * s); ctx.lineTo(W * s, y * s); ctx.stroke(); }
    // row bottom labels
    ctx.fillStyle = "var(--muted, #5c675f)";
    ctx.font = `${Math.max(10, 0.5 * s)}px ui-monospace, monospace`;
    for (const y of ROWS) ctx.fillText(`y=${y}`, 2, (H - y) * s - 3);
    // nets
    const netsOn = typeof opts.showNets === "function" ? opts.showNets() : !!opts.showNets;
    if (netsOn) {
      ctx.strokeStyle = "var(--lab-net, #9f1239)";
      ctx.globalAlpha = 0.35;
      ctx.setLineDash([5, 4]);
      for (const net of INST.nets) {
        let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
        for (const id of net) { const p = pos[id], w = C.cellWidth(INST, id);
          x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x + w); y0 = Math.min(y0, p.y); y1 = Math.max(y1, p.y + ROWH); }
        ctx.strokeRect(x0 * s, (H - y1) * s, (x1 - x0) * s, (y1 - y0) * s);
      }
      ctx.setLineDash([]);
      ctx.globalAlpha = 1;
    }
    // forbidden zones under the cells
    drawZones();
    // transient highlight (e.g. the row-assignment phase of Lab 07)
    const hl = typeof opts.highlight === "function" ? opts.highlight() : (opts.highlight || []);
    if (hl && hl.length) {
      ctx.strokeStyle = "var(--accent, #0f6b5c)";
      ctx.lineWidth = 3;
      for (const id of hl) {
        const p = pos[id]; if (!p) continue;
        const w = C.cellWidth(INST, id);
        ctx.strokeRect(p.x * s - 3, (H - p.y - ROWH) * s - 3, w * s + 6, ROWH * s + 6);
      }
      ctx.lineWidth = 1;
    }
    // cells at their EXACT footprints [x, x+w) x [y, y+rowH)
    for (const id of CELLS) {
      const p = pos[id], w = C.cellWidth(INST, id), h = ROWH;
      ctx.fillStyle = COLORS[id] || "#666";
      ctx.fillRect(p.x * s, (H - p.y - h) * s, w * s, h * s);
      ctx.strokeStyle = "rgba(0,0,0,0.35)";
      ctx.strokeRect(p.x * s, (H - p.y - h) * s, w * s, h * s);
      ctx.fillStyle = "#fff";
      ctx.font = `bold ${Math.max(11, 0.8 * s)}px sans-serif`;
      ctx.textAlign = "center";
      ctx.fillText(id, (p.x + w / 2) * s, (H - p.y - h / 2) * s + 4);
      ctx.textAlign = "left";
    }
    // mark overlapping pairs
    if (opts.markOverlaps) {
      const rep = C.legalityReport(INST, pos, { fixedMode: fixedMode() });
      ctx.strokeStyle = "#dc2626";
      ctx.lineWidth = 3;
      for (const [a, b] of rep.pairs) {
        for (const id of [a, b]) {
          const p = pos[id], w = C.cellWidth(INST, id), h = ROWH;
          ctx.strokeRect(p.x * s - 2, (H - p.y - h) * s - 2, w * s + 4, h * s + 4);
        }
      }
      ctx.lineWidth = 1;
    }
  }
  canvas.addEventListener("pointerdown", (ev) => {
    const id = cellAt(toChip(ev));
    if (!id) return;
    ev.preventDefault();
    canvas.setPointerCapture(ev.pointerId);
    drag = id;
    const p = clampP(id, toChip(ev));
    if (p.x !== pos[id].x || p.y !== pos[id].y) { pos[id] = p; notify(id); }
  });
  canvas.addEventListener("pointermove", (ev) => {
    if (!drag) return;
    const p = clampP(drag, toChip(ev));
    if (p.x !== pos[drag].x || p.y !== pos[drag].y) { pos[drag] = p; notify(drag); }
  });
  const up = () => { drag = null; };
  canvas.addEventListener("pointerup", up);
  canvas.addEventListener("pointercancel", up);
  // keyboard: arrows move the last-touched cell
  let focusId = CELLS[0];
  canvas.tabIndex = 0;
  canvas.addEventListener("keydown", (ev) => {
    const d = { ArrowLeft: [-0.5, 0], ArrowRight: [0.5, 0], ArrowUp: [0, 0.5], ArrowDown: [0, -0.5] }[ev.key];
    if (!d) return;
    ev.preventDefault();
    const p = clampP(focusId, { x: pos[focusId].x + d[0], y: pos[focusId].y + d[1] });
    pos[focusId] = p; notify(focusId);
  });
  canvas.addEventListener("pointerdown", (ev) => { const id = cellAt(toChip(ev)); if (id) focusId = id; });
  draw();
  return {
    getPositions: () => C.clonePositions(pos),
    setPositions(p) { for (const id of CELLS) pos[id] = { x: p[id].x, y: p[id].y }; draw(); if (opts.onChange) opts.onChange(this.getPositions(), null); },
    setInstance(inst, positions) {
      initInstance(inst);
      for (const k of Object.keys(pos)) delete pos[k];
      for (const id of CELLS) pos[id] = { x: positions[id].x, y: positions[id].y };
      drag = null;
      draw();
      if (opts.onChange) opts.onChange(this.getPositions(), null);
    },
    redraw: draw,
    hpwl: () => C.totalHpwl(INST, pos),
    get instance() { return INST; },
  };
}
