// Lab 06 browser lab — owns "Apply Abacus" + the collapsible live Abacus step-trace table
// (CURRICULUM_MAP Lab 06). Canonical rules from shared/legalization-core.js: increasing original x
// (ties by id), per row the candidate is the first feasible of [snap(x), 0], min L1 cost, a tie within
// TIE=1e-12 goes to the smaller x. Golden on the overlap starter: disp 4, HPWL 38, B(4,0), C(4,4);
// 4 is the CP-SAT-certified minimum. NO lambda slider here (Lab 09 owns it).
// Anti-gaming: nothing passes on load / Start / Reset; quizzes need an explicit answer, the Abacus
// challenges require pressing "Apply Abacus".
import * as C from "../../../assets/legalization-core.js";
import { createBoard } from "../../../assets/lab-board.js";

const START = C.clonePositions(C.OVERLAP_PLACEMENT);
const state = { applied: false, passed: new Set(), quiz: {} };

const CHALLENGES = [
  { id: "order", quiz: ["increasing original x (ties by id)", "alphabetical id", "decreasing original x"], correct: 0,
    text: "Abacus processes the movable cells by… (choose, then Check)" },
  { id: "tie", quiz: ["the larger candidate x", "the smaller candidate x", "the middle row"], correct: 1,
    text: "Two rows tie in L1 within 1e-12 — the tie-break picks… (choose, then Check)" },
  { id: "disp", needsApply: true,
    text: "Apply Abacus, then Check: total displacement = 4 — the certified minimum.",
    check: () => Math.abs(C.totalDisplacement(C.TINY, START, C.abacusLite(C.TINY, START)) - 4) < 1e-9 },
  { id: "hpwl", needsApply: true,
    text: "HPWL = 38 and the verdict is LEGAL after Apply Abacus.",
    check: () => { const p = C.abacusLite(C.TINY, START); return C.totalHpwl(C.TINY, p) === 38 && C.legalityReport(C.TINY, p).legal; } },
  { id: "golden", needsApply: true,
    text: "Golden slots: B = (4, 0) and C = (4, 4) — the smaller-x tie-break at work.",
    check: () => { const p = C.abacusLite(C.TINY, START); return p.B.x === 4 && p.B.y === 0 && p.C.x === 4 && p.C.y === 4; } },
];

/** Canonical Abacus with a full per-cell trace (same rules as abacusLite, plus the decision log). */
function abacusTrace() {
  const inst = C.TINY;
  const fixed = inst.fixed;
  const origin = C.clonePositions(START);
  const free = Object.keys(inst.cells).filter((id) => !fixed[id] && origin[id]);
  const order = [...free].sort((a, b) => origin[a].x - origin[b].x || (a < b ? -1 : a > b ? 1 : 0));
  const placed = {};
  for (const [fid, fp] of Object.entries(fixed)) placed[fid] = { x: fp.x, y: fp.y };
  const rows = [];
  for (const id of order) {
    const w = C.cellWidth(inst, id);
    const cands = [];
    let best = null, bestCost = Infinity, tieNote = "";
    for (const rowY of inst.chip.rows) {
      const occupied = Object.entries(placed)
        .filter(([, p]) => Math.abs(p.y - rowY) <= C.EPS)
        .map(([oid, p]) => [p.x, p.x + C.cellWidth(inst, oid)])
        .sort((a, b) => a[0] - b[0]);
      const prefer = C.snapX(origin[id].x, w, inst);
      let cand = tryPlace(inst, prefer, occupied, w);
      const fromZero = cand === null;
      if (cand === null) cand = tryPlace(inst, 0, occupied, w);
      const cost = cand === null ? null : Math.abs(cand - origin[id].x) + Math.abs(rowY - origin[id].y);
      cands.push({ row: rowY, prefer, cand, cost, fromZero });
      if (cand !== null) {
        if (cost < bestCost - C.TIE || (Math.abs(cost - bestCost) <= C.TIE && (best === null || cand < best.x))) {
          if (best !== null && Math.abs(cost - bestCost) <= C.TIE) tieNote = `tie ${bestCost} within 1e-12 → smaller x`;
          bestCost = cost;
          best = { x: cand, y: rowY };
        }
      }
    }
    if (best === null) best = { x: C.snapX(origin[id].x, w, inst), y: C.snapY(origin[id].y, inst) };
    placed[id] = best;
    rows.push({ cell: id, cands, chosen: best, cost: bestCost, tieNote });
  }
  const out = {};
  const snapped = C.greedySnap(inst, START);
  for (const id of Object.keys(inst.cells)) out[id] = placed[id] || snapped[id];
  return { order, rows, final: out };
}

function tryPlace(inst, start, occupied, w) {
  const W = inst.chip.W;
  let xx = start;
  for (let guard = 0; guard < W + 2; guard++) {
    let hit = null;
    for (const [o0, o1] of occupied) {
      if (C.intervalsOverlap(xx, xx + w, o0, o1)) { hit = o1; break; }
    }
    if (hit === null) return xx + w <= W ? xx : null;
    xx = hit;
  }
  return null;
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
const traceDetails = document.getElementById("trace");
const traceBody = document.querySelector("#tracetable tbody");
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

function renderTrace(trace) {
  traceBody.innerHTML = "";
  trace.rows.forEach((r, i) => {
    for (const c of r.cands) {
      const tr = document.createElement("tr");
      const isChosen = c.cand !== null && c.row === r.chosen.y && c.cand === r.chosen.x;
      if (isChosen) tr.className = "chosen";
      const candTxt = c.cand === null ? "infeasible" : `x=${c.cand}${c.fromZero ? " (from 0)" : ""}`;
      const costTxt = c.cost === null ? "—" : String(Math.round(c.cost * 1000) / 1000);
      tr.innerHTML =
        (c === r.cands[0] ? `<td rowspan="${r.cands.length}">${r.cell} <span class="hint">(#${i + 1})</span></td>` : "") +
        `<td>y=${c.row} (prefer ${c.prefer}) → ${candTxt}, L1 ${costTxt}</td>` +
        (c === r.cands[0] ? `<td rowspan="${r.cands.length}">${r.tieNote || "min cost"}</td>` : "") +
        (c === r.cands[0] ? `<td rowspan="${r.cands.length}">(${r.chosen.x}, ${r.chosen.y}) cost ${Math.round(r.cost * 1000) / 1000}</td>` : "");
      if (isChosen) tr.dataset.chosen = "1";
      traceBody.appendChild(tr);
    }
  });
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

document.getElementById("apply").addEventListener("click", () => {
  const trace = abacusTrace();
  state.applied = true;
  board.setPositions(trace.final);
  renderTrace(trace);
  traceDetails.open = true;
  renderLive();
  renderChallenges(false);
});
document.getElementById("reset").addEventListener("click", () => {
  state.applied = false;
  state.passed.clear();
  state.quiz = {};
  traceDetails.open = false;
  traceBody.innerHTML = `<tr><td colspan="4" class="hint">not applied yet — press Apply Abacus</td></tr>`;
  board.setPositions(START);
  renderLive();
  renderChallenges(false);
});
document.getElementById("check").addEventListener("click", () => renderChallenges(true));

renderLive();
renderChallenges(false);
window.__lab = { state, board, abacusTrace };   // test hook
