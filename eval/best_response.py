"""Is this a GAME, or a one-sided decision problem? The four best-response tests.

A game requires that players condition on each other. The v5 hazard model already
carries the team->coin direction (model B takes b_team_exited). What has never been
measured is whether the CROWD responds to the TEAM. Without that, there is no feedback
loop and "game theory" is decoration over a one-player decision problem.

    B1  team responds to crowd   — team SELL in [i] vs crowd NET INFLOW in [i-1].
                                   Kyle (1985) predicts positive: informed sellers
                                   camouflage in retail inflow. This is the hypothesis
                                   tv_net_flow_recent already encodes.
    B2  crowd responds to team   — crowd NET INFLOW in [i] vs team SELL in [i-1].
                                   THE LOAD-BEARING TEST. If null, the track closes.
    B3  team responds to depth   — team SELL in [i] vs pool DEPTH (state, strictly
                                   before i), partialled on interval index.
                                   Diamond-Dybvig: a draining pool should accelerate
                                   the run.
    B4  which direction dominates — |B1| vs |B2|, paired by coin.

THE CONFOUND THAT WOULD FAKE ALL OF THIS: a busy coin has more of everything, so
pooling raw counts across coins correlates activity with activity. That is #17 and #24
in a new costume. So every statistic here is computed WITHIN a coin first and only then
aggregated across coins — cross-coin activity differences cannot enter. B3 additionally
partials out the interval index, because depth and team selling BOTH decline with time
and would correlate for that reason alone.

Bootstrapped BY COIN. Intervals within a coin are correlated; resampling intervals
would shrink the CI and manufacture significance (the #19 discipline).

    uv run python -m eval.best_response [--limit N] [--by-class]

--by-class runs the RECURRENCE partition (see src/analyzer/player_class.py) instead of
the single pooled "crowd". That partition overturned this module's own first result —
see NEGATIVE_RESULTS #27. Do not quote a pooled non-team number again.
"""

from __future__ import annotations

import sys

import numpy as np

from src.analyzer.strategy_panel import build_panel

MIN_ACTIVE_INTERVALS = 6      # per coin, or its within-coin rho is noise
MIN_COINS = 60
MIN_PAIRS = 500               # the standing n-gate on coin-intervals
BOOTSTRAP = 3000
HORIZON_S = 3600


def _rank(x):
    order = np.argsort(np.argsort(x))
    return order.astype(float)


def _spearman(x, y):
    if len(x) < 4:
        return None
    rx, ry = _rank(x), _rank(y)
    if rx.std() == 0 or ry.std() == 0:
        return None
    return float(np.corrcoef(rx, ry)[0, 1])


def _partial_spearman(x, y, z):
    """Spearman(x, y) with z partialled out — rank-residualise both on z."""
    if len(x) < 5:
        return None
    rx, ry, rz = _rank(x), _rank(y), _rank(z)
    if rz.std() == 0:
        return _spearman(x, y)
    def resid(v):
        b = np.polyfit(rz, v, 1)
        return v - (b[0] * rz + b[1])
    ex, ey = resid(rx), resid(ry)
    if ex.std() == 0 or ey.std() == 0:
        return None
    return float(np.corrcoef(ex, ey)[0, 1])


def series(panel):
    """Per-interval action/state series for one coin."""
    team_sell = np.array([p.act("team").sol_out for p in panel])
    crowd_net = np.array([p.act("crowd").net_sol for p in panel])
    depth = np.array([p.depth_sol for p in panel])
    active = np.array([sum(a.n_buys + a.n_sells for a in p.actions.values())
                       for p in panel])
    return team_sell, crowd_net, depth, active


def per_coin_stats(panel):
    ts, cn, dp, act = series(panel)
    if int((act > 0).sum()) < MIN_ACTIVE_INTERVALS:
        return None
    out = {}
    out["B1"] = _spearman(ts[1:], cn[:-1])          # team now vs crowd before
    out["B2"] = _spearman(cn[1:], ts[:-1])          # crowd now vs team before
    idx = np.arange(len(ts), dtype=float)
    out["B3"] = _partial_spearman(ts, dp, idx)      # team vs depth, time removed
    out["n_pairs"] = len(ts) - 1
    return out


def _boot_median(vals, seed=0):
    a = np.array([v for v in vals if v is not None], dtype=float)
    if len(a) < MIN_COINS:
        return None
    rng = np.random.default_rng(seed)
    meds = [float(np.median(rng.choice(a, len(a), replace=True))) for _ in range(BOOTSTRAP)]
    m = np.array(meds)
    return {"n": len(a), "median": float(np.median(a)),
            "lo": float(np.percentile(m, 2.5)), "hi": float(np.percentile(m, 97.5)),
            "p_null": float(min((m <= 0).mean(), (m >= 0).mean()) * 2)}


def by_class(conn, coins, counts):
    """B1/B2 per recurrence class. Leave-one-out: the count for coin X excludes X."""
    from src.analyzer.player_class import recurrence_class
    classes = ("transient", "occasional", "frequent", "infrastructure")
    n_int = len(GRID_EDGES) - 1
    b1 = {c: [] for c in classes}; b2 = {c: [] for c in classes}
    used = 0
    for r in coins:
        tape = conn.execute("""
            SELECT (ts-?) AS off, side, wallet_address w, sol_amount sol, is_team
            FROM post_grad_swaps WHERE token_mint=? AND ts>=? AND ts<? ORDER BY ts, slot""",
            (r["g"], r["m"], r["g"], r["g"] + HORIZON_S)).fetchall()
        if len(tape) < 50:
            continue
        team = np.zeros(n_int); flows = {c: np.zeros(n_int) for c in classes}
        act = np.zeros(n_int)
        for x in tape:
            off = x["off"]
            i = next((k for k in range(n_int) if GRID_EDGES[k] <= off < GRID_EDGES[k + 1]), None)
            if i is None:
                continue
            act[i] += 1
            sol = float(x["sol"] or 0.0)
            if x["is_team"]:
                if x["side"] == "sell":
                    team[i] += sol
            else:
                c = recurrence_class(counts.get(x["w"], 1) - 1)
                flows[c][i] += sol if x["side"] == "buy" else -sol
        if int((act > 0).sum()) < MIN_ACTIVE_INTERVALS:
            continue
        used += 1
        for c in classes:
            b1[c].append(_spearman(team[1:], flows[c][:-1]))
            b2[c].append(_spearman(flows[c][1:], team[:-1]))
    return used, classes, b1, b2


def main() -> int:
    import sqlite3
    from src.common.db import get_connection

    args = sys.argv[1:]
    limit = int(args[args.index("--limit") + 1]) if "--limit" in args else 900
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    coins = conn.execute("""
        SELECT ge.token_mint m, ge.graduated_at g FROM graduation_events ge
        JOIN tokens t ON t.mint = ge.token_mint
        WHERE t.platform='pump.fun' AND COALESCE(ge.is_manufactured,0)=0
          AND ge.pipeline_version >= 2
        ORDER BY ge.graduated_at DESC LIMIT ?""", (limit,)).fetchall()

    if "--by-class" in args:
        from src.analyzer.player_class import coin_counts
        counts = coin_counts(conn)
        used, classes, b1, b2 = by_class(conn, coins, counts)
        conn.close()
        print(f"BEST-RESPONSE BY RECURRENCE CLASS — {used} coins, {len(counts):,} wallets")
        print("leave-one-out: a wallet's coin count excludes the coin it is measured on\n")
        print(f"{'class':<18}{'B1 team<-flow':>30}{'B2 flow<-team':>30}")
        print("-" * 78)
        for c in classes:
            out = []
            for arm, seed in ((b1[c], 1), (b2[c], 2)):
                b = _boot_median(arm, seed)
                out.append(f"{b['median']:+.3f} [{b['lo']:+.3f},{b['hi']:+.3f}] n={b['n']}"
                           if b else "suspended")
            print(f"{c:<18}{out[0]:>30}{out[1]:>30}")
        print("\nNUMBERS ONLY — interpret separately (standing rule).")
        return 0

    stats, pairs = [], 0
    for r in coins:
        tape = [dict(x) for x in conn.execute("""
            SELECT (ts - ?) AS ts_offset, side, wallet_address AS wallet,
                   sol_amount AS sol, price_sol AS price, token_amount AS tokens,
                   is_team, is_sniper, is_smart_money
            FROM post_grad_swaps WHERE token_mint=? AND ts>=? AND ts<? ORDER BY ts, slot""",
            (r["g"], r["m"], r["g"], r["g"] + HORIZON_S))]
        if len(tape) < 50:
            continue
        s = per_coin_stats(build_panel(r["m"], tape))
        if s:
            stats.append(s)
            pairs += s["n_pairs"]
    conn.close()

    print("BEST-RESPONSE TESTS — within-coin Spearman, aggregated across coins")
    print(f"coins={len(stats)}  coin-interval pairs={pairs}  "
          f"(gate: {MIN_COINS} coins / {MIN_PAIRS} pairs)\n")
    if pairs < MIN_PAIRS:
        print("SUSPENDED — below the n-gate. No claim.")
        return 0

    label = {"B1": "B1 team <- crowd inflow (Kyle camouflage)",
             "B2": "B2 crowd <- team selling  [LOAD-BEARING]",
             "B3": "B3 team <- pool depth, time partialled (Diamond-Dybvig)"}
    print(f"{'test':<46}{'n':>5}{'median rho':>12}{'95% CI':>22}{'P(null)':>9}")
    print("-" * 94)
    for k in ("B1", "B2", "B3"):
        b = _boot_median([s[k] for s in stats], seed=hash(k) % 997)
        if b is None:
            print(f"{label[k]:<46}  suspended (under {MIN_COINS} coins)")
            continue
        ci = f"[{b['lo']:+.3f}, {b['hi']:+.3f}]"
        print(f"{label[k]:<46}{b['n']:>5}{b['median']:>+12.3f}{ci:>22}{b['p_null']:>9.1%}")

    # B4 — paired within coin, so the comparison is not two independent samples
    both = [(s["B1"], s["B2"]) for s in stats if s["B1"] is not None and s["B2"] is not None]
    if len(both) >= MIN_COINS:
        d = np.array([abs(a) - abs(b) for a, b in both])
        rng = np.random.default_rng(11)
        m = np.array([float(np.median(rng.choice(d, len(d), replace=True)))
                      for _ in range(BOOTSTRAP)])
        print(f"\nB4 |B1|-|B2| paired by coin (n={len(d)}): median {np.median(d):+.3f}  "
              f"95% CI [{np.percentile(m,2.5):+.3f}, {np.percentile(m,97.5):+.3f}]")
        print("   positive = the team reacts to the crowd more than the crowd reacts to the team")
    print("\nNUMBERS ONLY — interpret separately (standing rule).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
