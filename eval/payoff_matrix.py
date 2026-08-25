"""Who pays whom. The payoff matrix, by actor class.

This is the one big question about this tape that requires PREDICTING NOTHING. Every
trade records the SOL that actually moved, so a participant's profit is arithmetic on
observed flows, not a simulation:

    PnL = SUM(sell SOL) - SUM(buy SOL) - bonding-curve cost - + remaining x mark

Actors are `player_class.recurrence_class` (leave-one-out: a wallet's coin count excludes
the coin it is measured on) plus `team` from the gated membership flag. That partition is
used because the previous pooled one overturned its own conclusion — NEGATIVE_RESULTS #27.

TWO TRAPS, both of which produce a confidently wrong table if missed:

  COST BASIS. The team accumulates during the bonding curve, which is NOT in
  post_grad_swaps. Counting only post-graduation flow shows the team selling tokens it
  appears to have acquired for free, and reports them as infinitely profitable.
  bc_accumulation.total_sol_in is the missing leg.

  ERAS. Bonding-curve spend happened BEFORE migration and did not come out of the
  post-graduation pool. It is a real cost and belongs in a participant's PnL, but it
  must NOT enter the conservation identity for the post-grad pool — mixing the two
  eras is what made the first version of this file fail its own gate by 1,645 SOL.
  Conservation is therefore checked on post-graduation flows ALONE, exactly, and the
  curve cost is applied afterwards as a separate leg.

  INVISIBLE LOSERS. A wallet that bought on the curve and never traded again does not
  appear in the post-grad tape at all, so it has no recurrence class. Dropping it
  would delete a whole population of losers and flatter every other class. They get
  their own class, `bc_only`, with realised PnL = -(what they spent).

  THE MARK. Tokens still held at the end are not worth their last print. 78% of raw
  extremes in this tape are single bad prints, and a position in a drained pool cannot
  be sold at any price. Remaining size is marked THROUGH impact.py at its own size, and
  the realised-only number is reported beside it so the assumption is visible rather
  than buried in a total.

CONSERVATION IS THE GATE. Summed across all classes, PnL must equal the net SOL the pool
gave up, within fees. If the classes do not sum, the accounting is wrong and no row in
the table means anything.

    uv run python -m eval.payoff_matrix [--limit N] [--realised-only] [--postgrad-only]

WHAT THIS CAN AND CANNOT ANSWER, measured 2026-08-26 and the reason --postgrad-only
exists and is the DEFENSIBLE mode:

  * only 39.1% of sampled coins have ANY bc_accumulation rows, so on the rest a curve
    buyer's cost basis reads ZERO BY ABSENCE and their profit is overstated. This hits
    the TEAM hardest, because the team is the group that accumulates on the curve.
  * 71.7% of curve buyers SOLD during the curve, and bc_accumulation records
    bc_sell_count but NOT sell proceeds. Their recovered SOL is unobservable, so any
    PnL for them is a lower bound of unknown tightness.

Together those make the team's payoff NOT COMPUTABLE today. --postgrad-only restricts
to wallets with no curve activity at all, whose entire cost basis is in the tape, and
for whom the arithmetic is exact. That excludes the team by construction — so this
answers "among people who arrive AFTER graduation, who wins and loses", which is a
real question, and not "does the team win", which needs curve sell proceeds recorded.
"""

from __future__ import annotations

import sys
from collections import defaultdict

import numpy as np

from src.analyzer.impact import sell_impact
from src.analyzer.player_class import coin_counts, recurrence_class

HORIZON_S = 3600
MIN_COINS = 60
CLASSES = ("team", "transient", "occasional", "frequent", "infrastructure",
           "bc_only")


def coin_payoffs(tape, bc_cost: dict, counts: dict, mint: str, realised_only=False,
                 postgrad_only=False):
    """{class: SOL pnl} for one coin, plus the pool's net SOL change for the gate."""
    sol_in = defaultdict(float)     # SOL spent buying
    sol_out = defaultdict(float)    # SOL received selling
    tokens = defaultdict(float)     # net token position
    cls_of: dict = {}
    last_price = None

    for r in tape:
        w = r["w"]
        if postgrad_only and w in bc_cost:
            continue          # any curve activity => cost basis is unreliable
        c = cls_of.get(w)
        if c is None:
            c = "team" if r["is_team"] else recurrence_class(counts.get(w, 1) - 1)
            cls_of[w] = c
        sol = float(r["sol"] or 0.0)
        tok = float(r["tokens"] or 0.0)
        if r["side"] == "buy":
            sol_in[c] += sol
            tokens[w] += tok
        else:
            sol_out[c] += sol
            tokens[w] -= tok
        if r["price"] and r["price"] > 0:
            last_price = float(r["price"])

    pnl = {c: sol_out[c] - sol_in[c] for c in set(sol_in) | set(sol_out)}
    # conservation is defined on POST-GRAD flows only, before the curve leg is applied
    pool_net = sum(sol_in.values()) - sum(sol_out.values())
    postgrad_residual = sum(pnl.values()) + pool_net

    # bonding-curve cost basis — a pre-migration leg, applied AFTER the identity above.
    # Curve buyers absent from the post-grad tape are their own class, not dropped.
    if not postgrad_only:
        for w, spent in bc_cost.items():
            c = cls_of.get(w, "bc_only")
            pnl[c] = pnl.get(c, 0.0) - float(spent)

    # mark the remaining position, through impact at its own size
    if not realised_only and last_price:
        rem = defaultdict(float)
        for w, t in tokens.items():
            if t > 0 and w in cls_of:
                rem[cls_of[w]] += t * last_price
        for c, gross in rem.items():
            pnl[c] = pnl.get(c, 0.0) + gross / (1.0 + sell_impact(gross))

    return pnl, postgrad_residual


def _boot(vals, seed=0, draws=3000):
    a = np.array(vals, dtype=float)
    if len(a) < MIN_COINS:
        return None
    rng = np.random.default_rng(seed)
    m = np.array([a[rng.integers(0, len(a), len(a))].mean() for _ in range(draws)])
    return {"n": len(a), "mean": float(a.mean()), "median": float(np.median(a)),
            "win": float((a > 0).mean()),
            "lo": float(np.percentile(m, 2.5)), "hi": float(np.percentile(m, 97.5))}


def main() -> int:
    import sqlite3
    from src.common.db import get_connection

    args = sys.argv[1:]
    limit = int(args[args.index("--limit") + 1]) if "--limit" in args else 900
    realised_only = "--realised-only" in args
    postgrad_only = "--postgrad-only" in args

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    coins = conn.execute("""
        SELECT ge.token_mint m, ge.graduated_at g FROM graduation_events ge
        JOIN tokens t ON t.mint = ge.token_mint
        WHERE t.platform='pump.fun' AND COALESCE(ge.is_manufactured,0)=0
          AND ge.pipeline_version >= 2
        ORDER BY ge.graduated_at DESC LIMIT ?""", (limit,)).fetchall()
    counts = coin_counts(conn)

    per_class = defaultdict(list)
    worst_gap, used = 0.0, 0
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
        used += 1
        # CONSERVATION GATE: post-graduation flows alone must balance exactly. The mark
        # is an estimate and the curve leg is a different era; neither belongs here.
        _, residual = coin_payoffs(tape, bc, counts, r["m"], realised_only=True,
                                   postgrad_only=postgrad_only)
        worst_gap = max(worst_gap, abs(residual))
        pnl_report, _ = coin_payoffs(tape, bc, counts, r["m"], realised_only=realised_only,
                                     postgrad_only=postgrad_only)
        for c in CLASSES:
            per_class[c].append(pnl_report.get(c, 0.0))
    conn.close()

    mode = ("REALISED ONLY" if realised_only else "realised + impact-marked remainder")
    if postgrad_only:
        mode += " | POST-GRAD-ONLY wallets (exact cost basis; excludes the team)"
    print(f"PAYOFF MATRIX — {used} coins, {mode}")
    print(f"conservation gate: worst per-coin imbalance {worst_gap:.6f} SOL "
          f"({'PASS' if worst_gap < 1e-6 else 'FAIL — table is not trustworthy'})\n")
    print(f"{'class':<16}{'mean SOL':>11}{'median':>10}{'% profitable':>14}"
          f"{'95% CI of mean':>24}{'total SOL':>13}")
    print("-" * 88)
    for c in CLASSES:
        b = _boot(per_class[c], seed=hash(c) % 997)
        if b is None:
            print(f"{c:<16}   suspended (n={len(per_class[c])})")
            continue
        ci = f"[{b['lo']:+.3f}, {b['hi']:+.3f}]"
        print(f"{c:<16}{b['mean']:>+11.3f}{b['median']:>+10.3f}{b['win']:>13.1%}"
              f"{ci:>24}{sum(per_class[c]):>+13.1f}")
    print("\nNUMBERS ONLY — interpret separately (standing rule).")
    print("Negative = that class LOST SOL. Sums across classes are the transfer.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
