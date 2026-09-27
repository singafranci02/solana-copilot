"""Measured price impact for a PumpSwap position — the cost that was never modelled.

follow_return.py fills at the MEDIAN of a print window. That is a mid price: it pays
neither the spread nor your own impact, so every follow-return number in the project
(0.948x in #19, the +0.0454 recurring gap, 1.0032 top-quartile) is a NO-IMPACT number.
Given those cluster within a few points of breakeven, the omission is not cosmetic.

MEASURED, not assumed. On 545 classic non-manufactured coins / ~300k trades in the
first 30 min, comparing the median of the 5 prints BEFORE a trade to the 5 AFTER
(straddling the trade cancels own-impact and recovers only the ~1.3% spread, which
is why the first pass looked flat in size):

    size      buy impact          sell impact
    0.04 SOL  +0.14%              -0.40%
    0.35 SOL  +0.72%              -1.06%
    0.69 SOL  +1.15%              -1.50%
    1.31 SOL  +2.03%              -2.27%
    2.66 SOL  +2.80%              -3.30%

Power-law fits, R^2 = 0.979 (buy) and 0.986 (sell). Impact is SUB-linear in size and
sells cost more than buys at every size — a one-sided, sell-dominated tape.

Execution price on a constant-product AMM is the geometric mean of the pre- and
post-trade spot, so a trade pays sqrt(1+impact), not the full impact.

THREE CAVEATS, all of which push the true cost UP, never down:
  - measured on trades that DID happen, at sizes traders chose for the liquidity
    present. Your order is additional flow on top, so this is a LOWER BOUND.
  - fitted on 0-5 SOL only. The >=10 SOL bucket reads ~0.00% because 70% of it is
    five coins doing balanced high-frequency round-trips; it is not a market fact.
    Sizes above 5 SOL extrapolate and are flagged by `extrapolated`.
  - impact decays, but over a 10-min hold the entry push is long gone by the exit,
    so a round trip pays BOTH legs. It is never refunded.

This is a cost model, not a signal. It cannot make anything profitable.
"""

from __future__ import annotations

# fitted on the 0-5 SOL range; see module docstring for the measurement
BUY_A, BUY_B = 0.01552, 0.693
SELL_A, SELL_B = 0.01905, 0.477
FIT_MAX_SOL = 5.0


def buy_impact(size_sol: float) -> float:
    """Fractional permanent price move caused by buying `size_sol`."""
    return BUY_A * max(size_sol, 0.0) ** BUY_B if size_sol > 0 else 0.0


def sell_impact(size_sol: float) -> float:
    return SELL_A * max(size_sol, 0.0) ** SELL_B if size_sol > 0 else 0.0


def round_trip_factor(size_sol: float) -> float:
    """Multiplicative penalty on a realised multiple for a round trip of this size.

    Entry fills at sqrt(1+buy_impact) above the mid, exit at sqrt(1+sell_impact)
    below it, so the multiple is scaled by 1/sqrt((1+bi)(1+si)). Returns 1.0 for
    size 0 — i.e. the existing no-impact behaviour is the size-0 special case.
    """
    if size_sol <= 0:
        return 1.0
    bi, si = buy_impact(size_sol), sell_impact(size_sol)
    return 1.0 / ((1.0 + bi) * (1.0 + si)) ** 0.5


def extrapolated(size_sol: float) -> bool:
    """True when the size is outside the range the curve was fitted on."""
    return size_sol > FIT_MAX_SOL
