"""legalization_core.py — Python twin of shared/legalization-core.js (canonical legalization engine).

Ported from eda-learning/courses/learn_legalization/common/{solvers,legalizationutil}.py and the
upgraded Lab 02 backup, with the two upstream bugs FIXED (see CURRICULUM_MAP.md "Shared Engine Check"):

  (a) abacus_lite is the canonical rule: increasing original x (ties by id), candidate starts
      [snap(x), 0] only, min L1 cost, tie within TIE -> smaller x.  -> HPWL 38 / disp 4 / B(4,0) / C(4,4)
  (b) snap uses Python round() = round-half-to-even: snap_x(2.5) = 2, snap_x(3.5) = 4.
  (c) legality_report is the explicit five-rule check: ROW, SITE, BOUNDS, FIXED, OVERLAP (half-open).

tests/test_core_parity.py asserts 0 DELTA against the JS core on all standard instances.
Instance data comes from shared/instances.json (the single source of truth; the parity test also
asserts the JS INSTANCES constant deep-equals it).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple, Union

EPS = 1e-6
TIE = 1e-12

Pos = Dict[str, float]
Placement = Dict[str, Pos]

_HERE = Path(__file__).resolve().parent
with (_HERE / "instances.json").open(encoding="utf-8") as _f:
    INSTANCES: Dict[str, dict] = json.load(_f)

TINY = INSTANCES["tiny_legal"]

GOLDENS = {
    "snapFloat": {"legal": False, "overlaps": 3, "disp": 4.4, "dispMovable": 3.8},
    "overlapRemove": {"positions": {"A": [4, 2], "B": [6, 2], "C": [8, 2], "D": [8, 4], "E": [0, 4], "F": [10, 0]},
                      "legal": True, "disp": 6, "hpwl": 32, "costL1": 38, "costL5": 62},
    "tetris": {"positions": {"A": [4, 2], "B": [6, 2], "C": [8, 2], "D": [8, 4], "E": [0, 4], "F": [10, 0]},
               "legal": True, "disp": 6, "hpwl": 32, "costL1": 38, "costL5": 62},
    "abacus": {"positions": {"A": [4, 2], "B": [4, 0], "C": [4, 4], "D": [8, 4], "E": [0, 4], "F": [10, 0]},
               "legal": True, "disp": 4, "hpwl": 38, "costL1": 42, "costL5": 58},
    "reference": {"legal": True, "hpwl": 50, "dispFromOverlap": 14},
}


# ---------------------------------------------------------------- helpers

def clone_positions(pos: Mapping[str, Mapping[str, float]]) -> Placement:
    return {cid: {"x": float(p["x"]), "y": float(p["y"])} for cid, p in pos.items()}


def cell_width(inst: Mapping, cid: str) -> int:
    return int(inst["cells"].get(cid, 1))


def near(a: float, b: float, eps: float = EPS) -> bool:
    return abs(a - b) <= eps


def round_half_even(x: float) -> float:
    """Python's round() IS round-half-to-even; kept as an explicit name for parity with the JS."""
    return float(round(x))


def snap_x(inst: Mapping, x: float, w: int = 1) -> float:
    """clamp(round_half_even(x/siteW)*siteW, 0, W-w) — bug fix (b)."""
    chip = inst["chip"]
    s = round_half_even(float(x) / float(chip["siteW"])) * float(chip["siteW"])
    return float(max(0, min(float(chip["W"]) - w, s)))


def nearest_row(y: float, rows: Sequence[float]) -> float:
    """First minimum wins -> a tie goes to the LOWEST row, like the JS."""
    best = float(rows[0])
    best_d = abs(float(y) - best)
    for r in rows[1:]:
        d = abs(float(y) - float(r))
        if d < best_d:
            best_d = d
            best = float(r)
    return best


def snap_y(inst: Mapping, y: float) -> float:
    return nearest_row(float(y), inst["chip"]["rows"])


def intervals_overlap(a0: float, a1: float, b0: float, b1: float) -> bool:
    """Half-open [a0,a1) x [b0,b1): edge touch at a1==b0 is LEGAL."""
    return a0 < b1 and b0 < a1


def same_row(y1: float, y2: float, eps: float = EPS) -> bool:
    return abs(y1 - y2) <= eps


def in_chip(inst: Mapping, x: float, w: int, y: float) -> bool:
    chip = inst["chip"]
    return 0 <= x and x + w <= chip["W"] and 0 <= y and y + chip["rowH"] <= chip["H"]


def validate_positions(inst: Mapping, positions: Union[Mapping[str, Mapping], Sequence]) -> List[str]:
    problems: List[str] = []
    if isinstance(positions, (list, tuple)):
        entries = [(str(cid), p) for cid, p in positions]
        seen = set()
        for cid, _ in entries:
            if cid in seen:
                problems.append(f"duplicate cell {cid}")
            seen.add(cid)
    else:
        entries = list(positions.items())
    ids = [cid for cid, _ in entries]
    for cid in sorted(inst["cells"].keys()):
        if cid not in ids:
            problems.append(f"missing cell {cid}")
    for cid in sorted(set(ids)):
        if cid not in inst["cells"]:
            problems.append(f"unknown cell {cid}")
    for cid, p in sorted(entries, key=lambda e: e[0]):
        x = float(p["x"]) if p and "x" in p else None
        y = float(p["y"]) if p and "y" in p else None
        if x is None or y is None or not math.isfinite(x) or not math.isfinite(y):
            problems.append(f"non-finite position for {cid}")
    return problems


def legality_report(inst: Mapping, positions: Mapping[str, Mapping], fixed_mode: bool = True) -> dict:
    """The explicit five-rule report (rule c). Same reason strings and order as the JS core."""
    fixed = inst.get("fixed") or {}
    chip = inst["chip"]
    site_w = float(chip["siteW"])
    rows = [float(r) for r in chip["rows"]]
    problems = validate_positions(inst, positions)
    if problems:
        reasons = [f"invalid: {p}" for p in problems]
        return {"legal": False, "reasons": reasons, "reason": reasons[0], "overlaps": 0, "pairs": []}
    reasons: List[str] = []
    ids = sorted(positions.keys())
    for cid in ids:
        p = positions[cid]
        x, y = float(p["x"]), float(p["y"])
        w = cell_width(inst, cid)
        if abs(x / site_w - round_half_even(x / site_w)) > EPS:
            reasons.append(f"{cid}: x={x} not site-aligned")
        if not any(abs(y - r) <= EPS for r in rows):
            reasons.append(f"{cid}: y={y} not on a row bottom [{', '.join(str(r) for r in rows)}]")
        if not in_chip(inst, x, w, y):
            reasons.append(f"{cid}: outside chip")
        if fixed_mode and cid in fixed:
            fx, fy = float(fixed[cid]["x"]), float(fixed[cid]["y"])
            if abs(x - fx) > EPS or abs(y - fy) > EPS:
                reasons.append(f"{cid}: fixed macro moved")
    pairs: List[List[str]] = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            a, b = ids[i], ids[j]
            pa, pb = positions[a], positions[b]
            if not same_row(float(pa["y"]), float(pb["y"])):
                continue
            if intervals_overlap(float(pa["x"]), float(pa["x"]) + cell_width(inst, a),
                                 float(pb["x"]), float(pb["x"]) + cell_width(inst, b)):
                pairs.append([a, b])
                reasons.append(f"overlap {a} vs {b} on row y={float(pa['y'])}")
    return {
        "legal": len(reasons) == 0,
        "reasons": reasons,
        "reason": "ok" if not reasons else reasons[0],
        "overlaps": len(pairs),
        "pairs": pairs,
    }


def rule_checks(inst: Mapping, positions: Mapping[str, Mapping], fixed_mode: bool = True) -> dict:
    """The five rules as individual booleans: ROW, SITE, BOUNDS, FIXED, OVERLAP."""
    problems = validate_positions(inst, positions)
    if problems:
        return {"SITE": False, "ROW": False, "BOUNDS": False, "FIXED": False, "OVERLAP": False, "invalid": problems}
    chip = inst["chip"]
    site_w = float(chip["siteW"])
    rows = [float(r) for r in chip["rows"]]
    fixed = inst.get("fixed") or {}
    site = row = bounds = fixed_ok = True
    for cid in sorted(positions.keys()):
        p = positions[cid]
        x, y = float(p["x"]), float(p["y"])
        w = cell_width(inst, cid)
        if abs(x / site_w - round_half_even(x / site_w)) > EPS:
            site = False
        if not any(abs(y - r) <= EPS for r in rows):
            row = False
        if not in_chip(inst, x, w, y):
            bounds = False
        if fixed_mode and cid in fixed:
            fx, fy = float(fixed[cid]["x"]), float(fixed[cid]["y"])
            if abs(x - fx) > EPS or abs(y - fy) > EPS:
                fixed_ok = False
    return {"SITE": site, "ROW": row, "BOUNDS": bounds, "FIXED": fixed_ok,
            "OVERLAP": legality_report(inst, positions, fixed_mode)["pairs"] == [], "invalid": []}


def is_legal(inst: Mapping, positions: Mapping, fixed_mode: bool = True) -> bool:
    return legality_report(inst, positions, fixed_mode)["legal"]


# ---------------------------------------------------------------- solvers

def greedy_snap(inst: Mapping, positions: Mapping[str, Mapping]) -> Placement:
    """Snap only, no overlap repair; fixed macros keep their exact position."""
    fixed = inst.get("fixed") or {}
    out = clone_positions(positions)
    for cid, p in out.items():
        if cid in fixed:
            out[cid] = {"x": float(fixed[cid]["x"]), "y": float(fixed[cid]["y"])}
            continue
        out[cid] = {"x": snap_x(inst, float(p["x"]), cell_width(inst, cid)), "y": snap_y(inst, float(p["y"]))}
    return out


def _try_place(inst: Mapping, start: float, occupied: List[Tuple[float, float]], w: int) -> Optional[float]:
    W = float(inst["chip"]["W"])
    xx = start
    for _ in range(int(inst["chip"]["W"]) + 2):
        hit = None
        for o0, o1 in occupied:
            if intervals_overlap(xx, xx + w, o0, o1):
                hit = o1
                break
        if hit is None:
            return xx if xx + w <= W else None
        xx = hit
    return None


def overlap_remove(inst: Mapping, positions: Mapping[str, Mapping]) -> Placement:
    """overlap removal (= Tetris-lite): snap, group by nearest row, pack each row left-to-right
    past blocked intervals (fixed macros + placed cells); overflow clamps and STAYS illegal."""
    fixed = inst.get("fixed") or {}
    chip = inst["chip"]
    W = float(chip["W"])
    rows = [float(r) for r in chip["rows"]]
    snapped = greedy_snap(inst, positions)
    by_row: List[List[str]] = [[] for _ in rows]
    for cid in snapped:
        if cid in fixed:
            continue
        y = float(snapped[cid]["y"])
        ri = min(range(len(rows)), key=lambda i: abs(rows[i] - y))
        by_row[ri].append(cid)
    out = clone_positions(snapped)
    for fid, fp in fixed.items():
        out[fid] = {"x": float(fp["x"]), "y": float(fp["y"])}
    for ri, row_y in enumerate(rows):
        ids = by_row[ri]
        if not ids:
            continue
        blocked: List[Tuple[float, float]] = sorted(
            (float(fp["x"]), float(fp["x"]) + cell_width(inst, fid))
            for fid, fp in fixed.items() if abs(float(fp["y"]) - row_y) <= EPS
        )
        cursor = 0.0
        sorted_ids = sorted(ids, key=lambda c: (float(snapped[c]["x"]), c))
        for cid in sorted_ids:
            w = cell_width(inst, cid)
            x = max(cursor, snap_x(inst, float(snapped[cid]["x"]), w))
            moved = True
            while moved:
                moved = False
                for b0, b1 in blocked:
                    if intervals_overlap(x, x + w, b0, b1):
                        x = b1
                        moved = True
            if x + w > W:
                x = float(max(0, W - w))  # overflow clamp: stays illegal
            out[cid] = {"x": x, "y": row_y}
            cursor = x + w
            blocked = sorted(blocked + [(x, x + w)])
    return out


def tetris_pack(inst: Mapping, positions: Mapping[str, Mapping]) -> Placement:
    """Tetris-style packing (Lab 07): NEAREST-ROW ASSIGNMENT FIRST, frozen after — no cross-row
    moves. Then per row a left-to-right slot fill in ORIGINAL-x order (ties by id = placement
    order, NOT snapped-x order like overlap_remove). Slot start = max(cursor, snap(original x));
    push past blocked intervals; overflow clamps to W-w and STAYS illegal.
    On the tiny_legal overlap starter: A(4,2), B(6,2), C(8,2) — disp 6, HPWL 32."""
    fixed = inst.get("fixed") or {}
    chip = inst["chip"]
    W = float(chip["W"])
    rows = [float(r) for r in chip["rows"]]
    out = clone_positions(positions)
    for fid, fp in fixed.items():
        out[fid] = {"x": float(fp["x"]), "y": float(fp["y"])}
    by_row: List[List[str]] = [[] for _ in rows]
    for cid, p in positions.items():
        if cid in fixed:
            continue
        ry = nearest_row(float(p["y"]), rows)
        by_row[rows.index(ry)].append(cid)
    for ri, row_y in enumerate(rows):
        ids = by_row[ri]
        if not ids:
            continue
        blocked: List[Tuple[float, float]] = sorted(
            (float(fp["x"]), float(fp["x"]) + cell_width(inst, fid))
            for fid, fp in fixed.items() if abs(float(fp["y"]) - row_y) <= EPS
        )
        cursor = 0.0
        sorted_ids = sorted(ids, key=lambda c: (float(positions[c]["x"]), c))
        for cid in sorted_ids:
            w = cell_width(inst, cid)
            x = max(cursor, snap_x(inst, float(positions[cid]["x"]), w))
            moved = True
            while moved:
                moved = False
                for b0, b1 in blocked:
                    if intervals_overlap(x, x + w, b0, b1):
                        x = b1
                        moved = True
            if x + w > W:
                x = float(max(0, W - w))  # overflow clamp: stays illegal
            out[cid] = {"x": x, "y": row_y}
            cursor = x + w
            blocked = sorted(blocked + [(x, x + w)])
    return out


def abacus_lite(inst: Mapping, positions: Mapping[str, Mapping]) -> Placement:
    """CANONICAL Abacus (bug fix a): increasing ORIGINAL x (ties by id); per row the candidate is
    the first feasible start among [snap(x), 0]; min L1 cost, tie within TIE -> smaller x,
    full tie keeps the first row tried."""
    fixed = inst.get("fixed") or {}
    rows = [float(r) for r in inst["chip"]["rows"]]
    origin = clone_positions(positions)
    order = sorted(
        [c for c in inst["cells"] if c not in fixed and c in origin],
        key=lambda c: (float(origin[c]["x"]), c),
    )
    placed: Placement = {fid: {"x": float(fp["x"]), "y": float(fp["y"])} for fid, fp in fixed.items()}
    for cid in order:
        w = cell_width(inst, cid)
        best = None
        best_cost = float("inf")
        for row_y in rows:
            occupied = sorted(
                (float(p["x"]), float(p["x"]) + cell_width(inst, oid))
                for oid, p in placed.items() if abs(float(p["y"]) - row_y) <= EPS
            )
            prefer = snap_x(inst, float(origin[cid]["x"]), w)
            cand = _try_place(inst, prefer, occupied, w)
            if cand is None:
                cand = _try_place(inst, 0.0, occupied, w)
            if cand is None:
                continue
            c = abs(cand - float(origin[cid]["x"])) + abs(row_y - float(origin[cid]["y"]))
            if c < best_cost - TIE or (abs(c - best_cost) <= TIE and (best is None or cand < best["x"])):
                best_cost = c
                best = {"x": float(cand), "y": row_y}
        if best is None:
            best = {"x": snap_x(inst, float(origin[cid]["x"]), w), "y": snap_y(inst, float(origin[cid]["y"]))}
        placed[cid] = best
    snapped = greedy_snap(inst, positions)
    out: Placement = {}
    for cid in inst["cells"]:
        out[cid] = placed.get(cid) or snapped[cid]
    return out


# ---------------------------------------------------------------- metrics

def total_displacement(inst: Mapping, before: Mapping[str, Mapping], after: Mapping[str, Mapping],
                       movable_only: bool = False) -> float:
    """L1 on lower-left corners; movable_only skips fixed cells (rule D side view)."""
    fixed = inst.get("fixed") or {}
    s = 0.0
    for cid, p0 in before.items():
        if movable_only and cid in fixed:
            continue
        p1 = after.get(cid)
        if not p1:
            continue
        s += abs(float(p1["x"]) - float(p0["x"])) + abs(float(p1["y"]) - float(p0["y"]))
    return s


def max_per_cell_displacement(inst: Mapping, before: Mapping[str, Mapping], after: Mapping[str, Mapping]) -> float:
    m = 0.0
    for cid, p0 in before.items():
        p1 = after.get(cid)
        if not p1:
            continue
        m = max(m, abs(float(p1["x"]) - float(p0["x"])) + abs(float(p1["y"]) - float(p0["y"])))
    return m


def hpwl_net(inst: Mapping, net: Sequence[str], positions: Mapping[str, Mapping]) -> float:
    """HPWL on cell CENTERS (x + w/2, y + rowH/2)."""
    row_h = float(inst["chip"]["rowH"])
    xs, ys = [], []
    for cid in net:
        p = positions.get(cid)
        if not p:
            continue
        xs.append(float(p["x"]) + cell_width(inst, cid) / 2.0)
        ys.append(float(p["y"]) + row_h / 2.0)
    if not xs:
        return 0.0
    return (max(xs) - min(xs)) + (max(ys) - min(ys))


def total_hpwl(inst: Mapping, positions: Mapping[str, Mapping]) -> float:
    return float(sum(hpwl_net(inst, n, positions) for n in inst["nets"]))


def cost(inst: Mapping, positions: Mapping[str, Mapping], origin: Mapping[str, Mapping], lambda_: float = 1.0) -> float:
    return total_hpwl(inst, positions) + lambda_ * total_displacement(inst, origin, positions)
