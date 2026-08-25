# H3 — The payoff function, and what to collect next

**Status:** DESIGN, **partly superseded 2026-08-25.** Pool depth is now MEASURED, not
hypothetical — `strategy_panel.py` reconstructs it from the tape. Two consequences:
static exit overhang is likely dead (the denominator varies only 2x at migration, making
it ~a rescaling of team_supply_pct), while time-varying overhang is a real quantity
(46x dispersion by T+300s). See GAME_STRUCTURE.md for the table. Note also #26: team
selling vs depth dissolved under a crowd placebo, so a depth-based STRATEGY claim needs
more than a correlation.

## The gap

Game theory needs the **action space**, not just the action taken. We record what the
team did. We have never recorded what they *could* have done.

This matters because `revealed_target_multiple` currently scores two completely
different decisions identically. A team exiting at 1.07× into a deep pool with 40 SOL
of absorbable bid is behaving nothing like a team exiting at 1.07× into a pool that
could absorb 2 SOL — the first left money on the table, the second took everything
available. As a strategy measure, the raw multiple conflates *ambition* with
*opportunity*.

## What makes this newly possible

`src/analyzer/impact.py` (built 2026-08-24) is a measured impact curve —
`buy_impact`/`sell_impact` fitted at R²=0.979/0.986 over 545 coins. Given a position
size it returns the realistic execution penalty. That is exactly the function needed to
turn "the price was X" into "the team could have realised Y SOL".

## Proposed measure

    extractable_sol(t) = SOL realisable by liquidating the team's position at t,
                         priced through impact.sell_impact at their actual size

    take_fraction     = SOL actually realised / max extractable over the window

`take_fraction` is a far better strategy variable than a price multiple: it is bounded
[0,1], comparable across coins of wildly different liquidity, and it distinguishes
restraint from inability.

## Why this is a separate change from the stored revealed target

`compute_trajectory` receives only `(ts, price)`. Extractable value needs the team's
**position size** and pool **depth**, so it cannot live there. It belongs alongside
`follow_return.py` / `impact.py`, which already fetch the sized tape.

Sequencing note: `impact.py`'s own docstring records that its curve is a **lower
bound** (measured on trades that did happen, at sizes traders chose for the liquidity
present) and is fitted only to 5 SOL. A team liquidating a large position is outside
that range, so `extractable_sol` must flag extrapolation rather than silently
extending the fit.

## Collection gaps this frame exposes

Recorded here so they are not lost, in priority order:

1. **Point-in-time simultaneity.** Was this funder running other coins *at that moment*?
   `launches_24h`/`launches_7d` exist on `funder_reputation` but are updated in place —
   they are current values, not the value as of that graduation. A funder running three
   coins at once is playing a portfolio game, not a single-coin game, and we cannot
   currently tell. This is **non-recoverable** point-in-time state: capture it forward.
2. **Depth at decision time.** Pool SOL reserve at each team action. Reconstructible
   from the tape now, but cheaper to store.
3. **What was visible on-chain to the team.** Their information set — other teams'
   wallets active on the coin, crowd arrival rate — at the moment they chose to sell.

Item 1 is the one that cannot be recovered later, which per the CLAUDE.md guardrail
makes it the one to fix first when collection resumes.

## Kill condition

Not a hypothesis, so it has no kill condition — but it has a **failure mode to watch**:
if `take_fraction` turns out to be ≈1.0 for nearly every team, then teams always take
everything available, the measure carries no information, and this line closes.
