// Lab 05 browser lab — owns "Apply overlap removal" + the push-right animation (CURRICULUM_MAP Lab 05).
// In-row push-right / cursor shelf-pack on the overlap starter: A(4,2), B(6,2), C(8,2); disp 6, HPWL 32.
// Anti-gaming: nothing passes on load / Start / Reset; quizzes need an explicit answer, the pack
// challenges require pressing "Apply overlap removal".
import * as C from "../../../assets/legalization-core.js";
import { createBoard } from "../../../assets/lab-board.js";

const START = C.clonePositions(C.OVERLAP_PLACEMENT);   // A,B,C stacked at (4,2)
const state = { applied: false, animating: false, passed: new Set(), quiz: {} };

const CHALLENGES = [
  { id: "pairs", quiz: [1, 3, 6], correct: 3,
    text: "The starter stacks A, B, C at (4, 2). How many overlap pairs does the report list? (choose, then Check)" },
  { id: "cursor", quiz: [6, 8, 10], correct: 8,
    text: "Cursor after A(4,2,w2) reads 6, B is pushed to 6 so it reads 8 — where does C land? (choose, then Check)" },
  { id: "legal", needsApply: true,
    text: "Apply overlap removal, then Check: the verdict flips to LEGAL with 0 overlap pairs.",
    check: () => { const r = C.legalityReport(C.TINY, C.overlapRemove(C.TINY, START)); return r.legal && r.overlaps === 0; } },
  { id: "disp", needsApply: true,
    text: "The packed row costs displacement 6 (B +2, C +4, L1 on lower-lefts).",
    check: () => Math.abs(C.totalDisplacement(C.TINY, START, C.overlapRemove(C.TINY, START)) - 6) < 1e-9 },
  { id: "golden", needsApply: true,
    text: "Golden positions A(4,2), B(6,2), C(8,2) with HPWL 32.",
    check: () => {
      const p = C.overlapRemove(C.TINY, START);
      return p.A.x === 4 && p.A.y === 2 && p.B.x === 6 && p.B.y === 2 && p.C.x === 8 && p.C.y === 2 &&
             C.totalHpwl(C.TINY, p) === 32;
    } },
];

/** The cursor shelf-pack, recorded step by step (mirrors overlapRemove on this instance). */
function packTrace() {
  const fixed = C.TINY.fixed;
  const snapped = C.greedySnap(C.TINY, START);
  const rows = C.TINY.chip.rows;
  const byRow = rows.map(() => []);
  for (const id of Object.keys(snapped)) {
    if (fixed[id]) continue;
    let ri = 0;
    for (let i = 1; i < rows.length; i++) if (Math.abs(rows[i] - snapped[id].y) < Math.abs(rows[ri] - snapped[id].y)) ri = i;
    byRow[ri].push(id);
  }
  const lines = [];
  const steps = [];   // intermediate placements for the animation
  const stepLines = [];   // one log line per animation step
  const cur = C.clonePositions(snapped);
  for (const [fid, fp] of Object.entries(fixed)) cur[fid] = { x: fp.x, y: fp.y };
  for (let ri = 0; ri < rows.length; ri++) {
    const rowY = rows[ri];
    const ids = byRow[ri];
    if (!ids.length) continue;
    let blocked = [];
    for (const [fid, fp] of Object.entries(fixed)) {
      if (Math.abs(fp.y - rowY) <= C.EPS) blocked.push([fp.x, fp.x + C.cellWidth(C.TINY, fid)]);
    }
    blocked.sort((a, b) => a[0] - b[0]);
    let cursor = 0;
    const sorted = [...ids].sort((a, b) => snapped[a].x - snapped[b].x || (a < b ? -1 : a > b ? 1 : 0));
    lines.push(`row y=${rowY}: cursor starts at 0`);
    for (const id of sorted) {
      const w = C.cellWidth(C.TINY, id);
      const want = Math.max(cursor, C.snapX(snapped[id].x, w, C.TINY));
      let x = want;
      let moved = true;
      while (moved) {
        moved = false;
        for (const [b0, b1] of blocked) {
          if (C.intervalsOverlap(x, x + w, b0, b1)) { x = b1; moved = true; }
        }
      }
      const pushed = x !== want;
      const line = `${id}: want x=${C.snapX(snapped[id].x, w, C.TINY)} → ${pushed ? "pushed to" : "keeps"} x=${x}, cursor=${x + w}`;
      lines.push(line);
      stepLines.push(line);
      cur[id] = { x, y: rowY };
      cursor = x + w;
      blocked = [...blocked, [x, x + w]].sort((a, b) => a[0] - b[0]);
      steps.push(C.clonePositions(cur));
    }
  }
  lines.push("done: no interior overlap remains");
  return { lines, steps, stepLines, final: cur };
}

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
        ch.quiz.map((v) => `<label><input type="radio" name="quiz-${ch.id}" value="${v}"> ${v}</label>`).join("") +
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
document.getElementById("apply").addEventListener("click", () => {
  if (state.animating) return;
  state.applied = true;
  const { lines, steps, stepLines, final } = packTrace();
  logEl.innerHTML = "";
  state.animating = true;
  // push-right animation: replay the recorded intermediate placements one by one
  board.setPositions(START);
  let i = 0;
  const tick = () => {
    if (i < steps.length) {
      board.setPositions(steps[i]);
      const li = document.createElement("li");
      li.textContent = stepLines[i];
      logEl.appendChild(li);
      i++;
      timers.push(setTimeout(tick, 450));
    } else {
      board.setPositions(final);
      for (const l of lines) {
        if (stepLines.includes(l)) continue;
        const li = document.createElement("li");
        li.textContent = l;
        logEl.appendChild(li);
      }
      state.animating = false;
      renderLive();
      renderChallenges(false);
    }
  };
  tick();
});
document.getElementById("reset").addEventListener("click", () => {
  state.applied = false;
  state.animating = false;
  state.passed.clear();
  state.quiz = {};
  for (const t of timers) clearTimeout(t);
  timers = [];
  logEl.innerHTML = `<li class="hint">not applied yet — press Apply overlap removal</li>`;
  board.setPositions(START);
  renderLive();
  renderChallenges(false);
});
document.getElementById("check").addEventListener("click", () => renderChallenges(true));

renderLive();
renderChallenges(false);
window.__lab = { state, board, packTrace };   // test hook
