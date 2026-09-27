# H4 — Do costly signals predict strategy where cheap talk failed?

**Status:** OPEN, but **substantially overlaps `docs/V5_DESIGN.md`** — its queued
"forgone-exit-value-to-date" is the same Crawford-Sobel idea, already grounded and
already in the increment queue. What is NOT duplicated: V5_DESIGN aims it at the exit
HAZARD, this doc aims it at the team's own revealed target (a strategy outcome). Keep
only that difference; do not re-propose the feature itself.

**Depends on:** `revealed_target_multiple` (stored).

## Hypothesis

#7 found that "is it a real project (website/X)?" predicts nothing and is slightly
*inverted*. Game theory explains why, and the explanation is not "the feature was bad":
a website is **cheap talk**. It costs nothing, so in equilibrium it carries no
information — anyone can send it, including the teams most intent on dumping. The
inversion is what you would expect if effort at faking legitimacy correlates with
intent to exploit it.

Signalling theory says only **costly** signals separate types. So the question #7 did
not ask: does an action that costs the team something predict the team's own subsequent
behaviour?

Candidate costly signals, all observable pre-decision:
- team **buying** post-graduation (capital at risk, and priced through `impact.py` we
  now know what that buy actually cost them)
- holding through a measurable drawdown (opportunity cost — they could have exited higher)
- team supply *not* front-loaded on the curve (`bc_accumulation.accumulation_style`)

## Why this is not #14

#14 tested team rebuy against **forward price** and found it predicts the tail while
degrading the body — a failed *entry* signal. This tests it against the **team's own
revealed target**: a strategy outcome, not a payoff. That question has never been asked,
and a positive result here would be a detection/product claim, never an entry rule.

## Test

- **Predictor:** costly-signal features observable strictly before the team's first sell.
- **Outcome:** `revealed_target_multiple`, and secondarily whether the team's exit is
  above the coin's opening anchor at all.
- **Population:** classic, organic (manufactured excluded — a puppet show cannot signal),
  observed team exit.
- **Method:** out-of-time, grouped by coin, lift over base rate.

## The trap to avoid

**Attainability (#20).** A team that never buys post-graduation cannot emit the "team
buys" signal, and a team that exits in 29s has no drawdown to hold through. If the
signal is only *available* to teams that were already going to run the coin, the feature
predicts its own precondition and will look brilliant. Check the label is attainable for
every row before believing any result here — this hypothesis is unusually exposed to
that failure.

## Kill condition

No lift over base rate on revealed target, **or** the effect disappears once
attainability is controlled. Either goes to `NEGATIVE_RESULTS.md`.

## n-gate

500 coins with an observed team exit and the signal attainable.
