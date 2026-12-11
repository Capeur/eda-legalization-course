// Lab 10 browser lab — owns the side-by-side "Apply Global" / "Apply Detailed" pipeline runner with
// per-run metrics (legality, disp, HPWL, runtime) (CURRICULUM_MAP Lab 10).
//   global   = greedySnap + one left-to-right pass per row  (C.overlapRemove) — fast, frozen rows
//   detailed = C.abacusLite — every row tried per cell, min L1, smaller-x tie-break
// Toy goldens (overlap starter): global LEGAL disp 6 / HPWL 32 (A(4,2) B(6,2) C(8,2));
// detailed LEGAL disp 4 / HPWL 38 (B(4,0) C(4,4)). Runtime is measured live (avg of 200 runs).
// Anti-gaming: nothing passes on load / Start / Reset; quizzes need an explicit answer, the pipeline
// challenges need the learner's own Apply clicks.
import * as C from "../../../assets/legalization-core.js";
import { createBoard } from "../../../assets/lab-board.js";

const START = C.clonePositions(C.OVERLAP_PLACEMENT);
const GLOBAL = C.overlapRemove(C.TINY, START);      // the global pipeline: snap + row pack
const DETAILED = C.abacusLite(C.TINY, START);        // the detailed pipeline: multi-row Abacus
const state = { globalApplied: false, detailedApplied: false, animating: false, passed: new Set(), quiz: {} };

const fmt = (x) => (Number.isInteger(x) ? String(x) : String(Math.round(x * 10) / 10));
const metricsOf = (pos) => ({
  legal: C.legalityReport(C.TINY, pos).legal,
  ov: C.legalityReport(C.TINY, pos).overlaps,
  disp: C.totalDisplacement(C.TINY, START, pos),
  hpwl: C.totalHpwl(C.TINY, pos),
});

function timeUs(fn) {
  const t0 = performance.now();
  for (let i = 0; i < 200; i++) fn();
  return (performance.now() - t0) * 1000 / 200;   // µs per call
}

const CHALLENGES = [
  { id: "pipe", quiz: ["snap + one left-to-right pass per row", "every row tried per cell", "a λ-weighted cost search", "random restarts until legal"], correct: 0,
    text: "The GLOBAL pipeline is… (choose, then Check)" },
  { id: "det", quiz: ["tries every row for every cell, min L1, smaller-x tie-break", "never changes a cell's row", "only packs row y=2", "ignores fixed macros"], correct: 0,
    text: "The DETAILED pipeline (Abacus) is… (choose, then Check)" },
  { id: "gres", needsGlobal: true,
    text: "Apply Global, then Check: LEGAL, disp 6, HPWL 32 — A(4,2) B(6,2) C(8,2), rows frozen.",
    check: () => { const m = metricsOf(GLOBAL); return m.legal && m.disp === 6 && m.hpwl === 32 &&
      GLOBAL.A.x === 4 && GLOBAL.A.y === 2 && GLOBAL.B.x === 6 && GLOBAL.B.y === 2 && GLOBAL.C.x === 8 && GLOBAL.C.y === 2; } },
  { id: "dres", needsDetailed: true,
    text: "Apply Detailed, then Check: LEGAL, disp 4, HPWL 38 — B(4,0), C(4,4).",
    check: () => { const m = metricsOf(DETAILED); return m.legal && m.disp === 4 && m.hpwl === 38 &&
      DETAILED.B.x === 4 && DETAILED.B.y === 0 && DETAILED.C.x === 4 && DETAILED.C.y === 4; } },
  { id: "both", needsBoth: true,
    text: "Apply BOTH, then Check: detailed wins displacement (4 < 6) while global wins HPWL (32 < 38).",
    check: () => { const g = metricsOf(GLOBAL), d = metricsOf(DETAILED);
      return state.globalApplied && state.detailedApplied && g.legal && d.legal && d.disp < g.disp && g.hpwl < d.hpwl; } },
];

/* ---- traces for the animations (same rules as the engine functions, plus the decision log) ---- */
function globalTrace() {
  const inst = C.TINY;
  const snapped = C.greedySnap(inst, START);
  const rows = inst.chip.rows;
  const byRow = rows.map(() => []);
  for (const [id, p] of Object.entries(snapped)) {
    if (inst.fixed[id]) continue;
    byRow[rows.indexOf(C.nearestRow(p.y, rows))].push(id);
  }
  const lines = [], stepLines = [], steps = [];
  const cur = C.clonePositions(snapped);
  for (const [fid, fp] of Object.entries(inst.fixed)) cur[fid] = { x: fp.x, y: fp.y };
  for (let ri = 0; ri < rows.length; ri++) {
    const rowY = rows[ri];
    const ids = byRow[ri];
    if (!ids.length) continue;
    let blocked = Object.entries(inst.fixed)
      .filter(([, fp]) => Math.abs(fp.y - rowY) <= C.EPS)
      .map(([fid, fp]) => [fp.x, fp.x + C.cellWidth(inst, fid)]).sort((a, b) => a[0] - b[0]);
    let cursor = 0;
    const sorted = [...ids].sort((a, b) => snapped[a].x - snapped[b].x || (a < b ? -1 : 1));
    lines.push(`row y=${rowY}: one pass, order [${sorted.join(", ")}]`);
    for (const id of sorted) {
      const w = C.cellWidth(inst, id);
      let x = Math.max(cursor, C.snapX(snapped[id].x, w, inst));
      let moved = true;
      while (moved) {
        moved = false;
        for (const [b0, b1] of blocked) if (C.intervalsOverlap(x, x + w, b0, b1)) { x = b1; moved = true; }
      }
      if (x + w > inst.chip.W) x = Math.max(0, inst.chip.W - w);
      const line = `${id}: snap x=${C.snapX(snapped[id].x, w, inst)} → slot x=${x} (cursor ${x + w})`;
      lines.push(line); stepLines.push(line);
      cur[id] = { x, y: rowY };
      cursor = x + w;
      blocked = [...blocked, [x, x + w]].sort((a, b) => a[0] - b[0]);
      steps.push(C.clonePositions(cur));
    }
  }
  lines.push("done: single pass per row, rows frozen after snap");
  return { lines, stepLines, steps, final: cur };
}

function tryPlace(inst, start, occupied, w) {
  const W = inst.chip.W;
  let xx = start;
  for (let guard = 0; guard < W + 2; guard++) {
    let hit = null;
    for (const [o0, o1] of occupied) if (C.intervalsOverlap(xx, xx + w, o0, o1)) { hit = o1; break; }
    if (hit === null) return xx + w <= W ? xx : null;
    xx = hit;
  }
  return null;
}

function detailedTrace() {
  const inst = C.TINY;
  const origin = C.clonePositions(START);
  const free = Object.keys(inst.cells).filter((id) => !inst.fixed[id] && origin[id]);
  const order = [...free].sort((a, b) => origin[a].x - origin[b].x || (a < b ? -1 : 1));
  const placed = {};
  for (const [fid, fp] of Object.entries(inst.fixed)) placed[fid] = { x: fp.x, y: fp.y };
  const lines = [], stepLines = [], steps = [];
  for (const id of order) {
    const w = C.cellWidth(inst, id);
    const cands = [];
    let best = null, bestCost = Infinity;
    for (const rowY of inst.chip.rows) {
      const occupied = Object.entries(placed)
        .filter(([, p]) => Math.abs(p.y - rowY) <= C.EPS)
        .map(([oid, p]) => [p.x, p.x + C.cellWidth(inst, oid)]).sort((a, b) => a[0] - b[0]);
      let cand = tryPlace(inst, C.snapX(origin[id].x, w, inst), occupied, w);
      if (cand === null) cand = tryPlace(inst, 0, occupied, w);
      const cost = cand === null ? null : Math.abs(cand - origin[id].x) + Math.abs(rowY - origin[id].y);
      cands.push(`y=${rowY}:${cand === null ? "—" : cand + " (cost " + cost + ")"}`);
      if (cand !== null && (cost < bestCost - C.TIE || (Math.abs(cost - bestCost) <= C.TIE && (best === null || cand < best.x)))) {
        bestCost = cost; best = { x: cand, y: rowY };
      }
    }
    if (best === null) best = { x: C.snapX(origin[id].x, w, inst), y: C.snapY(origin[id].y, inst) };
    placed[id] = best;
    const line = `${id}: rows tried [${cands.join(", ")}] → chosen (${best.x}, ${best.y}), cost ${bestCost}`;
    lines.push(line); stepLines.push(line);
    const snap = C.clonePositions(placed);
    for (const id2 of Object.keys(inst.cells)) if (!snap[id2]) snap[id2] = origin[id2];
    steps.push(snap);
  }
  lines.push("done: every cell tried on every row — multi-row detailed move");
  return { lines, stepLines, steps, final: DETAILED };
}

/* ---- view ---- */
const netsBox = document.getElementById("nets");
const board = createBoard(document.getElementById("board"), {
  positions: START,
  showNets: () => netsBox.checked,
  markOverlaps: true,
  onChange() { renderLive(); },
});
netsBox.addEventListener("change", () => board.redraw());

const dispEl = document.getElementById("disp");
const hpwlEl = document.getElementById("hpwl");
const ovEl = document.getElementById("ov");
const verdictEl = document.getElementById("verdict");
const logEl = document.getElementById("runlog");
const listEl = document.getElementById("challenges");
const scoreEl = document.getElementById("score");

function renderLive() {
  const p = board.getPositions();
  const rep = C.legalityReport(C.TINY, p);
  dispEl.textContent = fmt(C.totalDisplacement(C.TINY, START, p));
  hpwlEl.textContent = String(C.totalHpwl(C.TINY, p));
  ovEl.textContent = String(rep.overlaps);
  verdictEl.textContent = rep.legal ? "LEGAL" : `ILLEGAL (${rep.overlaps} overlap${rep.overlaps === 1 ? "" : "s"})`;
  verdictEl.className = rep.legal ? "legal" : "illegal";
  verdictEl.id = "verdict";
}

function fillRow(run, m, us) {
  const tr = document.querySelector(`#results tr[data-run="${run}"]`);
  const legalTd = tr.querySelector('[data-m="legal"]');
  legalTd.textContent = m.legal ? "LEGAL" : `ILLEGAL (${m.ov})`;
  legalTd.className = m.legal ? "ok" : "bad";
  tr.querySelector('[data-m="disp"]').textContent = fmt(m.disp);
  tr.querySelector('[data-m="hpwl"]').textContent = String(m.hpwl);
  tr.querySelector('[data-m="time"]').textContent = `${us.toFixed(1)} µs`;
}

function renderChallenges(evaluate) {
  let n = 0;
  listEl.innerHTML = "";
  for (const ch of CHALLENGES) {
    let pass = false;
    if (evaluate) {
      if (ch.quiz) pass = state.quiz[ch.id] === ch.correct;
      else if (ch.needsGlobal && state.globalApplied) { try { pass = !!ch.check(); } catch (e) { pass = false; } }
      else if (ch.needsDetailed && state.detailedApplied) { try { pass = !!ch.check(); } catch (e) { pass = false; } }
      else if (ch.needsBoth) { try { pass = !!ch.check(); } catch (e) { pass = false; } }
      if (pass) state.passed.add(ch.id); else state.passed.delete(ch.id);
    } else if (state.passed.has(ch.id)) pass = true;
    if (pass) n++;
    const li = document.createElement("li");
    li.className = pass ? "pass" : "fail";
    li.dataset.ch = ch.id;
    let inner = `<span class="st">${pass ? "PASS" : "—"}</span> ${ch.text}`;
    if (ch.quiz) {
      inner += `<div class="quiz" data-quiz="${ch.id}">` +
        ch.quiz.map((v, k) => `<label><input type="radio" name="quiz-${ch.id}" value="${k}"> ${v}</label>`).join("") +
        `</div>`;
    }
    li.innerHTML = inner;
    listEl.appendChild(li);
  }
  for (const r of document.querySelectorAll(".quiz input")) {
    r.addEventListener("change", () => { state.quiz[r.name.replace("quiz-", "")] = parseInt(r.value, 10); });
  }
  scoreEl.textContent = `${n} / ${CHALLENGES.length} passed`;
  scoreEl.dataset.passed = String(n);
}

let timers = [];
function later(fn, ms) { timers.push(setTimeout(fn, ms)); }

function runPipeline(run) {
  if (state.animating) return;
  const isGlobal = run === "global";
  const trace = isGlobal ? globalTrace() : detailedTrace();
  const final = isGlobal ? GLOBAL : DETAILED;
  const us = isGlobal ? timeUs(() => C.overlapRemove(C.TINY, START)) : timeUs(() => C.abacusLite(C.TINY, START));
  state.animating = true;
  if (isGlobal) state.globalApplied = true; else state.detailedApplied = true;
  board.setPositions(START);
  logEl.innerHTML = "";
  const li0 = document.createElement("li");
  li0.textContent = isGlobal ? "GLOBAL pipeline: snap all, then one pass per row" : "DETAILED pipeline: every cell × every row (Abacus)";
  li0.dataset.run = run;
  logEl.appendChild(li0);
  let i = 0;
  const tick = () => {
    if (i < trace.steps.length) {
      board.setPositions(trace.steps[i]);
      const li = document.createElement("li");
      li.textContent = trace.stepLines[i];
      li.dataset.run = run;
      logEl.appendChild(li);
      i++;
      later(tick, 420);
    } else {
      board.setPositions(final);
      const tail = trace.lines.filter((l) => !trace.stepLines.includes(l));
      for (const l of tail) {
        const li = document.createElement("li");
        li.textContent = l;
        li.dataset.run = run;
        logEl.appendChild(li);
      }
      fillRow(run, metricsOf(final), us);
      state.animating = false;
      renderLive();
      renderChallenges(false);
    }
  };
  later(tick, 350);
}

document.getElementById("apply-global").addEventListener("click", () => runPipeline("global"));
document.getElementById("apply-detailed").addEventListener("click", () => runPipeline("detailed"));
document.getElementById("reset").addEventListener("click", () => {
  state.globalApplied = false; state.detailedApplied = false; state.animating = false;
  state.passed.clear(); state.quiz = {};
  for (const t of timers) clearTimeout(t);
  timers = [];
  for (const run of ["global", "detailed"]) {
    const tr = document.querySelector(`#results tr[data-run="${run}"]`);
    for (const m of ["legal", "disp", "hpwl", "time"]) {
      const td = tr.querySelector(`[data-m="${m}"]`);
      td.textContent = "—"; td.className = "";
    }
  }
  logEl.innerHTML = `<li class="hint">nothing run yet — pick a pipeline</li>`;
  board.setPositions(START);
  renderLive();
  renderChallenges(false);
});
document.getElementById("check").addEventListener("click", () => renderChallenges(true));

renderLive();
renderChallenges(false);
window.__lab = { state, board, GLOBAL, DETAILED, START, runPipeline, metricsOf };   // test hook
