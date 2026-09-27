"""Does the ENVIRONMENT change who wins? Payoffs conditioned on coin structure.

#28 established a payoff gradient over the whole population: the more coins a wallet
trades, the more it makes. This asks whether that gradient is a fixed property of the
market or something the coin's own structure moves — the owner's hypothesis being that
a dispersed cap table (no single stranger holding a big slice) changes the game for
everyone in it.

Two conditioning variables, both available AT GRADUATION and therefore point-in-time
honest:

  CONCENTRATION  top3_holder_pct from the frozen graduation_feature_snapshot — the
                 "nobody visibly owns a huge chunk" idea.
  ARRIVAL        n_wallets in the first 5 minutes, from early_attention — "is the coin
                 actually running". Known to predict survival (ROC 0.904) and known to
                 fail on the pump; conditioning PAYOFFS on it is a new question.

Payoffs are the #28 post-grad-only construction: wallets whose entire cost basis is in
the tape, conservation-gated. The team is excluded by that filter, so this is about the
market around the team, not the team.

    uv run python -m eval.payoff_conditions [--limit N]
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict

import numpy as np

from eval.payoff_matrix import HORIZON_S, coin_payoffs
from src.analyzer.player_class import coin_counts

CLASSES = ("transient", "occasional", "frequent", "infrastructure")
MIN_COINS = 60


def _boot(v, seed=0, draws=2000):
    a = np.array(v, dtype=float)
    if len(a) < MIN_COINS:
        return None
    rng = np.random.default_rng(seed)
    m = np.array([a[rng.integers(0, len(a), len(a))].mean() for _ in range(draws)])
    return a.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5), len(a)


def report(title, strata, payoffs):
    """strata: {coin -> 'low'/'high'}; payoffs: {coin -> {class -> pnl}}"""
    print(f"\n{'='*92}\n{title}\n{'='*92}")
    print(f"{'class':<16}{'LOW mean SOL':>26}{'HIGH mean SOL':>26}{'gap':>12}")
    print("-" * 92)
    for c in CLASSES:
        cells = {}
        for band in ("low", "high"):
            v = [payoffs[m].get(c, 0.0) for m, b in strata.items() if b == band and m in payoffs]
            cells[band] = _boot(v, seed=hash(c + band) % 997)
        if not cells["low"] or not cells["high"]:
            print(f"{c:<16}  suspended (n low={len(cells) and '-'}, gate {MIN_COINS})")
            continue
        lo, hi = cells["low"], cells["high"]
        f = lambda t: f"{t[0]:+8.2f} [{t[1]:+7.2f},{t[2]:+7.2f}] n={t[3]}"
        print(f"{c:<16}{f(lo):>26}{f(hi):>26}{hi[0]-lo[0]:>+12.2f}")


def main() -> int:
    import sqlite3
    from src.common.db import get_connection

    args = sys.argv[1:]
    limit = int(args[args.index("--limit") + 1]) if "--limit" in args else 900
    conn = get_connection(); conn.row_factory = sqlite3.Row
    coins = conn.execute("""
        SELECT ge.token_mint m, ge.graduated_at g FROM graduation_events ge
        JOIN tokens t ON t.mint = ge.token_mint
        WHERE t.platform='pump.fun' AND COALESCE(ge.is_manufactured,0)=0
          AND ge.pipeline_version >= 2
        ORDER BY ge.graduated_at DESC LIMIT ?""", (limit,)).fetchall()
    counts = coin_counts(conn)

    conc, arrival, payoffs = {}, {}, {}
    for r in coins:
        tape = conn.execute("""
            SELECT side, wallet_address w, sol_amount sol, token_amount tokens,
                   price_sol price, is_team
            FROM post_grad_swaps WHERE token_mint=? AND ts>=? AND ts<? ORDER BY ts, slot""",
            (r["m"], r["g"], r["g"] + HORIZON_S)).fetchall()
        if len(tape) < 50:
            continue
        bc = {x["w"]: x["s"] for x in conn.execute(
            "SELECT wallet_address w, total_sol_in s FROM bc_accumulation WHERE token_mint=?",
            (r["m"],))}
        pnl, resid = coin_payoffs(tape, bc, counts, r["m"], realised_only=True,
                                  postgrad_only=True)
        if abs(resid) > 1e-6:
            continue                       # conservation gate, per coin
        payoffs[r["m"]] = pnl
        fs = conn.execute("SELECT features_json fj FROM graduation_feature_snapshot "
                          "WHERE token_mint=?", (r["m"],)).fetchone()
        if fs:
            try:
                v = json.loads(fs["fj"] or "{}").get("top3_holder_pct")
                if v is not None:
                    conc[r["m"]] = float(v)
            except Exception:
                pass
        ea = conn.execute("SELECT n_wallets FROM early_attention WHERE token_mint=? "
                          "ORDER BY window_s LIMIT 1", (r["m"],)).fetchone()
        if ea and ea["n_wallets"] is not None:
            arrival[r["m"]] = float(ea["n_wallets"])
    conn.close()

    print(f"coins with conservation-clean payoffs: {len(payoffs)}")
    for name, var in (("TOP-3 HOLDER CONCENTRATION at graduation", conc),
                      ("EARLY CROWD ARRIVAL (distinct wallets, first window)", arrival)):
        common = {m: v for m, v in var.items() if m in payoffs}
        if len(common) < 2 * MIN_COINS:
            print(f"\n{name}: suspended — only {len(common)} coins carry it")
            continue
        med = float(np.median(list(common.values())))
        strata = {m: ("low" if v <= med else "high") for m, v in common.items()}
        report(f"{name}   (median split at {med:.2f}; n={len(common)})", strata, payoffs)
    print("\nNUMBERS ONLY — interpret separately (standing rule).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
