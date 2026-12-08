// Lab 02 browser lab — site/row grid. Challenges are strictly Lab 02's scope (CURRICULUM_MAP):
// sites, row bottoms, footprints, half-open edge-touching, whole-rect bounds. No 5-rule badge
// bar, no snap stepper, no push-right, no Abacus, no lambda slider, no hatched macro (Labs 03-09).
import * as C from "../../../assets/legalization-core.js";
import { createBoard } from "../../../assets/lab-board.js";

const START = C.clonePositions(C.FLOAT_PLACEMENT);   // the float starter; HPWL 36
const state = { dirty: false, passed: new Set() };

const CHALLENGES = [
  { id: "grid", text: "On the grid: drag A to a whole-site x and a row bottom (y ∈ 0, 2, 4).",
    check: (p) => C.snapX(p.A.x, 2) === p.A.x && C.ROW_YS.includes(p.A.y) },
  { id: "edge", text: "Edge touch: drag A to (3, 0) and B to (5, 0). They share only the edge x = 5 — zero shared sites.",
    check: (p) => p.A.x === 3 && p.A.y === 0 && p.B.x === 5 && p.B.y === 0 && !C.intervalsOverlap(3, 5, 5, 7) },
  { id: "foot", text: "Footprint: drag A to x = 4 (it covers [4, 6)) and C to x = 6 on the same row — C starts exactly where A ends.",
    check: (p) => p.A.x === 4 && p.A.y === p.C.y && C.ROW_YS.includes(p.A.y) && p.C.x === 6 && !C.intervalsOverlap(4, 6, 6, 8) },
  { id: "bounds", text: "Bounds: drag A as far right as it can go on y = 0 — x = 10, covering [10, 12), still inside the chip.",
    check: (p) => p.A.x === 10 && p.A.y === 0 && C.inChip(C.TINY, 10, 2, 0) },
  { id: "hpwl", text: "Wirelength: drag any cells to bring the HPWL counter below the starter's 36.",
    check: (p) => C.totalHpwl(C.TINY, p) < 36 },
];

const netsBox = document.getElementById("nets");
const hpwlEl = document.getElementById("hpwl");
const board = createBoard(document.getElementById("board"), {
  positions: START,
  showNets: () => netsBox.checked,
  onChange(pos) {
    state.dirty = true;
    hpwlEl.textContent = "HPWL " + C.totalHpwl(C.TINY, pos).toFixed(1);
    renderChallenges(false);
  },
});
hpwlEl.textContent = "HPWL " + C.totalHpwl(C.TINY, START).toFixed(1);

netsBox.addEventListener("change", () => board.redraw());

const listEl = document.getElementById("challenges");
const scoreEl = document.getElementById("score");

function renderChallenges(evaluate) {
  const pos = board.getPositions();
  let n = 0;
  listEl.innerHTML = "";
  for (const ch of CHALLENGES) {
    let pass = false;
    if (evaluate && state.dirty) {
      try { pass = !!ch.check(pos); } catch (e) { pass = false; }
      if (pass) state.passed.add(ch.id); else state.passed.delete(ch.id);
    } else if (state.passed.has(ch.id) && state.dirty) {
      pass = true;
    }
    if (pass) n++;
    const li = document.createElement("li");
    li.className = pass ? "pass" : "fail";
    li.innerHTML = `<span class="st">${pass ? "PASS" : "—"}</span> ${ch.text}`;
    listEl.appendChild(li);
  }
  scoreEl.textContent = `${n} / ${CHALLENGES.length} passed`;
  scoreEl.dataset.passed = String(n);
}

document.getElementById("check").addEventListener("click", () => renderChallenges(true));
document.getElementById("reset").addEventListener("click", () => {
  state.dirty = false;
  state.passed.clear();
  board.setPositions(START);
  hpwlEl.textContent = "HPWL " + C.totalHpwl(C.TINY, START).toFixed(1);
  renderChallenges(false);
});

renderChallenges(false);
window.__lab = { state, board, challenges: CHALLENGES.map((c) => c.id) };  // test hook
