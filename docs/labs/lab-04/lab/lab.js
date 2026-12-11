// Lab 04 browser lab — owns "Snap all" + the per-cell snap table + the greedy-snap prefix stepper
// (CURRICULUM_MAP Lab 04). Anti-gaming: nothing passes on load / Start / Reset; the two tie quizzes
// require an explicit answer, the three snap challenges require pressing "Snap all".
import * as C from "../../../assets/legalization-core.js";
import { createBoard } from "../../../assets/lab-board.js";

const START = C.clonePositions(C.FLOAT_PLACEMENT);   // the float starter (HPWL 36)
const N = C.CELLS.length;                             // 6 cells, processed in order A..F
const state = { snapped: false, step: 0, passed: new Set(), quiz: {} };

/** Positions after greedily snapping the first k cells (k = 0..6), fixed D restored when its turn comes. */
function prefixPositions(k) {
  const cur = C.clonePositions(START);
  for (let i = 0; i < k; i++) {
    const id = C.CELLS[i];
    if (C.TINY.fixed[id]) cur[id] = { x: C.TINY.fixed[id].x, y: C.TINY.fixed[id].y };
    else cur[id] = { x: C.snapX(START[id].x, C.cellWidth(C.TINY, id), C.TINY), y: C.snapY(START[id].y, C.TINY) };
  }
  return cur;
}
const PREFIX = [];                                     // PREFIX[k] = positions after k snaps
for (let k = 0; k <= N; k++) PREFIX.push(prefixPositions(k));
const PREFIX_OV = PREFIX.map((p) => C.legalityReport(C.TINY, p).overlaps);   // 0,0,1,3,3,3,3

const CHALLENGES = [
  { id: "tie25", quiz: [2, 3, 4], correct: 2,
    text: "Half-site tie: snapX(2.5) on this chip (siteW = 1) equals… (choose, then Check)" },
  { id: "tie35", quiz: [2, 3, 4], correct: 4,
    text: "snapX(3.5) equals… — round-half-even, not Math.round (choose, then Check)" },
  { id: "cost", needsSnap: true,
    text: "Press Snap all, then Check: all-cell snap L1 = 4.4.",
    check: () => Math.abs(C.totalDisplacement(C.TINY, START, C.greedySnap(C.TINY, START))) - 4.4 < 1e-9 },
  { id: "movable", needsSnap: true,
    text: "Movable-only L1 = 3.8 — the fixed macro D's 0.6 restoration is excluded.",
    check: () => Math.abs(C.totalDisplacement(C.TINY, START, C.greedySnap(C.TINY, START), true) - 3.8) < 1e-9 },
  { id: "stillegal", needsSnap: true,
    text: "Snapped is still ILLEGAL: the report lists 3 overlap pairs (snap ≠ legal).",
    check: () => { const r = C.legalityReport(C.TINY, C.greedySnap(C.TINY, START)); return !r.legal && r.overlaps === 3; } },
];

const netsBox = document.getElementById("nets");
const board = createBoard(document.getElementById("board"), {
  positions: START,
  showNets: () => netsBox.checked,
  markOverlaps: true,
  onChange() { renderLive(); },
});
netsBox.addEventListener("change", () => board.redraw());

const dispAllEl = document.getElementById("disp-all");
const dispMovEl = document.getElementById("disp-mov");
const hpwlEl = document.getElementById("hpwl");
const ovEl = document.getElementById("ov");
const verdictEl = document.getElementById("verdict");
const tableBody = document.querySelector("#snaptable tbody");
const stepRead = document.getElementById("step-read");
const dotsEl = document.getElementById("step-dots");
const listEl = document.getElementById("challenges");
const scoreEl = document.getElementById("score");

function fmt(p) { return `(${p.x}, ${p.y})`; }
function fmtL1(v) { return (Math.round(v * 10) / 10).toFixed(1); }

function renderLive() {
  const p = board.getPositions();
  const rep = C.legalityReport(C.TINY, p);
  dispAllEl.textContent = fmtL1(C.totalDisplacement(C.TINY, START, p));
  dispMovEl.textContent = fmtL1(C.totalDisplacement(C.TINY, START, p, true));
  hpwlEl.textContent = String(C.totalHpwl(C.TINY, p));
  ovEl.textContent = String(rep.overlaps);
  verdictEl.textContent = rep.legal ? "LEGAL" : `ILLEGAL (${rep.overlaps} overlap${rep.overlaps === 1 ? "" : "s"})`;
  verdictEl.className = rep.legal ? "legal" : "illegal";
  verdictEl.id = "verdict";
}

function renderTable() {
  const snapped = C.greedySnap(C.TINY, START);
  tableBody.innerHTML = "";
  for (const id of C.CELLS) {
    const a = START[id], b = snapped[id];
    const l1 = Math.abs(a.x - b.x) + Math.abs(a.y - b.y);
    const tr = document.createElement("tr");
    tr.dataset.cell = id;
    tr.innerHTML = `<td>${id}${C.TINY.fixed[id] ? " (fixed)" : ""}</td><td>${C.cellWidth(C.TINY, id)}</td>` +
      `<td>${fmt(a)}</td><td>${fmt(b)}</td><td>${fmtL1(l1)}</td>`;
    tableBody.appendChild(tr);
  }
}

function renderStepper() {
  stepRead.textContent = `snapped ${state.step} / ${N} cells (A B C D E F) — overlaps: ${PREFIX_OV[state.step]}`;
  stepRead.dataset.step = String(state.step);
  stepRead.dataset.ov = String(PREFIX_OV[state.step]);
  dotsEl.innerHTML = "";
  for (let k = 0; k <= N; k++) {
    const d = document.createElement("span");
    d.className = "dot" + (k === state.step ? " cur" : k < state.step ? " done" : "");
    d.textContent = String(PREFIX_OV[k]);
    d.dataset.step = String(k);
    dotsEl.appendChild(d);
  }
}

function setStep(k) {
  state.step = Math.max(0, Math.min(N, k));
  board.setPositions(PREFIX[state.step]);
  renderStepper();
}

let replayTimer = null;
function replay() {
  if (replayTimer) { clearInterval(replayTimer); replayTimer = null; }
  setStep(0);
  let k = 0;
  replayTimer = setInterval(() => {
    k++;
    if (k > N) { clearInterval(replayTimer); replayTimer = null; return; }
    setStep(k);
  }, 650);
}

function renderChallenges(evaluate) {
  let n = 0;
  listEl.innerHTML = "";
  for (const ch of CHALLENGES) {
    let pass = false;
    if (evaluate) {
      if (ch.quiz) {
        pass = state.quiz[ch.id] === ch.correct;
      } else if (ch.needsSnap && state.snapped) {
        try { pass = !!ch.check(); } catch (e) { pass = false; }
      }
      if (pass) state.passed.add(ch.id); else state.passed.delete(ch.id);
    } else if (state.passed.has(ch.id)) {
      pass = true;
    }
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

document.getElementById("snapall").addEventListener("click", () => {
  state.snapped = true;
  setStep(N);                       // show the full snap on the board
  board.setPositions(C.greedySnap(C.TINY, START));
  renderTable();
  renderLive();
  renderChallenges(false);
});
document.getElementById("reset").addEventListener("click", () => {
  state.snapped = false;
  state.step = 0;
  state.passed.clear();
  state.quiz = {};
  if (replayTimer) { clearInterval(replayTimer); replayTimer = null; }
  tableBody.innerHTML = `<tr><td colspan="5" class="hint">not snapped yet — press Snap all</td></tr>`;
  setStep(0);
  renderLive();
  renderChallenges(false);
});
document.getElementById("step-prev").addEventListener("click", () => setStep(state.step - 1));
document.getElementById("step-next").addEventListener("click", () => setStep(state.step + 1));
document.getElementById("step-replay").addEventListener("click", replay);
document.getElementById("check").addEventListener("click", () => renderChallenges(true));

renderLive();
renderStepper();
renderChallenges(false);
window.__lab = { state, board, prefixOverlaps: () => PREFIX_OV.slice(), setStep, prefixPositions };  // test hook
