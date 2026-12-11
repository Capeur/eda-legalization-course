#!/usr/bin/env python3
"""Node-vs-Python parity test for the shared canonical engine.

  python3 tests/test_core_parity.py        (from the repo root; needs `node` on PATH)

Asserts 0 DELTA between shared/legalization-core.js (via tests/js_probe.mjs) and
shared/legalization_core.py on all standard instances (tiny_legal overlap + float starters,
half_site, macro_block, macro_jam): legality reports (exact reason strings), snap / overlap-removal /
Abacus positions, displacement (all-cell and movable-only), HPWL, cost at lambda 1 and 5, rule probes
(snapX half-to-even, nearest_row, roundHalfEven). Also pins the JS INSTANCES to shared/instances.json
and checks the tiny_legal GOLDENS (Abacus disp 4 / HPWL 38 / B(4,0) / C(4,4) — the fixed upstream bug).

Exit 0 on 0 DELTA, exit 1 otherwise.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "shared"))
import legalization_core as P  # noqa: E402

TOL = 1e-12


def as_xy(pos):
    return {cid: [float(p["x"]), float(p["y"])] for cid, p in pos.items()}


def run_instance(inst, starter):
    report = P.legality_report(inst, starter)
    snap = P.greedy_snap(inst, starter)
    overlap = P.overlap_remove(inst, starter)
    tetris = P.tetris_pack(inst, starter)
    abacus = P.abacus_lite(inst, starter)

    def metrics(pos):
        return {
            "positions": as_xy(pos),
            "report": P.legality_report(inst, pos),
            "disp": P.total_displacement(inst, starter, pos),
            "dispMovable": P.total_displacement(inst, starter, pos, movable_only=True),
            "hpwl": P.total_hpwl(inst, pos),
            "costL1": P.cost(inst, pos, starter, 1),
            "costL5": P.cost(inst, pos, starter, 5),
        }

    return {"report": report, "snap": metrics(snap), "overlap": metrics(overlap),
            "tetris": metrics(tetris), "abacus": metrics(abacus), "ruleChecks": P.rule_checks(inst, starter)}


def python_probe():
    out = {"instances": P.INSTANCES, "ruleProbes": {}, "runs": {}}
    out["ruleProbes"]["snapX"] = [
        [x, w, W, P.snap_x({"chip": {"W": W, "siteW": 1}}, x, w)]
        for (x, w, W) in [(2.5, 2, 12), (3.5, 2, 12), (7.6, 2, 8), (-0.4, 2, 8), (11.6, 2, 12), (0.4, 1, 12)]
    ]
    out["ruleProbes"]["nearestRow"] = [
        [y, rows, P.nearest_row(y, rows)]
        for (y, rows) in [(1.0, [0, 2, 4]), (3.0, [0, 2, 4]), (1.2, [0, 2, 4]), (1.0, [0, 2])]
    ]
    out["ruleProbes"]["roundHalfEven"] = [
        [x, P.round_half_even(x)] for x in [2.5, 3.5, -0.5, 0.4]
    ]
    for name, inst in P.INSTANCES.items():
        out["runs"][name] = {}
        for starter_name, starter in inst["starters"].items():
            out["runs"][name][starter_name] = run_instance(inst, starter)
        if inst.get("reference"):
            ref = inst["reference"]
            out["runs"][name]["reference"] = {
                "report": P.legality_report(inst, ref),
                "hpwl": P.total_hpwl(inst, ref),
                "dispFromOverlap": P.total_displacement(inst, inst["starters"]["overlap"], ref),
            }
    return out


def norm(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return 0.0 if v == 0 else float(v)
    if isinstance(v, list):
        return [norm(x) for x in v]
    if isinstance(v, dict):
        return {k: norm(x) for k, x in v.items()}
    return v


def compare(a, b, path, deltas):
    a, b = norm(a), norm(b)
    if isinstance(a, bool) or isinstance(b, bool):
        if a != b:
            deltas.append(f"{path}: js={a!r} py={b!r}")
        return
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if abs(a - b) > TOL:
            deltas.append(f"{path}: js={a!r} py={b!r}")
        return
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            deltas.append(f"{path}: length js={len(a)} py={len(b)}")
            return
        for i, (x, y) in enumerate(zip(a, b)):
            compare(x, y, f"{path}[{i}]", deltas)
        return
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            deltas.append(f"{path}: keys js={sorted(a)} py={sorted(b)}")
            return
        for k in a:
            compare(a[k], b[k], f"{path}.{k}", deltas)
        return
    if a != b:
        deltas.append(f"{path}: js={a!r} py={b!r}")


def golden_checks(js):
    """Anchor to the upstream checker goldens (the bug we fixed): tiny_legal overlap starter."""
    fails = []
    runs = js["runs"]["tiny_legal"]["overlap"]
    g = P.GOLDENS["abacus"]
    ab = runs["abacus"]
    if ab["positions"] != {k: [float(v[0]), float(v[1])] for k, v in g["positions"].items()}:
        fails.append(f"abacus positions {ab['positions']} != golden {g['positions']}")
    for key, got in [("disp", ab["disp"]), ("hpwl", ab["hpwl"]), ("costL1", ab["costL1"]), ("costL5", ab["costL5"])]:
        if abs(got - g[key]) > TOL:
            fails.append(f"abacus {key}: {got} != golden {g[key]}")
    ov = runs["overlap"]
    g2 = P.GOLDENS["overlapRemove"]
    for key, got in [("disp", ov["disp"]), ("hpwl", ov["hpwl"]), ("costL1", ov["costL1"]), ("costL5", ov["costL5"])]:
        if abs(got - g2[key]) > TOL:
            fails.append(f"overlap_remove {key}: {got} != golden {g2[key]}")
    te = runs["tetris"]
    g2t = P.GOLDENS["tetris"]
    if te["positions"] != {k: [float(v[0]), float(v[1])] for k, v in g2t["positions"].items()}:
        fails.append(f"tetris positions {te['positions']} != golden {g2t['positions']}")
    for key, got in [("disp", te["disp"]), ("hpwl", te["hpwl"]), ("costL1", te["costL1"]), ("costL5", te["costL5"])]:
        if abs(got - g2t[key]) > TOL:
            fails.append(f"tetris {key}: {got} != golden {g2t[key]}")
    sf = js["runs"]["tiny_legal"]["float"]["snap"]
    g3 = P.GOLDENS["snapFloat"]
    if sf["report"]["legal"] != g3["legal"] or sf["report"]["overlaps"] != g3["overlaps"]:
        fails.append(f"snap float report {sf['report']} != golden {g3}")
    if abs(sf["disp"] - g3["disp"]) > 1e-9 or abs(sf["dispMovable"] - g3["dispMovable"]) > 1e-9:
        fails.append(f"snap float disp {sf['disp']}/{sf['dispMovable']} != golden {g3['disp']}/{g3['dispMovable']}")
    ref = js["runs"]["tiny_legal"]["reference"]
    if abs(ref["hpwl"] - P.GOLDENS["reference"]["hpwl"]) > TOL or abs(ref["dispFromOverlap"] - P.GOLDENS["reference"]["dispFromOverlap"]) > TOL:
        fails.append(f"reference {ref} != golden {P.GOLDENS['reference']}")
    # bug-fix probes: half-to-even
    probes = {tuple(p[:3]): p[3] for p in js["ruleProbes"]["snapX"]}
    if abs(probes[(2.5, 2, 12)] - 2.0) > TOL or abs(probes[(3.5, 2, 12)] - 4.0) > TOL:
        fails.append(f"snapX half-to-even probes wrong: {probes}")
    return fails


def main():
    node = subprocess.run(["node", str(ROOT / "tests" / "js_probe.mjs")], capture_output=True, text=True)
    if node.returncode != 0:
        print("node probe FAILED:\n" + node.stderr)
        return 1
    js = json.loads(node.stdout)
    py = python_probe()

    deltas = []
    compare(js, py, "$", deltas)

    # instances.json is the single source of truth: JS INSTANCES and the Python twin must equal it
    with (ROOT / "shared" / "instances.json").open(encoding="utf-8") as f:
        data = json.load(f)
    compare(js["instances"], data, "$.instances_vs_json", deltas)

    compared = json.dumps(js).count(":")  # rough magnitude of compared values
    gfails = golden_checks(js)

    n_inst = len(P.INSTANCES)
    n_runs = sum(len(v) for v in js["runs"].values())
    print(f"instances: {n_inst} (tiny_legal overlap+float, half_site, macro_block, macro_jam)")
    print(f"runs compared (starter x instance): {n_runs}; values compared: ~{compared}")
    if deltas:
        print(f"DELTA: {len(deltas)}")
        for d in deltas[:40]:
            print("  " + d)
    else:
        print("DELTA: 0  (JS == Python on every value, reason string and position)")
    if gfails:
        print("GOLDEN FAIL:")
        for g in gfails:
            print("  " + g)
    else:
        print("GOLDENS: PASS (abacus disp 4 / HPWL 38 / cost 42-58 / B(4,0) / C(4,4); overlap-removal disp 6 / HPWL 32; snapX(2.5)=2, snapX(3.5)=4)")
    if deltas or gfails:
        print("PARITY: FAIL")
        return 1
    print("PARITY: PASS — 0 DELTA")
    return 0


if __name__ == "__main__":
    sys.exit(main())
