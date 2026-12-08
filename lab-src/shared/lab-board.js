/**
 * lab-board.js — shared drag board for the legalization browser labs (12x6 toy chip).
 * Pure view of shared/legalization-core.js (TINY): never touches challenge state.
 * Lives in docs/assets/ next to legalization-core.js (import "./legalization-core.js").
 */
import * as C from "./legalization-core.js";

const COLORS = { A: "#0f6b5c", B: "#b45309", C: "#9f1239", D: "#5b21b6", E: "#0369a1", F: "#4d7c0f" };

export function createBoard(canvas, opts = {}) {
  const ctx = canvas.getContext("2d");
  const W = C.CHIP_W, H = C.CHIP_H;                 // 12 x 6
  const pos = C.clonePositions(opts.positions || C.FLOAT_PLACEMENT);
  let drag = null;
  const listeners = [];
  const cellEls = {};   // not DOM — canvas; we keep hit order = CELLS reversed

  function scale() { return canvas.width / W; }
  function toChip(ev) {
    const r = canvas.getBoundingClientRect();
    const px = (ev.clientX - r.left) * (canvas.width / r.width);
    const py = (ev.clientY - r.top) * (canvas.height / r.height);
    const s = scale();
    return { x: px / s, y: H - py / s };
  }
  function clampP(id, p) {
    const w = C.cellWidth(C.TINY, id);
    return { x: Math.max(0, Math.min(W - w, Math.round(p.x * 4) / 4)),
             y: Math.max(0, Math.min(H - C.ROW_H, Math.round(p.y * 4) / 4)) };
  }
  function cellAt(q) {
    for (let i = C.CELLS.length - 1; i >= 0; i--) {
      const id = C.CELLS[i], p = pos[id], w = C.cellWidth(C.TINY, id);
      if (q.x >= p.x && q.x < p.x + w && q.y >= p.y && q.y < p.y + C.ROW_H) return id;
    }
    return null;
  }
  function notify(id) {
    if (opts.onChange) opts.onChange(C.clonePositions(pos), id);
    draw();
  }
  function draw() {
    const s = scale();
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    // chip
    ctx.fillStyle = "var(--lab-chip, #efe8db)";
    ctx.fillRect(0, 0, W * s, H * s);
    // row bands
    ctx.fillStyle = "var(--lab-row, rgba(15,107,92,0.08))";
    for (const y of C.ROW_YS) ctx.fillRect(0, (H - y - C.ROW_H) * s, W * s, C.ROW_H * s);
    // site grid
    ctx.strokeStyle = "var(--lab-grid, #d5cdc0)";
    ctx.lineWidth = 1;
    for (let x = 0; x <= W; x++) { ctx.beginPath(); ctx.moveTo(x * s, 0); ctx.lineTo(x * s, H * s); ctx.stroke(); }
    for (let y = 0; y <= H; y++) { ctx.beginPath(); ctx.moveTo(0, y * s); ctx.lineTo(W * s, y * s); ctx.stroke(); }
    // row bottom labels
    ctx.fillStyle = "var(--muted, #5c675f)";
    ctx.font = `${Math.max(10, 0.5 * s)}px ui-monospace, monospace`;
    for (const y of C.ROW_YS) ctx.fillText(`y=${y}`, 2, (H - y) * s - 3);
    // nets
    const netsOn = typeof opts.showNets === "function" ? opts.showNets() : !!opts.showNets;
    if (netsOn) {
      ctx.strokeStyle = "var(--lab-net, #9f1239)";
      ctx.globalAlpha = 0.35;
      ctx.setLineDash([5, 4]);
      for (const net of C.NETS) {
        let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
        for (const id of net) { const p = pos[id], w = C.cellWidth(C.TINY, id);
          x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x + w); y0 = Math.min(y0, p.y); y1 = Math.max(y1, p.y + C.ROW_H); }
        ctx.strokeRect(x0 * s, (H - y1) * s, (x1 - x0) * s, (y1 - y0) * s);
      }
      ctx.setLineDash([]);
      ctx.globalAlpha = 1;
    }
    // cells at their EXACT footprints [x, x+w) x [y, y+rowH)
    for (const id of C.CELLS) {
      const p = pos[id], w = C.cellWidth(C.TINY, id), h = C.ROW_H;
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
      const rep = C.legalityReport(C.TINY, pos);
      ctx.strokeStyle = "#dc2626";
      ctx.lineWidth = 3;
      for (const [a, b] of rep.pairs) {
        for (const id of [a, b]) {
          const p = pos[id], w = C.cellWidth(C.TINY, id), h = C.ROW_H;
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
  let focusId = C.CELLS[0];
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
    setPositions(p) { for (const id of C.CELLS) pos[id] = { x: p[id].x, y: p[id].y }; draw(); if (opts.onChange) opts.onChange(this.getPositions(), null); },
    redraw: draw,
    hpwl: () => C.totalHpwl(C.TINY, pos),
  };
}
