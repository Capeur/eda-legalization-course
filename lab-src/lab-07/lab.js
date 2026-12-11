// Lab 07 browser lab — owns "Apply Tetris" + the assign-then-pack animation (CURRICULUM_MAP Lab 07).
// Tetris (shared/legalization-core.js tetrisPack): nearest-row assignment FIRST (frozen — no
// cross-row moves afterwards), then per row a left-to-right slot fill in ORIGINAL-x order (ties by
// id = placement order, not snapped-x order). Golden on the overlap starter: A(4,2), B(6,2), C(8,2);
// disp 6, HPWL 32. Same HPWL as Lab 05's push-right here, different mechanism.
// Anti-gaming: nothing passes on load / Start / Reset; quizzes need an explicit answer, the pack
// challenges require pressing "Apply Tetris".
import * as C from "../../../assets/legalization-core.js";
import { createBoard } from "../../../assets/lab-board.js";

const START = C.clonePositions(C.OVERLAP_PLACEMENT);
const state = { applied: false, animating: false, highlight: [], passed: new Set(), quiz: {} };

const CHALLENGES = [
  { id: "order", quiz: ["original-x order (ties by id)", "snapped-x order", "strictly alphabetical", "largest x first"], correct: 0,
    text: "Tetris fills the slots of a row in… (choose, then Check)" },
  { id: "rows", quiz: ["never — the nearest-row assignment is frozen", "to whichever row is cheapest", "by swapping two cells across rows", "off-row if the chip is full"], correct: 0,
    text: "After the nearest-row assignment, Tetris may… (choose, then Check)" },
  { id: "legal", needsApply: true,
    text: "Apply Tetris, then Check: the verdict flips to LEGAL with 0 overlap pairs.",
    check: () => { const r = C.legalityReport(C.TINY, C.tetrisPack(C.TINY, START)); return r.legal && r.overlaps === 0; } },
  { id: "disp", needsApply: true,
    text: "The Tetris packing costs displacement 6 and HPWL 32 on the starter.",
    check: () => {
      const p = C.tetrisPack(C.TINY, START);
      return Math.abs(C.totalDisplacement(C.TINY, START, p) - 6) < 1e-9 && C.totalHpwl(C.TINY, p) === 32;
    } },
  { id: "golden", needsApply: true,
    text: "Golden slots A(4,2), B(6,2), C(8,2) — and every cell stayed on its nearest row.",
    check: () => {
      const p = C.tetrisPack(C.TINY, START);
      const rowsOk = Object.entries(START).every(([id, q]) => p[id].y === C.nearestRow(q.y, C.TINY.chip.rows));
      return p.A.x === 4 && p.A.y === 2 && p.B.x === 6 && p.B.y === 2 && p.C.x === 8 && p.C.y === 2 && rowsOk;
    } },
];

/**
 * The assign-then-pack trace (same rules as tetrisPack, plus the recorded decision log and the
 * intermediate placements for the animation: assignment phase first, then the slot fill).
 */
function tetrisTrace() {
  const inst = C.TINY;
  const fixed = inst.fixed;
  const rows = inst.chip.rows;
  const assign = [];
  const byRow = rows.map(() => []);
  for (const [id, p] of Object.entries(START)) {
    if (fixed[id]) continue;
    const ry = C.nearestRow(p.y, rows);
    byRow[rows.indexOf(ry)].push(id);
    assign.push({ id, from: { x: p.x, y: p.y }, row: ry });
  }
  const lines = [];
  const steps = [];        // intermediate placements for the animation (pack phase)
  const stepLines = [];
  const assignLines = assign.map((a) => `${a.id}: (${a.from.x}, ${a.from.y}) → row y=${a.row} (nearest, frozen)`);
  const cur = C.clonePositions(START);
  for (const [fid, fp] of Object.entries(fixed)) cur[fid] = { x: fp.x, y: fp.y };
  for (let ri = 0; ri < rows.length; ri++) {
    const rowY = rows[ri];
    const ids = byRow[ri];
    if (!ids.length) continue;
    let blocked = [];
    for (const [fid, fp] of Object.entries(fixed)) {
      if (Math.abs(fp.y - rowY) <= C.EPS) blocked.push([fp.x, fp.x + C.cellWidth(inst, fid)]);
    }
    blocked.sort((a, b) => a[0] - b[0]);
    let cursor = 0;
    const sorted = [...ids].sort((a, b) => START[a].x - START[b].x || (a < b ? -1 : a > b ? 1 : 0));
    lines.push(`row y=${rowY}: fill in original-x order [${sorted.join(", ")}], cursor starts at 0`);
    for (const id of sorted) {
      const w = C.cellWidth(inst, id);
      const want = Math.max(cursor, C.snapX(START[id].x, w, inst));
      let x = want;
      let moved = true;
      while (moved) {
        moved = false;
        for (const [b0, b1] of blocked) {
          if (C.intervalsOverlap(x, x + w, b0, b1)) { x = b1; moved = true; }
        }
      }
      if (x + w > inst.chip.W) x = Math.max(0, inst.chip.W - w); // overflow clamp: stays illegal
      const line = `${id}: want x=${C.snapX(START[id].x, w, inst)} → ${x !== want ? "pushed to" : "keeps"} x=${x}, cursor=${x + w}`;
      lines.push(line);
      stepLines.push(line);
      cur[id] = { x, y: rowY };
      cursor = x + w;
      blocked = [...blocked, [x, x + w]].sort((a, b) => a[0] - b[0]);
      steps.push(C.clonePositions(cur));
    }
  }
  lines.push("done: no cross-row move happened after the assignment");
  return { assign, assignLines, lines, steps, stepLines, final: cur };
}

const netsBox = document.getElementById("nets");
const board = createBoard(document.getElementById("board"), {
  positions: START,
  showNets: () => netsBox.checked,
  markOverlaps: true,
  highlight: () => state.highlight,
  onChange() { renderLive(); },
});
netsBox.addEventListener("change", () => board.redraw());

const dispEl = document.getElementById("disp");
const hpwlEl = document.getElementById("hpwl");
const ovEl = document.getElementById("ov");
const verdictEl = document.getElementById("verdict");
const logEl = document.getElementById("packlog");
const listEl = document.getElementById("challenges");
const scoreEl = document.getElementById("score");

function renderLive() {
  const p = board.getPositions();
  const rep = C.legalityReport(C.TINY, p);
  dispEl.textContent = String(Math.round(C.totalDisplacement(C.TINY, START, p) * 10) / 10);
  hpwlEl.textContent = String(C.totalHpwl(C.TINY, p));
  ovEl.textContent = String(rep.overlaps);
  verdictEl.textContent = rep.legal ? "LEGAL" : `ILLEGAL (${rep.overlaps} overlap${rep.overlaps === 1 ? "" : "s"})`;
  verdictEl.className = rep.legal ? "legal" : "illegal";
  verdictEl.id = "verdict";
}

function renderChallenges(evaluate) {
  let n = 0;
  listEl.innerHTML = "";
  for (const ch of CHALLENGES) {
    let pass = false;
    if (evaluate) {
      if (ch.quiz) pass = state.quiz[ch.id] === ch.correct;
      else if (ch.needsApply && state.applied) {
        try { pass = !!ch.check(); } catch (e) { pass = false; }
      }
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

document.getElementById("apply").addEventListener("click", () => {
  if (state.animating) return;
  state.applied = true;
  const { assign, assignLines, lines, steps, stepLines, final } = tetrisTrace();
  logEl.innerHTML = "";
  state.animating = true;
  board.setPositions(START);
  // phase 1: row assignment, highlighted cell by cell, frozen afterwards
  let i = 0;
  const assignTick = () => {
    if (i < assign.length) {
      state.highlight = [assign[i].id];
      board.redraw();
      const li = document.createElement("li");
      li.textContent = assignLines[i];
      li.dataset.phase = "assign";
      logEl.appendChild(li);
      i++;
      later(assignTick, 420);
    } else {
      state.highlight = [];
      board.redraw();
      const li = document.createElement("li");
      li.textContent = "assignment frozen — slot fill begins";
      li.dataset.phase = "assign";
      logEl.appendChild(li);
      let j = 0;
      const packTick = () => {
        if (j < steps.length) {
          board.setPositions(steps[j]);
          const li2 = document.createElement("li");
          li2.textContent = stepLines[j];
          li2.dataset.phase = "pack";
          logEl.appendChild(li2);
          j++;
          later(packTick, 450);
        } else {
          board.setPositions(final);
          for (const l of lines) {
            if (stepLines.includes(l) || assignLines.includes(l)) continue;
            const li3 = document.createElement("li");
            li3.textContent = l;
            logEl.appendChild(li3);
          }
          state.animating = false;
          renderLive();
          renderChallenges(false);
        }
      };
      later(packTick, 500);
    }
  };
  assignTick();
});
document.getElementById("reset").addEventListener("click", () => {
  state.applied = false;
  state.animating = false;
  state.highlight = [];
  state.passed.clear();
  state.quiz = {};
  for (const t of timers) clearTimeout(t);
  timers = [];
  logEl.innerHTML = `<li class="hint">not applied yet — press Apply Tetris</li>`;
  board.setPositions(START);
  renderLive();
  renderChallenges(false);
});
document.getElementById("check").addEventListener("click", () => renderChallenges(true));

renderLive();
renderChallenges(false);
window.__lab = { state, board, tetrisTrace };   // test hook
