"""Is the team label diluting the exit signal? A test that can disagree with it.

THE PROBLEM THIS EXISTS FOR. CLAUDE.md's "26.7% insider precision" was ground-truthed
against FAST SELLING — the exact quantity time_to_team_exit_s is used to measure. A
behavioural label tested against behaviour agrees with itself by construction, so it
cannot detect its own contamination. Meanwhile 78.7% of members are admitted on
"bought during the curve and still holds", which every patient early buyer satisfies.

TWO ARMS.

  PRIMARY, and non-circular by construction. Wallets funded by the SAME TRANSACTION as
  another trader on the same coin are provably one entity — a positive set defined with
  ZERO behavioural input. Ask what the gate does with them (recall), and how they behave.
  This arm can disagree with the label; the old validation could not.

  SECONDARY, which decides whether to act. Does first-sell timing differ by evidence
  tier? If A_PROVEN sells materially faster than C_BEHAVIOURAL, the label is mixing
  insiders with patient retail and the exit signal is being blunted. If the tiers are
  indistinguishable, the cheap behavioural criterion is VINDICATED and this line closes.

Coverage is reported beside precision, because it is the real cost: a sharper label
speaks about fewer coins, and that trade-off has to be visible in the same table.

    uv run python -m eval.team_label_quality
"""

from __future__ import annotations

import sys
from collections import defaultdict

import numpy as np

from src.analyzer.team_evidence import TIERS

MIN_COINS = 60
BOOTSTRAP = 3000


def _boot_median(v, seed=0):
    a = np.array([x for x in v if x is not None], dtype=float)
    if len(a) < MIN_COINS:
        return None
    rng = np.random.default_rng(seed)
    m = np.array([np.median(a[rng.integers(0, len(a), len(a))]) for _ in range(BOOTSTRAP)])
    return {"n": len(a), "median": float(np.median(a)),
            "lo": float(np.percentile(m, 2.5)), "hi": float(np.percentile(m, 97.5))}


def main() -> int:
    import sqlite3
    from src.common.db import get_connection

    conn = get_connection(); conn.row_factory = sqlite3.Row

    # ── first sell offset per (coin, wallet) on the research population ──────────
    print("loading first-sell offsets ...")
    first_sell = {}
    for r in conn.execute("""
        SELECT p.token_mint m, p.wallet_address w, MIN(p.ts) - ge.graduated_at off
        FROM post_grad_swaps p
        JOIN graduation_events ge USING(token_mint)
        JOIN tokens t ON t.mint = p.token_mint
        WHERE p.side='sell' AND t.platform='pump.fun'
          AND COALESCE(ge.is_manufactured,0)=0
        GROUP BY p.token_mint, p.wallet_address"""):
        if r["off"] is not None and r["off"] >= 0:
            first_sell[(r["m"], r["w"])] = float(r["off"])
    print(f"  {len(first_sell):,} (coin, wallet) sell records\n")

    # ── SECONDARY: first-sell timing by tier, one value per coin per tier ────────
    per_tier = defaultdict(lambda: defaultdict(list))
    for r in conn.execute("""
        SELECT tm.token_mint m, tm.wallet w, tm.evidence_tier tier
        FROM team_members tm JOIN graduation_events ge USING(token_mint)
        JOIN tokens t ON t.mint = tm.token_mint
        WHERE tm.is_member=1 AND tm.evidence_tier IS NOT NULL
          AND t.platform='pump.fun' AND COALESCE(ge.is_manufactured,0)=0"""):
        off = first_sell.get((r["m"], r["w"]))
        if off is not None:
            per_tier[r["tier"]][r["m"]].append(off)

    print("SECONDARY — earliest sell by a member of each tier (per coin)")
    print(f"{'tier':<18}{'coins':>8}{'median first sell':>20}{'95% CI':>26}")
    print("-" * 74)
    for t in TIERS:
        coins = per_tier.get(t, {})
        b = _boot_median([min(v) for v in coins.values()], seed=hash(t) % 997)
        if b is None:
            print(f"{t:<18}{len(coins):>8}   suspended (gate {MIN_COINS} coins)")
            continue
        print(f"{t:<18}{b['n']:>8}{b['median']:>18.0f}s"
              f"{f'[{b['lo']:.0f}s, {b['hi']:.0f}s]':>26}")

    # ── PRIMARY: the independent positive set ───────────────────────────────────
    print("\nPRIMARY — wallets funded in the SAME TRANSACTION as another trader on the")
    print("same coin. Provable common control, defined without reference to behaviour.")
    tx_of = {}
    for r in conn.execute("""SELECT wallet, tx_signature tx FROM wallet_funding
                             WHERE hop=1 AND tx_signature IS NOT NULL
                               AND funder IS NOT NULL AND funder != 'cex'"""):
        tx_of[r["wallet"]] = r["tx"]

    members = set()
    for r in conn.execute("""SELECT token_mint m, wallet w FROM team_members
                             WHERE is_member=1"""):
        members.add((r["m"], r["w"]))

    traders = defaultdict(set)
    for (m, w) in first_sell:
        traders[m].add(w)

    proven, caught, proven_offs = 0, 0, []
    for m, ws in traders.items():
        groups = defaultdict(set)
        for w in ws:
            if w in tx_of:
                groups[tx_of[w]].add(w)
        for _tx, g in groups.items():
            if len(g) < 2:
                continue
            for w in g:
                proven += 1
                if (m, w) in members:
                    caught += 1
                off = first_sell.get((m, w))
                if off is not None:
                    proven_offs.append(off)
    conn.close()

    print(f"  provably co-controlled trader-slots found : {proven:,}")
    if proven:
        print(f"  of those, currently labelled team        : {caught:,}  "
              f"({caught/proven:.1%})   <- RECALL of the gate")
    b = _boot_median(proven_offs, seed=7)
    if b:
        print(f"  their median first sell                  : {b['median']:.0f}s "
              f"[{b['lo']:.0f}s, {b['hi']:.0f}s]  n={b['n']:,}")
    else:
        print(f"  their first-sell timing: suspended (n={len(proven_offs)})")
    print("\nNUMBERS ONLY — interpret separately (standing rule).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
