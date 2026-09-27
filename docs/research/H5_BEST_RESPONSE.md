# H5 — Do players best-respond to each other? **REOPENED, 2026-08-25**

> **This doc's original conclusion was withdrawn the same day.** It read "CLOSED — no"
> on the strength of #26, whose nulls turned out to be an artifact of pooling 96.87% of
> trades into one residual "crowd". Re-partitioned by recurrence, retail responds
> POSITIVELY (+0.076) and infrastructure NEGATIVELY (-0.029), both CIs excluding zero —
> they had been cancelling. See #27.
>
> The question is **undecided**, not answered either way. B1 ~= B2 within every class,
> which is the signature of a common time-varying driver rather than players reading
> each other. Deciding it needs a design that can separate the two.

## What was asked

A game's defining property is that players condition on each other. The v5 hazard model
carries the team→coin direction (`b_team_exited` in Model B). The crowd→team direction
had never been measured. Without it there is no feedback loop, and a one-sided decision
problem is not a game however it is described.

## What was built

`src/analyzer/strategy_panel.py` — per coin, per `GRID_EDGES` interval, per player class
(team / sniper / smart_money / crowd), the actions taken and the state before. Reconciles
exactly to the raw tape. `eval/best_response.py` runs B1–B4.

## What came back

- **B1 (team ← crowd, Kyle camouflage): null**, +0.021 [−0.005, +0.043]
- **B2 (crowd ← team): non-null, negative, negligible**, −0.035 [−0.069, −0.004]
- **B3 (team ← depth): dissolved under a crowd placebo** — +0.197 team vs +0.171 crowd
- **B4: the crowd reacts marginally more than the team**, both effects ≈0.02–0.04

## Why — and this is the part worth keeping

**Median team exit is 48s; 42.7% of exits land inside the first 30s interval.** There is
no prior interval for them to have responded to. Interaction is undefined by construction
for nearly half the population.

This is a **race with a pre-committed strategy**, not an interactive game. The team chose
before graduation.

## Consequence for the track

Game theory earns its place here as a **commitment** frame, not an interaction frame. The
estimable object is the parameters of an ex-ante commitment — which is what
`revealed_target_multiple` and the v5 hazard model already estimate. H1/H2/H4 remain open
because they ask about the commitment, not about interaction.

**Reopening condition:** show the median team exit has moved materially later than 48s.
Until then a multi-agent interaction model has nothing to fit.
