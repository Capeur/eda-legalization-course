// Lab 03 browser lab — owns the live 5-rule badge bar + verdict/reason report (CURRICULUM_MAP).
// Anti-gaming: drag challenges require state.dirty (0 pass on load / Start / Reset); the diagnose
// quiz requires an explicit answer. No reveal-golden exists to leak.
import * as C from "../../../assets/legalization-core.js";
import { createBoard } from "../../../assets/lab-board.js";

const START = C.clonePositions(C.OVERLAP_PLACEMENT);   // A,B,C stacked at (4,2); illegal
const RULES = ["ROW", "SITE", "BOUNDS", "FIXED", "OVERLAP"];
const state = { dirty: false, passed: new Set(), quizAnswer: null };

const CHALLENGES = [
  { id: "quiz", text: "Diagnose the starter: how many overlap pairs does the report list? (choose, then Check)",
    quiz: [1, 3, 6], correct: 3,
    check: () => state.quizAnswer === 3 },
  { id: "overlap", text: "Clear the overlaps: drag cells until the OVERLAP badge is green.",
    check: (p, rc) => rc.OVERLAP },
  { id: "site", text: "Whole sites: drag until every cell's x is a whole site (SITE badge green).",
    check: (p, rc) => rc.SITE },
  { id: "row", text: "Row bottoms: drag until every cell sits on y ∈ {0, 2, 4} (ROW badge green).",
    check: (p, rc) => rc.ROW },
  { id: "legal", text: "Make the placement fully legal (all five rules green, verdict legal).",
    check: (p, rc) => C.legalityReport(C.TINY, p).legal },
];

const netsBox = document.getElementById("nets");
const board = createBoard(document.getElementById("board"), {
  positions: START,
  showNets: () => netsBox.checked,
  markOverlaps: true,
  onChange() {
    state.dirty = true;
    renderLive();
    renderChallenges(false);
  },
});
netsBox.addEventListener("change", () => board.redraw());

const badgesEl = document.getElementById("badges");
const verdictEl = document.getElementById("verdict");
const reasonsEl = document.getElementById("reasons");
const listEl = document.getElementById("challenges");
const scoreEl = document.getElementById("score");

function renderLive() {
  const p = board.getPositions();
  const rc = C.ruleChecks(C.TINY, p);
  const rep = C.legalityReport(C.TINY, p);
  badgesEl.innerHTML = "";
  for (const r of RULES) {
    const b = document.createElement("span");
    b.className = "badge " + (rc[r] ? "ok" : "bad");
    b.textContent = r;
    b.dataset.rule = r;
    b.dataset.ok = String(!!rc[r]);
    badgesEl.appendChild(b);
  }
  verdictEl.textContent = rep.legal ? "LEGAL" : `ILLEGAL — ${rep.reasons.length} reason(s)`;
  verdictEl.className = rep.legal ? "legal" : "illegal";
  verdictEl.id = "verdict";
  reasonsEl.innerHTML = "";
  for (const r of rep.reasons) {
    const li = document.createElement("li");
    li.textContent = r;
    reasonsEl.appendChild(li);
  }
  verdictEl.dataset.legal = String(rep.legal);
}

function renderChallenges(evaluate) {
  const p = board.getPositions();
  const rc = C.ruleChecks(C.TINY, p);
  let n = 0;
  listEl.innerHTML = "";
  for (const ch of CHALLENGES) {
    let pass = false;
    const needsDrag = ch.id !== "quiz";
    if (evaluate && (!needsDrag || state.dirty)) {
      try { pass = !!ch.check(p, rc); } catch (e) { pass = false; }
      if (pass) state.passed.add(ch.id); else state.passed.delete(ch.id);
    } else if (state.passed.has(ch.id) && (!needsDrag || state.dirty)) {
      pass = true;
    }
    if (pass) n++;
    const li = document.createElement("li");
    li.className = pass ? "pass" : "fail";
    li.dataset.ch = ch.id;
    let inner = `<span class="st">${pass ? "PASS" : "—"}</span> ${ch.text}`;
    if (ch.quiz) {
      inner += `<div class="quiz" data-quiz="${ch.id}">` +
        ch.quiz.map((v) => `<label><input type="radio" name="quiz-${ch.id}" value="${v}"> ${v} pair(s)</label>`).join("") +
        `</div>`;
    }
    li.innerHTML = inner;
    listEl.appendChild(li);
  }
  for (const r of document.querySelectorAll(".quiz input")) {
    r.addEventListener("change", () => { state.quizAnswer = parseInt(r.value, 10); });  // no re-render: keeps the radio checked
  }
  scoreEl.textContent = `${n} / ${CHALLENGES.length} passed`;
  scoreEl.dataset.passed = String(n);
}

document.getElementById("check").addEventListener("click", () => renderChallenges(true));
document.getElementById("start").addEventListener("click", () => {
  state.dirty = false;
  state.passed.clear();
  state.quizAnswer = null;
  board.setPositions(START);
  renderLive();
  renderChallenges(false);
});

renderLive();
renderChallenges(false);
window.__lab = { state, board, rules: RULES };   // test hook
