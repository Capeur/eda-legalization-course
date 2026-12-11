// Lab 11 browser lab — owns the interactive benchmark results table / compare harness
// (CURRICULUM_MAP Lab 11, offline: no board gaming, the table is the widget).
// For every course instance (tiny_legal, half_site, macro_block, macro_jam) the harness runs
//   global   = C.overlapRemove  (snap + one left-to-right pass per row)
//   detailed = C.abacusLite     (every row tried per cell)
// and records legality / displacement / HPWL / runtime (avg of 100 measured runs), plus the
// recorded hand-reference row where the instance has one (tiny_legal, macro_jam).
// Anti-gaming: nothing passes on load / Start / Reset; quizzes need an explicit answer, the table
// challenges need the learner's own "Run benchmark".
import * as C from "../../../assets/legalization-core.js";
import { createBoard } from "../../../assets/lab-board.js";

const INSTANCE_ORDER = ["tiny_legal", "half_site", "macro_block", "macro_jam"];
const state = { inst: "tiny_legal", preview: "starter", ran: false, running: false, passed: new Set(), quiz: {} };

const fmt = (x) => (Number.isInteger(x) ? String(x) : String(Math.round(x * 10) / 10));
const starterOf = (name) => C.clonePositions(C.INSTANCES[name].starters.overlap);
const resultsOf = (name) => ({
  starter: starterOf(name),
  global: C.overlapRemove(C.INSTANCES[name], starterOf(name)),
  detailed: C.abacusLite(C.INSTANCES[name], starterOf(name)),
  reference: C.INSTANCES[name].reference ? C.clonePositions(C.INSTANCES[name].reference) : null,
});
const metricsOf = (name, pos) => {
  const inst = C.INSTANCES[name];
  const rep = C.legalityReport(inst, pos);
  return { legal: rep.legal, ov: rep.overlaps, disp: C.totalDisplacement(inst, inst.starters.overlap, pos), hpwl: C.totalHpwl(inst, pos) };
};
function timeUs(name, method) {
  const inst = C.INSTANCES[name];
  const start = inst.starters.overlap;
  const fn = method === "global" ? () => C.overlapRemove(inst, start) : () => C.abacusLite(inst, start);
  fn(); // warm up
  const t0 = performance.now();
  for (let i = 0; i < 100; i++) fn();
  return (performance.now() - t0) * 1000 / 100;
}

const CHALLENGES = [
  { id: "metrics", quiz: ["legality, displacement, HPWL, runtime", "only HPWL", "only runtime", "gate count and area"], correct: 0,
    text: "The benchmark harness records, per run: … (choose, then Check)" },
  { id: "jam", quiz: ["FAILS — M clamped to x=9, still overlapping D (ILLEGAL)", "succeeds with disp 1", "is skipped by the harness", "crashes the page"], correct: 0,
    text: "On macro_jam the global pipeline's row-preserving pack … (choose, then Check)" },
  { id: "rows", needsRun: true,
    text: "Run benchmark, then Check: all 4 instances have both pipeline rows filled (8 runs recorded).",
    check: () => state.ran && INSTANCE_ORDER.every((n) => ["global", "detailed"].every((m) => {
      const td = document.querySelector(`#bench tr[data-inst="${n}"][data-method="${m}"] td[data-m="legal"]`);
      return td && td.textContent !== "—";
    })) },
  { id: "toy", needsRun: true,
    text: "tiny_legal row: global LEGAL disp 6 / HPWL 32; detailed LEGAL disp 4 / HPWL 38.",
    check: () => { const g = metricsOf("tiny_legal", resultsOf("tiny_legal").global), d = metricsOf("tiny_legal", resultsOf("tiny_legal").detailed);
      return g.legal && g.disp === 6 && g.hpwl === 32 && d.legal && d.disp === 4 && d.hpwl === 38; } },
  { id: "jamrow", needsRun: true,
    text: "macro_jam row: global ILLEGAL (1 overlap), detailed LEGAL disp 2 / HPWL 14, reference disp 1.",
    check: () => { const R = resultsOf("macro_jam");
      const g = metricsOf("macro_jam", R.global), d = metricsOf("macro_jam", R.detailed), r = metricsOf("macro_jam", R.reference);
      return !g.legal && g.ov === 1 && d.legal && d.disp === 2 && d.hpwl === 14 && r.legal && r.disp === 1; } },
];

/* ---- board (preview of the selected instance) ---- */
const netsBox = document.getElementById("nets");
const board = createBoard(document.getElementById("board"), {
  positions: starterOf(state.inst),
  inst: C.INSTANCES[state.inst],
  showNets: () => netsBox.checked,
  markOverlaps: true,
  onChange() { renderLive(); },
});
netsBox.addEventListener("change", () => board.redraw());

const instNameEl = document.getElementById("instname");
const dispEl = document.getElementById("disp");
const hpwlEl = document.getElementById("hpwl");
const ovEl = document.getElementById("ov");
const verdictEl = document.getElementById("verdict");
const previewSel = document.getElementById("preview");
const benchBody = document.getElementById("bench-body");
const listEl = document.getElementById("challenges");
const scoreEl = document.getElementById("score");

function renderLive() {
  const inst = C.INSTANCES[state.inst];
  const p = board.getPositions();
  const rep = C.legalityReport(inst, p);
  instNameEl.textContent = state.inst;
  dispEl.textContent = fmt(C.totalDisplacement(inst, inst.starters.overlap, p));
  hpwlEl.textContent = fmt(C.totalHpwl(inst, p));
  ovEl.textContent = String(rep.overlaps);
  verdictEl.textContent = rep.legal ? "LEGAL" : `ILLEGAL (${rep.overlaps} overlap${rep.overlaps === 1 ? "" : "s"})`;
  verdictEl.className = rep.legal ? "legal" : "illegal";
  verdictEl.id = "verdict";
}

function showPreview() {
  const R = resultsOf(state.inst);
  const pos = R[state.preview] || R.starter;
  board.setPositions(pos);
  renderLive();
}

/* ---- benchmark table ---- */
function buildTableShell() {
  benchBody.innerHTML = "";
  for (const name of INSTANCE_ORDER) {
    for (const method of ["global", "detailed", "reference"]) {
      const tr = document.createElement("tr");
      tr.dataset.inst = name;
      tr.dataset.method = method;
      const label = method === "global" ? "global (snap+pack)" : method === "detailed" ? "detailed (Abacus)" : "reference (hand)";
      tr.innerHTML = `<td>${name}</td><td data-m="method">${label}</td>` +
        ["legal", "disp", "hpwl", "time"].map((m) => `<td data-m="${m}">—</td>`).join("");
      benchBody.appendChild(tr);
    }
  }
}

function fillRow(name, method, m, us) {
  const tr = benchBody.querySelector(`tr[data-inst="${name}"][data-method="${method}"]`);
  const legalTd = tr.querySelector('[data-m="legal"]');
  legalTd.textContent = m.legal ? "LEGAL" : `ILLEGAL (${m.ov})`;
  legalTd.className = m.legal ? "ok" : "bad";
  tr.querySelector('[data-m="disp"]').textContent = fmt(m.disp);
  tr.querySelector('[data-m="hpwl"]').textContent = fmt(m.hpwl);
  tr.querySelector('[data-m="time"]').textContent = us == null ? "—" : `${us.toFixed(1)} µs`;
}

function runBenchmark() {
  if (state.running) return;
  state.running = true;
  state.ran = false;
  buildTableShell();
  const jobs = [];
  for (const name of INSTANCE_ORDER) {
    jobs.push(() => { fillRow(name, "global", metricsOf(name, resultsOf(name).global), timeUs(name, "global")); });
    jobs.push(() => { fillRow(name, "detailed", metricsOf(name, resultsOf(name).detailed), timeUs(name, "detailed")); });
    jobs.push(() => {
      const ref = C.INSTANCES[name].reference;
      if (ref) fillRow(name, "reference", metricsOf(name, C.clonePositions(ref)), null);
      else {
        const tr = benchBody.querySelector(`tr[data-inst="${name}"][data-method="reference"]`);
        tr.querySelector('[data-m="legal"]').textContent = "—";
      }
    });
  }
  let i = 0;
  const step = () => {
    if (i < jobs.length) { jobs[i](); i++; setTimeout(step, 120); }
    else { state.running = false; state.ran = true; renderChallenges(false); }
  };
  step();
}

function renderChallenges(evaluate) {
  let n = 0;
  listEl.innerHTML = "";
  for (const ch of CHALLENGES) {
    let pass = false;
    if (evaluate) {
      if (ch.quiz) pass = state.quiz[ch.id] === ch.correct;
      else if (ch.needsRun && state.ran) { try { pass = !!ch.check(); } catch (e) { pass = false; } }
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
  document.querySelectorAll(".btn.inst").forEach((x) => x.classList.toggle("active", x === b));
  board.setInstance(C.INSTANCES[state.inst], starterOf(state.inst));
  showPreview();
}));
previewSel.addEventListener("change", () => { state.preview = previewSel.value; showPreview(); });
document.getElementById("run-bench").addEventListener("click", runBenchmark);
document.getElementById("reset").addEventListener("click", () => {
  state.ran = false; state.running = false; state.preview = "starter";
  state.passed.clear(); state.quiz = {};
  previewSel.value = "starter";
  buildTableShell();
  board.setInstance(C.INSTANCES[state.inst], starterOf(state.inst));
  renderLive();
  renderChallenges(false);
});
document.getElementById("check").addEventListener("click", () => renderChallenges(true));

buildTableShell();
renderLive();
renderChallenges(false);
window.__lab = { state, board, INSTANCE_ORDER, resultsOf, metricsOf, runBenchmark };   // test hook
