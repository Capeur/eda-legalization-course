// Lab 08 browser lab — owns the hatched locked-macro forbidden zone + the FIXED-rule toggle
// (CURRICULUM_MAP Lab 08). A fixed macro D(8,4) forbids [8,10) x [4,6); cells pack around blocked
// intervals; on macro_jam the row-preserving search FAILS (clamp leaves M overlapping D) and a
// failed search is NOT infeasibility — the legal candidate (reference M(5,4), edge-touch at x=8)
// is what push-right misses. Anti-gaming: nothing passes on load / Start / Reset.
import * as C from "../../../assets/legalization-core.js";
import { createBoard } from "../../../assets/lab-board.js";

const state = { inst: "tiny_legal", fixedMode: true, jamApplied: false, passed: new Set(), quiz: {} };
const starter = () => C.clonePositions(C.INSTANCES[state.inst].starters.overlap);

const MOVED_D = (() => { const p = C.clonePositions(C.OVERLAP_PLACEMENT); p.D = { x: 0, y: 0 }; return p; })();

const CHALLENGES = [
  { id: "zone", quiz: ["[8, 10) × [4, 6)", "[8, 10] × [4, 6]", "[7, 10) × [3, 6)", "[8, 12) × [4, 6)"], correct: 0,
    text: "Locked D at (8, 4), width 2, rowH 2 on the 12×6 chip forbids which rectangle? (choose, then Check)" },
  { id: "shared", quiz: ["1", "0", "2", "3"], correct: 0,
    text: "M (width 3) at (6, 4) vs locked D covering [8, 10) on row y=4: shared interior length? (choose, then Check)" },
  { id: "toggle", needsToggle: true,
    text: "Toggle 'enforce FIXED rule' OFF, then Check: a moved D no longer fails FIXED (with the rule on it does).",
    check: () => !state.fixedMode &&
      C.ruleChecks(C.TINY, MOVED_D, { fixedMode: false }).FIXED === true &&
      C.ruleChecks(C.TINY, MOVED_D, { fixedMode: true }).FIXED === false },
  { id: "jamfail", needsJam: true,
    text: "On macro_jam, Row-pack, then Check: the search FAILS — M is clamped to x=9 and still overlaps D (ILLEGAL).",
    check: () => {
      if (state.inst !== "macro_jam") return false;
      const inst = C.INSTANCES.macro_jam;
      const p = C.overlapRemove(inst, inst.starters.overlap);
      const r = C.legalityReport(inst, p);
      return !r.legal && r.overlaps === 1 && p.M.x === 9 && p.M.y === 4;
    } },
  { id: "legalcand", needsJam: true,
    text: "The legal candidate push-right misses: reference M(5,4) edge-touches D at x=8 — legal, disp 1.",
    check: () => {
      if (state.inst !== "macro_jam") return false;
      const inst = C.INSTANCES.macro_jam;
      const r = C.legalityReport(inst, inst.reference);
      return r.legal && inst.reference.M.x === 5 && inst.reference.M.y === 4 &&
        Math.abs(C.totalDisplacement(inst, inst.starters.overlap, inst.reference) - 1) < 1e-9;
    } },
];

const netsBox = document.getElementById("nets");
const fixedBox = document.getElementById("fixedmode");
const board = createBoard(document.getElementById("board"), {
  positions: starter(),
  inst: C.INSTANCES[state.inst],
  showNets: () => netsBox.checked,
  markOverlaps: true,
  fixedMode: () => state.fixedMode,
  zones: true,
  onChange() { renderLive(); },
});
netsBox.addEventListener("change", () => board.redraw());
fixedBox.addEventListener("change", () => { state.fixedMode = fixedBox.checked; renderLive(); renderChallenges(false); });

const instNameEl = document.getElementById("instname");
const dispEl = document.getElementById("disp");
const hpwlEl = document.getElementById("hpwl");
const ovEl = document.getElementById("ov");
const verdictEl = document.getElementById("verdict");
const reasonEl = document.getElementById("reason");
const logEl = document.getElementById("packlog");
const listEl = document.getElementById("challenges");
const scoreEl = document.getElementById("score");

function renderLive() {
  const inst = C.INSTANCES[state.inst];
  const p = board.getPositions();
  const rep = C.legalityReport(inst, p, { fixedMode: state.fixedMode });
  instNameEl.textContent = state.inst;
  dispEl.textContent = String(Math.round(C.totalDisplacement(inst, inst.starters.overlap, p) * 10) / 10);
  hpwlEl.textContent = String(C.totalHpwl(inst, p));
  ovEl.textContent = String(rep.overlaps);
  verdictEl.textContent = rep.legal ? "LEGAL" : `ILLEGAL (${rep.overlaps} overlap${rep.overlaps === 1 ? "" : "s"})`;
  verdictEl.className = rep.legal ? "legal" : "illegal";
  verdictEl.id = "verdict";
  reasonEl.textContent = rep.legal ? "ok" : rep.reason;
}

function renderChallenges(evaluate) {
  let n = 0;
  listEl.innerHTML = "";
  for (const ch of CHALLENGES) {
    let pass = false;
    if (evaluate) {
      if (ch.quiz) pass = state.quiz[ch.id] === ch.correct;
      else if (ch.needsToggle) {
        try { pass = !!ch.check(); } catch (e) { pass = false; }
      } else if ((ch.needsJam && state.jamApplied) || (ch.needsApply && state.jamApplied)) {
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

document.querySelectorAll(".btn.inst").forEach((b) => b.addEventListener("click", () => {
  state.inst = b.dataset.inst;
  state.jamApplied = false;
  document.querySelectorAll(".btn.inst").forEach((x) => x.classList.toggle("active", x === b));
  logEl.innerHTML = `<li class="hint">instance ${state.inst} — overlap starter loaded</li>`;
  board.setInstance(C.INSTANCES[state.inst], starter());
  renderLive();
  renderChallenges(false);
}));

document.getElementById("jam").addEventListener("click", () => {
  const inst = C.INSTANCES[state.inst];
  const start = inst.starters.overlap;
  const out = C.overlapRemove(inst, start);
  const rep = C.legalityReport(inst, out);
  state.jamApplied = true;
  board.setPositions(out);
  logEl.innerHTML = "";
  const lines = [];
  for (const [fid, fp] of Object.entries(inst.fixed)) {
    lines.push(`${fid} locked at (${fp.x}, ${fp.y}) — forbidden [${fp.x}, ${fp.x + C.cellWidth(inst, fid)}) × [${fp.y}, ${fp.y + inst.chip.rowH})`);
  }
  for (const [id, p] of Object.entries(out)) {
    if (inst.fixed[id]) continue;
    lines.push(`${id} → (${p.x}, ${p.y})`);
  }
  lines.push(rep.legal
    ? "row-preserving pack SUCCEEDED: legal, 0 overlaps"
    : `row-preserving pack FAILED: ${rep.reason} — a failed search is NOT infeasible (another row may still fit)`);
  for (const l of lines) {
    const li = document.createElement("li");
    li.textContent = l;
    if (l.includes("FAILED")) li.className = "failmark";
    logEl.appendChild(li);
  }
  renderLive();
  renderChallenges(false);
});
document.getElementById("reset").addEventListener("click", () => {
  state.jamApplied = false;
  state.passed.clear();
  state.quiz = {};
  state.fixedMode = true;
  fixedBox.checked = true;
  logEl.innerHTML = `<li class="hint">nothing packed yet</li>`;
  board.setInstance(C.INSTANCES[state.inst], starter());
  renderLive();
  renderChallenges(false);
});
document.getElementById("check").addEventListener("click", () => renderChallenges(true));

renderLive();
renderChallenges(false);
window.__lab = { state, board, CHALLENGES };   // test hook
