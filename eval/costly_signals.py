"""Cheap talk vs costly signals, against TEAM STRATEGY — not against price.

#7 found that "is it a real project (website/X)?" predicts nothing and leans slightly
INVERTED. Signalling theory says why, and the explanation is not "the feature was bad":
a website is CHEAP TALK. It costs nothing, so in equilibrium anyone can send it,
including the teams most intent on dumping. Crawford-Sobel (1982), already cited in
docs/V5_DESIGN.md's behavioural grounding.

Only COSTLY signals separate types. Among what is already collected, exactly one is
costly: `website_domain_age_days`. You cannot fake a three-year-old domain — it had to
be bought and held before the coin existed. Presence of a website or a Twitter handle
costs minutes.

THE DISCRIMINATING PREDICTION, registered here before the numbers exist:

    cheap talk (has_website, has_twitter)  -> NOTHING       (#7 already says so)
    costly signal (domain age)             -> separates     (if the mechanism is real)

If PRESENCE works and AGE does not, the mechanism is wrong and any result here is noise.
That is the point of predicting both directions rather than hunting for whichever
variable correlates.

DEPENDENT VARIABLE IS STRATEGY, NOT PRICE. `revealed_target_multiple` — the highest
sustained multiple the team allowed before its first sell. #2 and #7 both tested social
against OUTCOMES (pump, survival, peak). Testing it against the team's own choice is a
different question; if this drifts back toward predicting price it has collapsed into
#1/#2 and stops.

    uv run python -m eval.costly_signals
"""

from __future__ import annotations

import sys

import numpy as np

MIN_PER_ARM = 60
BOOTSTRAP = 3000


def _boot_gap(a, b, seed=0):
    a, b = np.array(a, float), np.array(b, float)
    if len(a) < MIN_PER_ARM or len(b) < MIN_PER_ARM:
        return None
    rng = np.random.default_rng(seed)
    d = np.array([a[rng.integers(0, len(a), len(a))].mean()
                  - b[rng.integers(0, len(b), len(b))].mean() for _ in range(BOOTSTRAP)])
    return {"na": len(a), "nb": len(b), "ma": a.mean(), "mb": b.mean(),
            "gap": a.mean() - b.mean(),
            "lo": np.percentile(d, 2.5), "hi": np.percentile(d, 97.5),
            "p_null": float(min((d <= 0).mean(), (d >= 0).mean()) * 2)}


def main() -> int:
    import sqlite3
    from src.common.db import get_connection

    conn = get_connection(); conn.row_factory = sqlite3.Row
    rows = conn.execute("""
        SELECT ct.revealed_target_multiple rt, gs.has_website hw, gs.has_twitter tw,
               gs.website_live live, gs.website_domain_age_days age
        FROM coin_trajectory ct
        JOIN graduation_social gs USING(token_mint)
        JOIN graduation_events ge USING(token_mint)
        JOIN tokens t ON t.mint = ct.token_mint
        WHERE t.platform='pump.fun' AND COALESCE(ge.is_manufactured,0)=0
          AND ct.revealed_target_multiple IS NOT NULL
          AND ct.n_price_points >= 30""").fetchall()
    conn.close()
    print(f"classic organic coins with a revealed target AND social capture: {len(rows)}\n")

    def arms(pred):
        yes = [r["rt"] for r in rows if pred(r) is True]
        no = [r["rt"] for r in rows if pred(r) is False]
        return yes, no

    tests = [
        ("CHEAP  has_website",      lambda r: bool(r["hw"]) if r["hw"] is not None else None),
        ("CHEAP  has_twitter",      lambda r: bool(r["tw"]) if r["tw"] is not None else None),
        ("SEMI   website_live",     lambda r: bool(r["live"]) if r["live"] is not None else None),
    ]
    ages = [r["age"] for r in rows if r["age"] is not None]
    if len(ages) >= 2 * MIN_PER_ARM:
        med = float(np.median(ages))
        tests.append((f"COSTLY domain_age > {med:.0f}d",
                      lambda r, m=med: (r["age"] > m) if r["age"] is not None else None))
    else:
        print(f"COSTLY domain_age: only {len(ages)} coins carry it — SUSPENDED "
              f"(needs {2*MIN_PER_ARM})\n")

    print(f"{'signal':<28}{'mean RT yes':>13}{'mean RT no':>12}{'gap':>9}"
          f"{'95% CI of gap':>22}{'P(null)':>9}")
    print("-" * 93)
    for name, pred in tests:
        yes, no = arms(pred)
        b = _boot_gap(yes, no, seed=hash(name) % 997)
        if b is None:
            print(f"{name:<28}  suspended (n={len(yes)}/{len(no)}, gate {MIN_PER_ARM}/arm)")
            continue
        ci = f"[{b['lo']:+.3f}, {b['hi']:+.3f}]"
        print(f"{name:<28}{b['ma']:>13.3f}{b['mb']:>12.3f}{b['gap']:>+9.3f}{ci:>22}"
              f"{b['p_null']:>9.1%}")
    print("\nRT = revealed target: the multiple the team ALLOWED before selling.")
    print("NUMBERS ONLY — interpret separately (standing rule).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
