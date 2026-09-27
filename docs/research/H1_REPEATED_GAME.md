# H1 — Does pipeline size discipline defection?

**Status:** OPEN. **Depends on:** `coin_trajectory.revealed_target_multiple` (stored).

**Overlap to respect:** `launches_24h` is ALREADY a Model A static in `eval/hazard.py`.
This hypothesis is only non-duplicative because it asks about the team's revealed target
(their chosen strategy), not the exit hazard. If it turns into "add launch count to the
model", it has collapsed into something already done.

## Hypothesis

The team plays a repeated game; each buyer plays once. If reputation has any value, it
is worth more to a funder with many launches still ahead of them. So a funder's
*position in their own launch sequence* should predict how much they allow before
selling.

**Both directions are plausible, which is what makes this a test rather than a
confirmation:**
- *Reputation-preserving:* more future launches → more restraint, because a burnt
  reputation costs future raises.
- *Industrialised:* more launches → less restraint, because the operation is a factory
  and reputation was never the asset — fresh wallets are cheaper than a good name.

#11 established that reputation is real but weak (14.7% vs 8.7%, and proven holders
still dump 85% of the time). It never asked whether the effect scales with how much
future the funder has left.

## Test

- **Unit:** one graduated coin with an observed team exit.
- **Predictor:** the funder's launch count *strictly before this coin* (from
  `funder_reputation.graduated_mints`, ordered by `graduation_events.graduated_at`),
  plus velocity via `team_memory.update_launch_velocity` (`launches_24h`, `launches_7d`).
- **Outcome:** `revealed_target_multiple`.
- **Population:** classic pump.fun, organic only (**manufactured excluded** — they are
  median exactly 1.00× and would manufacture a spurious effect wherever they cluster),
  observed team exit.
- **Method:** out-of-time, grouped by funder. Bootstrap **by funder**, never by coin —
  coins under one funder are correlated and resampling coins would manufacture
  significance (the #19 discipline).

## Point-in-time discipline

A funder's launch count must use only coins that graduated **before** the coin being
scored. Using their full history leaks the future into the predictor, and would be the
same error as #20 in a new costume.

## Kill condition

No monotone relationship between prior-launch count and revealed target, **or** an
effect no larger than #11's 14.7%-vs-8.7% baseline. Either result closes this and goes
to `NEGATIVE_RESULTS.md`.

## n-gate

500 coins with an observed team exit and ≥2 prior funder launches. Currently ~830
organic classic coins carry a revealed target at all, so the gate may not be clearable
until collection resumes — report **suspended** rather than a number if so.
