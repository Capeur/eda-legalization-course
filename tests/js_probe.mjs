// js_probe.mjs — run the JS core over all standard instances and print JSON for test_core_parity.py.
// Usage: node tests/js_probe.mjs   (from the repo root; paths are relative to this file)
import * as C from "../shared/legalization-core.js";

const nz = (v) => (typeof v === "number" && v === 0 ? 0 : v); // normalize -0 -> 0
const nzDeep = (v) => {
  if (typeof v === "number") return nz(v);
  if (Array.isArray(v)) return v.map(nzDeep);
  if (v && typeof v === "object") { const o = {}; for (const [k, x] of Object.entries(v)) o[k] = nzDeep(x); return o; }
  return v;
};
const asXY = (pos) => Object.fromEntries(Object.entries(pos).map(([id, p]) => [id, [p.x, p.y]]));

function runInstance(inst, starterName, starter) {
  const report = C.legalityReport(inst, starter);
  const snap = C.greedySnap(inst, starter);
  const overlap = C.overlapRemove(inst, starter);
  const tetris = C.tetrisPack(inst, starter);
  const abacus = C.abacusLite(inst, starter);
  const metrics = (pos) => ({
    positions: asXY(pos),
    report: C.legalityReport(inst, pos),
    disp: C.totalDisplacement(inst, starter, pos),
    dispMovable: C.totalDisplacement(inst, starter, pos, true),
    hpwl: C.totalHpwl(inst, pos),
    costL1: C.cost(inst, pos, starter, 1),
    costL5: C.cost(inst, pos, starter, 5),
  });
  return {
    report,
    snap: metrics(snap),
    overlap: metrics(overlap),
    tetris: metrics(tetris),
    abacus: metrics(abacus),
    ruleChecks: C.ruleChecks(inst, starter),
  };
}

const out = { instances: C.INSTANCES, ruleProbes: {}, runs: {} };

// snap rule probes: [x, w, W, expected] from the checker's _rules
out.ruleProbes.snapX = [
  [2.5, 2, 12], [3.5, 2, 12], [7.6, 2, 8], [-0.4, 2, 8], [11.6, 2, 12], [0.4, 1, 12],
].map(([x, w, W]) => [x, w, W, C.snapX(x, w, { chip: { W, siteW: 1 } })]);
out.ruleProbes.nearestRow = [
  [1.0, [0, 2, 4]], [3.0, [0, 2, 4]], [1.2, [0, 2, 4]], [1.0, [0, 2]],
].map(([y, rows]) => [y, rows, C.nearestRow(y, rows)]);
out.ruleProbes.roundHalfEven = [[2.5, C.roundHalfEven(2.5)], [3.5, C.roundHalfEven(3.5)], [-0.5, C.roundHalfEven(-0.5)], [0.4, C.roundHalfEven(0.4)]];

for (const [name, inst] of Object.entries(C.INSTANCES)) {
  out.runs[name] = {};
  for (const [starterName, starter] of Object.entries(inst.starters)) {
    out.runs[name][starterName] = runInstance(inst, starterName, starter);
  }
  if (inst.reference) {
    out.runs[name].reference = {
      report: C.legalityReport(inst, inst.reference),
      hpwl: C.totalHpwl(inst, inst.reference),
      dispFromOverlap: C.totalDisplacement(inst, inst.starters.overlap, inst.reference),
    };
  }
}

process.stdout.write(JSON.stringify(nzDeep(out)));
