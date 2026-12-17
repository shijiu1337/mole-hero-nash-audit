"""Standalone zero-dependency verification script for Opening 32 & Phase B latency claims.

Requires only Python 3.10+ standard library (no third-party packages).
Run: python verify_audit.py
"""

from __future__ import annotations

import json
import math
import statistics as st
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent


def solve_zero_sum_exact(matrix: list[list[float]]) -> tuple[list[float], list[float], float]:
    """Solve row-maximizer, column-minimizer zero-sum game via exact rational Bland Simplex LP."""
    payoff = [[Fraction(v) for v in row] for row in matrix]
    m, n = len(payoff), len(payoff[0])
    shift = 1 - min(min(row) for row in payoff)
    zero, one = Fraction(0), Fraction(1)
    tableau = [
        [v + shift for v in row] + [one if i == j else zero for j in range(m)] + [one]
        for i, row in enumerate(payoff)
    ]
    tableau.append([-one] * n + [zero] * (m + 1))
    basis = list(range(n, n + m))

    while True:
        enter = next((j for j, v in enumerate(tableau[-1][:-1]) if v < 0), None)
        if enter is None:
            break
        eligible = [i for i in range(m) if tableau[i][enter] > 0]
        assert eligible, "LP unexpectedly unbounded"
        leave = min(eligible, key=lambda i: (tableau[i][-1] / tableau[i][enter], basis[i]))
        pivot = tableau[leave][enter]
        tableau[leave] = [v / pivot for v in tableau[leave]]
        for i, row in enumerate(tableau):
            if i != leave and row[enter]:
                factor = row[enter]
                tableau[i] = [v - factor * pv for v, pv in zip(row, tableau[leave])]
        basis[leave] = enter

    scale = tableau[-1][-1]
    assert scale > 0
    x = [v / scale for v in tableau[-1][n : n + m]]
    y = [zero] * n
    for i, col in enumerate(basis):
        if col < n:
            y[col] = tableau[i][-1] / scale
    value = one / scale - shift

    # Verify exact minimax optimality certificate
    assert sum(x) == one and sum(y) == one and min(x) >= zero and min(y) >= zero
    lower = min(sum(w * cell for w, cell in zip(x, col)) for col in zip(*payoff))
    upper = max(sum(w * cell for w, cell in zip(y, row)) for row in payoff)
    assert lower == value == upper, "Minimax certificate failed"
    return [float(v) for v in x], [float(v) for v in y], float(value)


def sample_fixed_draw(weights: list[float], u: float) -> int:
    """Match Python Random.choices cumulative-weight selection for fixed draw u in [0, 1)."""
    cum = 0.0
    total = sum(weights)
    target = u * total
    for idx, w in enumerate(weights):
        cum += w
        if target < cum:
            return idx
    return len(weights) - 1


def permute_cols(mat: list[list[float]], order: list[int]) -> list[list[float]]:
    return [[row[idx] for idx in order] for row in mat]


def verify_opening32() -> None:
    data = json.loads((HERE / "opening32_audit_data.json").read_text(encoding="utf-8"))
    u = float(data["reconstructed_fixed_draw_u"])
    conds = data["conditions"]
    swap01 = [1, 0, 2, 3, 4, 5]

    print("=== 1. OPENING 32, TURN 18: EXACT RATIONAL LP & FIXED-DRAW CHECK ===")
    solved = {}
    for name, c in conds.items():
        scores = c["scores_6x6x3"]
        means = c["means_6x6"]
        # Verify means == average of 3 continuation branch scores
        for i in range(6):
            for j in range(6):
                avg = sum(scores[i][j]) / 3.0
                assert abs(avg - means[i][j]) <= 1e-15
        x, y, v = solve_zero_sum_exact(means)
        assert max(abs(a - b) for a, b in zip(x, c["recorded_nash_weights"])) <= 1e-12
        assert max(abs(a - b) for a, b in zip(y, c["recorded_opp_weights"])) <= 1e-12
        assert abs(v - c["recorded_nash_value"]) <= 1e-12
        pick = sample_fixed_draw(x, u)
        assert pick == c["recorded_pick_row"], (name, pick, c["recorded_pick_row"])
        solved[name] = (x, y, v, pick)
        print(f"  {name:15s}: v*={v:.7f}  pick=R{pick+1}  R1={x[0]*100:5.2f}%  R2={x[1]*100:5.2f}%  R6={x[5]*100:5.2f}%")

    print("\n=== 2. FOUR-CONTROL CAUSAL AUDIT (BOTH ARMS) ===")
    for arm in ("point", "oracle"):
        orig = conds[f"{arm}_orig"]
        pres = conds[f"{arm}_preswap"]
        rema = conds[f"{arm}_remap"]

        # Control 1: Pre-score swap (align columns back to orig order via swap01)
        m_orig = orig["means_6x6"]
        m_pres_al = permute_cols(pres["means_6x6"], swap01)
        diffs_1 = [abs(m_pres_al[i][j] - m_orig[i][j]) for i in range(6) for j in range(6)]
        changed_root_1 = sum(1 for d in diffs_1 if d > 0.0)
        max_d1 = max(diffs_1)

        branch_chg_1 = sum(
            1
            for i in range(6)
            for j_orig, j_sw in ((0, 1), (1, 0))
            for k in range(3)
            if pres["scores_6x6x3"][i][j_sw][k] != orig["scores_6x6x3"][i][j_orig][k]
        )
        own_delta_pp = max(abs(a - b) for a, b in zip(solved[f"{arm}_orig"][0], solved[f"{arm}_preswap"][0])) * 100.0
        opp_pres_al = [solved[f"{arm}_preswap"][1][idx] for idx in swap01]
        opp_delta_pp = max(abs(a - b) for a, b in zip(solved[f"{arm}_orig"][1], opp_pres_al)) * 100.0

        assert branch_chg_1 == 36 and changed_root_1 == 12
        assert abs(max_d1 - 0.0322861936357286) < 1e-12
        assert solved[f"{arm}_preswap"][3] != solved[f"{arm}_orig"][3]

        # Control 2: Post-score swap (permute columns 0 & 1 of scored matrix only)
        x_post, y_post, v_post = solve_zero_sum_exact(permute_cols(m_orig, swap01))
        pick_post = sample_fixed_draw(x_post, u)
        assert max(abs(a - b) for a, b in zip(x_post, solved[f"{arm}_orig"][0])) == 0.0
        assert abs(v_post - solved[f"{arm}_orig"][2]) == 0.0
        assert pick_post == solved[f"{arm}_orig"][3]

        # Control 3: Remapped-seed restoration
        m_rema_al = permute_cols(rema["means_6x6"], swap01)
        max_d3 = max(abs(m_rema_al[i][j] - m_orig[i][j]) for i in range(6) for j in range(6))
        branch_chg_3 = sum(
            1
            for i in range(6)
            for j_orig, j_sw in ((0, 1), (1, 0))
            for k in range(3)
            if rema["scores_6x6x3"][i][j_sw][k] != orig["scores_6x6x3"][i][j_orig][k]
        )
        assert branch_chg_3 == 0 and max_d3 == 0.0
        x_r, y_r, v_r, pick_r = solved[f"{arm}_remap"]
        x_o, y_o, v_o, pick_o = solved[f"{arm}_orig"]
        y_r_aligned = [y_r[idx] for idx in swap01]
        assert x_r == x_o and y_r_aligned == y_o and v_r == v_o and pick_r == pick_o

        # Verify 108 continuation seed receipts covering 18 unique SHA-256 seed groups (shared across 6 rows)
        rgrid = rema["continuation_seed_receipts_6x6x3"]
        all_digests = []
        for j in range(6):
            expected_orig_col = swap01[j]
            for k in range(3):
                col_k_digests = {rgrid[i][j][k]["seed_group_sha256"] for i in range(6)}
                assert len(col_k_digests) == 1, "Continuation seed group must be shared across all 6 rows"
                for i in range(6):
                    assert rgrid[i][j][k]["remapped_orig_col"] == expected_orig_col
                    all_digests.append(rgrid[i][j][k]["seed_group_sha256"])
        assert len(all_digests) == 108 and len(set(all_digests)) == 18

        print(
            f"  [{arm:6s}] C1 Pre-swap: 36/36 cont, 12/36 root, max|dM|={max_d1:.7f}, "
            f"own/opp={own_delta_pp:.2f}/{opp_delta_pp:.2f} pp, pick R{solved[f'{arm}_orig'][3]+1}->R{solved[f'{arm}_preswap'][3]+1}"
        )
        print(f"  [{arm:6s}] C2 Post-swap: own_delta=0.00 pp, v*_delta=0, pick unchanged (R{pick_post+1})")
        print(f"  [{arm:6s}] C3 Remap restore: 0/36 cont, 0/36 root, max|dM|=0, 108 receipts / 18 unique groups, pick restored (R{solved[f'{arm}_remap'][3]+1})")

    # Control 4: Cross-arm alignment (point_orig vs oracle_preswap; both ordered [cA, cB, S1, D, A, S2])
    m_pt = conds["point_orig"]["means_6x6"]
    m_or = conds["oracle_preswap"]["means_6x6"]
    changed_cols = set()
    diffs_4 = []
    for i in range(6):
        for j in range(6):
            d = abs(m_or[i][j] - m_pt[i][j])
            diffs_4.append(d)
            if d > 0.0:
                changed_cols.add(j)
    max_d4 = max(diffs_4)
    ratio = 0.0322861936357286 / max_d4
    assert sum(1 for d in diffs_4 if d > 0.0) == 12
    assert changed_cols == {2, 5}, f"Expected only S1 (2) and S2 (5), got {changed_cols}"
    assert solved["point_orig"][1][2] == 0.0 and solved["point_orig"][1][5] == 0.0
    assert abs(max_d4 - 0.0009304947323267587) < 1e-12
    assert solved["point_orig"] == solved["oracle_preswap"]
    print(f"  [cross ] C4 Aligned Pt vs Ora: 12/36 root (0%-wt cols S1,S2 only), max|dM|={max_d4:.7f} ({ratio:.2f}x smaller), identical x*, y*, v*, pick")


def verify_phase_b_latencies() -> None:
    lat = json.loads((HERE / "phase_b_latencies.json").read_text(encoding="utf-8"))
    cand = sorted(float(x) for x in lat["candidate"])
    ctrl = sorted(float(x) for x in lat["control"])
    assert len(cand) == 3475 and len(ctrl) == 3475
    assert cand[-1] < 18.0 and ctrl[-1] < 18.0

    p50_c, p50_k = st.median(cand), st.median(ctrl)
    p95_c = st.quantiles(cand, n=100, method="inclusive")[94]
    p95_k = st.quantiles(ctrl, n=100, method="inclusive")[94]
    drop_pct = (p50_c - p50_k) / p50_k * 100.0

    assert abs(p50_k - 2.3369252) < 1e-4 and abs(p50_c - 1.653659) < 1e-4
    assert abs(p95_k - 3.1233) < 1e-3 and abs(p95_c - 2.2126) < 1e-3
    assert abs(cand[-1] - 10.4164) < 1e-3 and abs(cand[-2] - 2.9733) < 1e-3

    print("\n=== 3. PHASE B WALL-CLOCK LATENCIES (6,950 DECISIONS) ===")
    print(f"  Control (n=3,475): p50={p50_k:.3f} s, p95={p95_k:.3f} s, max={ctrl[-1]:.3f} s (0 latencies >= 18 s)")
    print(f"  Phase B (n=3,475): p50={p50_c:.3f} s, p95={p95_c:.3f} s, max={cand[-1]:.3f} s (second-largest: {cand[-2]:.3f} s; 0 latencies >= 18 s)")
    print(f"  Median change    : {drop_pct:.2f}%")


if __name__ == "__main__":
    verify_opening32()
    verify_phase_b_latencies()
    print("\nALL VERIFICATION CHECKS PASSED.")
