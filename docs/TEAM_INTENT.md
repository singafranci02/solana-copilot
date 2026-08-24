# What teams actually plan — the revealed-target distribution

*(classic pump.fun, observed team exit, gated membership; sustained prices only —
a level needs ≥3 prints to count. Point-in-time, leak-audited. See the correction
below for the two populations and why they differ.)*

The team's **revealed target** = the highest sustained multiple they allow before
their first sell. It answers "what did the team want to get it to?" with behavior,
not guesses:

> **CORRECTED 2026-08-24.** The figures below were measured on a population that
> INCLUDED manufactured graduations, which project policy excludes from every
> model/label population ("one entity's puppet show, not price discovery"). Measured
> separately, manufactured coins are near-total instant dumpers — n=514, median
> **exactly 1.00×**, 82.5% below 1.2× — because no market ever existed to have a target
> in. They were dragging the whole distribution down. The original population is also
> not reconstructible (n=1,801 matches no current filter combination; it predates the
> Mayhem purge, and CLAUDE.md requires pre-purge metrics be re-measured before quoting).
>
> `revealed_target_multiple` is now a stored, reproducible column on `coin_trajectory`
> rather than an ad-hoc computation. Both populations are shown so the correction is
> visible rather than silent.

| revealed target | ORIGINAL (incl. manufactured) | CORRECTED (organic classic only) |
|---|---|---|
| < 1.2× (instant dump) | 69% | **59.8%** |
| 1.2× – 2× (scalp the graduation pop) | 23% | 26.2% |
| ≥ 2× (actually run it) | 8.6% | **14.0%** |
| median | 1.07× | **1.11×** |
| n | 1,801 (not reconstructible) | 830 |

**What the correction changes:** "actually running it" is roughly **1-in-7, not
1-in-12** — the original understated it by about 40%. The qualitative read below still
holds (the modal team's plan is still the graduation moment itself), but the tail of
teams that genuinely run a coin is materially larger than recorded.

Read plainly: **the modal Pump.fun team's entire plan is the graduation moment
itself.** They accumulate on the curve, graduation provides the liquidity event, they
exit at par-and-change within minutes (median first sell 2.4 min, leading the collapse
80% of the time). "Running it up first" is a ~1-in-7 behavior (1-in-12 as originally measured), faintly predictable at
T+0 (ROC 0.668) but not tradeably so (NEGATIVE_RESULTS #9).

Implications:
- The **exit alarm and pre-warning are correctly aimed** — for two thirds of coins the
  team's decision precedes everything else that matters.
- The crowd, not the team, produces the upside: 43% of coins sustain a 2× at some
  point, but 80% of those do it through/after the team's selling.
- Any product claim should be about **when the team leaves**, never about where the
  coin can go. The first is measured and predictable; the second is not.
