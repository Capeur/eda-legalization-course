// Lab 09 browser lab — owns the λ trade-off slider (0–10, quick λ=1 / λ=5) with live winner badge
// + the before/after metrics panel (CURRICULUM_MAP Lab 09). L1 displacement on lower-lefts vs HPWL
// on centers; cost = HPWL + λ·disp. Live flip on the tiny_legal overlap starter:
//   λ=1 → Tetris 38 < Abacus 42;  λ=3 → tie 50 = 50;  λ=5 → Abacus 58 < Tetris 62;
//   reference (hand packing, legal): HPWL 50, disp 14.
// Ported/adapted from eda-learning platform/tools/site-row-model/site-row-model.js lambdaPanel()
// (read-only source) onto shared/legalization-core.js. The Apply buttons stay in Labs 05-07 — here
// the board only SHOWS a result via the selector.
// Anti-gaming: nothing passes on load / Start / Reset; quizzes need an explicit answer, the λ
// challenge needs the slider moved to λ=5, the result challenges need a selection.
import * as C from "../../../assets/legalization-core.js";
import { createBoard } from "../../../assets/lab-board.js";

const START = C.clonePositions(C.OVERLAP_PLACEMENT);
const TETRIS = C.tetrisPack(C.TINY, START);
const ABACUS = C.abacusLite(C.TINY, START);
const REFERENCE = C.clonePositions(C.TINY.reference);
const RESULTS = { starter: START, tetris: TETRIS, abacus: ABACUS, reference: REFERENCE };

const state = { lambda: 1, lambdaTouched: false, result: "starter", resultTouched: false, passed: new Set(), quiz: {} };

const fmt = (x) => (Number.isInteger(x) ? String(x) : String(Math.round(x * 10) / 10));
const metricsOf = (pos) => ({
  hpwl: C.totalHpwl(C.TINY, pos),
  disp: C.totalDisplacement(C.TINY, START, pos),
  legal: C.legalityReport(C.TINY, pos).legal,
});
const cost = (m, lambda) => m.hpwl + lambda * m.disp;

const CHALLENGES = [
  { id: "cost", quiz: ["HPWL + λ·disp", "HPWL · λ + disp", "max(HPWL, disp)", "HPWL − λ·disp"], correct: 0,
    text: "The combined cost is… (choose, then Check)" },
  { id: "lambda1", quiz: ["Tetris — 38 < 42", "Abacus — 42 < 38", "a tie — 38 = 42", "the reference — 64 is lowest"], correct: 0,
    text: "At λ = 1 the winner is… (choose, then Check)" },
  { id: "flip", needsLambda: true,
    text: "Move λ to 5 (slider or the λ=5 button), then Check: the winner badge flips to Abacus — 58 < 62.",
    check: () => state.lambdaTouched && state.lambda === 5 && winner().who === "abacus" },
  { id: "ref", needsSelect: true,
    text: "Select the reference packing, then Check: the after line reads HPWL 50 · disp 14 · LEGAL.",
    check: () => state.result === "reference" && afterLine.textContent.includes("HPWL 50") &&
      afterLine.textContent.includes("disp 14") && afterLine.textContent.includes("LEGAL") },
  { id: "baf", needsSelect: true,
    text: "Select any result (e.g. Tetris), then Check: the after line matches that result and before still shows the illegal starter (HPWL 32, disp 0).",
    check: () => state.result !== "starter" && state.resultTouched && (() => {
      const m = metricsOf(RESULTS[state.result]);
      return afterLine.textContent.includes(`HPWL ${fmt(m.hpwl)}`) && afterLine.textContent.includes(`disp ${fmt(m.disp)}`) &&
        beforeLine.textContent.includes("HPWL 32") && beforeLine.textContent.includes("disp 0") && beforeLine.textContent.includes("ILLEGAL");
    })() },
];

function winner() {
  const lambda = state.lambda;
  const ct = cost(metricsOf(TETRIS), lambda);
  const ca = cost(metricsOf(ABACUS), lambda);
  if (ct < ca) return { who: "tetris", a: ct, b: ca };
  if (ca < ct) return { who: "abacus", a: ca, b: ct };
  return { who: "tie", a: ct, b: ca };
}

const netsBox = document.getElementById("nets");
const board = createBoard(document.getElementById("board"), {
  positions: START,
  showNets: () => netsBox.checked,
  markOverlaps: true,
  onChange() { renderLive(); },
});
netsBox.addEventListener("change", () => board.redraw());

const resultSel = document.getElementById("result");
const slider = document.getElementById("lambda-slider");
const lambdaVal = document.getElementById("lambda-val");
const lambdaCurrent = document.getElementById("lambda-current");
const lambdaTetris = document.getElementById("lambda-tetris");
const lambdaAbacus = document.getElementById("lambda-abacus");
const lambdaReference = document.getElementById("lambda-reference");
const winnerEl = document.getElementById("lambda-winner");
const beforeLine = document.getElementById("before-line");
const afterLine = document.getElementById("after-line");
const curLine = document.getElementById("cur-line");
const verdictEl = document.getElementById("verdict");
const listEl = document.getElementById("challenges");
const scoreEl = document.getElementById("score");

function renderLive() {
  const p = board.getPositions();
  const rep = C.legalityReport(C.TINY, p);
  const m = metricsOf(p);
  curLine.textContent = `HPWL ${fmt(m.hpwl)} · disp ${fmt(m.disp)} · cost@λ ${fmt(cost(m, state.lambda))}`;
  verdictEl.textContent = rep.legal ? "LEGAL" : `ILLEGAL (${rep.overlaps} overlaps)`;
  verdictEl.className = rep.legal ? "legal" : "illegal";
  verdictEl.id = "verdict";
}

function renderLambda() {
  const lambda = state.lambda;
  slider.value = String(lambda);
  lambdaVal.textContent = `λ=${fmt(lambda)}`;
  const cur = metricsOf(board.getPositions());
  const tet = metricsOf(TETRIS), aba = metricsOf(ABACUS), ref = metricsOf(REFERENCE);
  lambdaCurrent.textContent = `current board:  HPWL ${fmt(cur.hpwl)} + λ·${fmt(cur.disp)} = ${fmt(cost(cur, lambda))}`;
  lambdaTetris.textContent = `Tetris result:  HPWL ${fmt(tet.hpwl)} + λ·${fmt(tet.disp)} = ${fmt(cost(tet, lambda))}`;
  lambdaAbacus.textContent = `Abacus result:  HPWL ${fmt(aba.hpwl)} + λ·${fmt(aba.disp)} = ${fmt(cost(aba, lambda))}`;
  lambdaReference.textContent = `reference:      HPWL ${fmt(ref.hpwl)} + λ·${fmt(ref.disp)} = ${fmt(cost(ref, lambda))} (legal)`;
  const w = winner();
  winnerEl.dataset.winner = w.who;
  winnerEl.className = `winner ${w.who}`;
  winnerEl.textContent = w.who === "tie"
    ? `tie — cost ${fmt(w.a)} = ${fmt(w.b)}`
    : `${w.who === "tetris" ? "Tetris" : "Abacus"} wins — cost ${fmt(w.a)} vs ${fmt(w.b)}`;
}

function renderBeforeAfter() {
  const b = metricsOf(START);
  beforeLine.textContent = `HPWL ${fmt(b.hpwl)} · disp ${fmt(b.disp)} · ${C.legalityReport(C.TINY, START).legal ? "LEGAL" : "ILLEGAL (3 overlaps)"}`;
  const a = metricsOf(RESULTS[state.result]);
  const rep = C.legalityReport(C.TINY, RESULTS[state.result]);
  afterLine.textContent = `${state.result}: HPWL ${fmt(a.hpwl)} · disp ${fmt(a.disp)} · cost@λ ${fmt(cost(a, state.lambda))} · ${rep.legal ? "LEGAL" : "ILLEGAL"}`;
}

function renderChallenges(evaluate) {
  let n = 0;
  listEl.innerHTML = "";
  for (const ch of CHALLENGES) {
    let pass = false;
    if (evaluate) {
      if (ch.quiz) pass = state.quiz[ch.id] === ch.correct;
      else if (ch.needsLambda) {
        try { pass = !!ch.check(); } catch (e) { pass = false; }
      } else if (ch.needsSelect) {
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

function renderAll() { renderLive(); renderLambda(); renderBeforeAfter(); }

slider.addEventListener("input", (e) => { state.lambda = +e.target.value; state.lambdaTouched = true; renderLambda(); renderBeforeAfter(); });
document.querySelectorAll("[data-lambda]").forEach((b) => b.addEventListener("click", () => {
  state.lambda = +b.dataset.lambda; state.lambdaTouched = true; renderLambda(); renderBeforeAfter();
}));
resultSel.addEventListener("change", () => {
  state.result = resultSel.value;
  state.resultTouched = true;
  board.setPositions(RESULTS[state.result]);
  renderAll();
  renderChallenges(false);
});
document.getElementById("reset").addEventListener("click", () => {
  state.lambda = 1; state.lambdaTouched = false; state.result = "starter"; state.resultTouched = false;
  state.passed.clear(); state.quiz = {};
  resultSel.value = "starter";
  board.setPositions(START);
  renderAll();
  renderChallenges(false);
});
document.getElementById("check").addEventListener("click", () => renderChallenges(true));

renderAll();
renderChallenges(false);
window.__lab = { state, board, winner, metricsOf, RESULTS, TETRIS, ABACUS, REFERENCE, START };   // test hook
