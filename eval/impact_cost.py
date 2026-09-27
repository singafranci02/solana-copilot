"""What the follow-return numbers become once your OWN order is priced in.

Every follow-return figure in this project — 0.948x (#19), the +0.0454 recurring-vs
-one-off gap, 1.0032 top-quartile — was produced by filling at the MEDIAN of a print
window. A median print is a MID: it pays no spread and, more importantly, no impact.
Since all of those numbers sit within a few points of 1.000, an unmodelled cost of a
few points is not a rounding detail, it is the whole question.

src/analyzer/impact.py supplies the measured curve. This sweeps position size through
it and asks two SEPARATE questions, because they have different answers:

  LEVEL — what does the mean round trip become?  (a cost applies to every arm)
  GAP   — does the recurring-vs-one-off difference survive?  (a cost that applies
          equally to both arms largely CANCELS in a difference, so the gap is not
          automatically killed by the level moving; it has to be measured)

The gap is where the take-profit non-linearity bites: raising the TP trigger by your
own exit impact changes WHICH trades fill at +20%, and the two arms do not have the
same TP-fill rate. That is why this cannot be done with a pencil.

Bootstrapped BY WALLET — trades within a wallet are correlated, and resampling trades
would shrink the interval and manufacture significance (the #19 discipline).

CAVEAT, stated because it limits what may be claimed: "recurring" is defined over the
whole sample, so this reproduces the ORIGINAL descriptive comparison rather than a
point-in-time tradable rule. It answers "was the published gap an artifact of mid
fills", not "can you trade it".

    uv run python -m eval.impact_cost [--sizes 0,0.5,1,2]
"""

from __future__ import annotations

import sys
from collections import defaultdict

import numpy as np

from src.analyzer.follow_return import fetch_tape, returns_from_rows
from src.analyzer.impact import extrapolated
from eval._common import MAX_ANCHOR_LAG_S

DEFAULT_SIZES = (0.0, 0.25, 0.5, 1.0, 2.0, 5.0)
BOOTSTRAP_DRAWS = 3000
MIN_ROWS = 500          # the standing n-gate: below this, report suspended


def collect(conn, sizes):
    coins = conn.execute(
        """SELECT ct.token_mint AS mint
           FROM coin_trajectory ct
           JOIN graduation_events ge USING(token_mint)
           JOIN tokens t ON t.mint = ct.token_mint
           WHERE t.platform = 'pump.fun'
             AND COALESCE(ge.is_manufactured, 0) = 0
             AND ge.pipeline_version >= 2
             AND ct.n_price_points >= 30
             -- the anchor gate. A fill priced off a tape that opened late is
             -- measured from the wrong zero; #19's population was anchor-gated
             -- and omitting it here inflated the size-0 mean from ~0.96 to 1.01.
             AND (SELECT MIN(p.ts) FROM post_grad_swaps p
                  WHERE p.token_mint = ge.token_mint)
                 BETWEEN ge.graduated_at AND ge.graduated_at + ?
           ORDER BY ge.graduated_at""", (MAX_ANCHOR_LAG_S,)).fetchall()

    per_size = {s: [] for s in sizes}       # [(wallet, mult)]
    coins_per_wallet = defaultdict(set)
    for r in coins:
        rows = fetch_tape(conn, r["mint"])
        if len(rows) < 30:
            continue
        for s in sizes:
            for w, _ts, m in returns_from_rows(rows, s):
                per_size[s].append((w, m))
                if s == sizes[0]:
                    coins_per_wallet[w].add(r["mint"])
    recurring = {w for w, c in coins_per_wallet.items() if len(c) > 1}
    return per_size, recurring, len(coins)


def _boot_mean(pairs, seed, draws=BOOTSTRAP_DRAWS):
    by_w = defaultdict(list)
    for w, m in pairs:
        by_w[w].append(m)
    keys = list(by_w)
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(draws):
        pick = rng.choice(len(keys), len(keys), replace=True)
        pool = [x for i in pick for x in by_w[keys[i]]]
        if pool:
            out.append(float(np.mean(pool)))
    return np.array(out), len(keys)


def _boot_gap(rec, one, seed, draws=BOOTSTRAP_DRAWS):
    a, _ = _boot_mean(rec, seed, draws)
    b, _ = _boot_mean(one, seed + 1, draws)
    n = min(len(a), len(b))
    return a[:n] - b[:n]


def main() -> int:
    from src.common.db import get_connection

    args = sys.argv[1:]
    sizes = DEFAULT_SIZES
    if "--sizes" in args:
        sizes = tuple(float(x) for x in args[args.index("--sizes") + 1].split(","))

    conn = get_connection()
    per_size, recurring, n_coins = collect(conn, sizes)
    conn.close()

    print(f"coins={n_coins}  recurring wallets={len(recurring)}\n")
    print("LEVEL — mean realised round trip, by position size")
    print(f"{'size':>7} {'trades':>7} {'wallets':>8} {'mean':>8} {'95% CI':>18} {'P(<=1)':>8}")
    print("-" * 62)
    for s in sizes:
        pairs = per_size[s]
        if len(pairs) < MIN_ROWS:
            print(f"{s:>7} {len(pairs):>7}   suspended (under {MIN_ROWS} rows)")
            continue
        a, nw = _boot_mean(pairs, seed=int(s * 100))
        mean = float(np.mean([m for _w, m in pairs]))
        flag = " *extrapolated" if extrapolated(s) else ""
        print(f"{s:>7} {len(pairs):>7} {nw:>8} {mean:>8.4f} "
              f"{f'[{np.percentile(a,2.5):.4f}, {np.percentile(a,97.5):.4f}]':>18} "
              f"{float((a <= 1.0).mean()):>7.1%}{flag}")

    print("\nGAP — recurring wallets minus one-off wallets, same size")
    print(f"{'size':>7} {'recurring':>10} {'one-off':>9} {'gap':>9} {'95% CI':>20} {'P(gap<=0)':>10}")
    print("-" * 70)
    for s in sizes:
        rec = [(w, m) for w, m in per_size[s] if w in recurring]
        one = [(w, m) for w, m in per_size[s] if w not in recurring]
        if len(rec) < MIN_ROWS or len(one) < MIN_ROWS:
            print(f"{s:>7}   suspended (rec={len(rec)} one={len(one)}, gate {MIN_ROWS})")
            continue
        g = _boot_gap(rec, one, seed=int(s * 100) + 7)
        mr = float(np.mean([m for _w, m in rec]))
        mo = float(np.mean([m for _w, m in one]))
        print(f"{s:>7} {mr:>10.4f} {mo:>9.4f} {mr - mo:>+9.4f} "
              f"{f'[{np.percentile(g,2.5):+.4f}, {np.percentile(g,97.5):+.4f}]':>20} "
              f"{float((g <= 0).mean()):>9.1%}")

    print("\n1.000 = breakeven. Fees (1.5%) are in every cell; impact is the swept term.")
    print("Published no-impact baselines: 0.948x mean (#19), gap +0.0454 (follow_return).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
