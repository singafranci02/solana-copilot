# The game, as the tape actually shows it

Not a hypothesis — the shared vocabulary the other docs assume. Everything here is
already measured; nothing is proposed.

## Players

| player | observable via | acts on |
|---|---|---|
| **team coalition** | `team_clusters`, `team_members` (gated), `team_member_behavior` | accumulate on curve, hold, sell, re-buy |
| **other teams** | `wallet_graph`, `funder_reputation` | buy/sell others' coins |
| **the crowd** | `post_grad_swaps` (non-team ≈ 95% of 15.5M rows) | buy, sell, exit |
| **snipers / MEV** | `is_sniper`, same-slot edges | the T+0 race |

## Action space and information

The team's action set at each moment is {hold, sell fraction f, buy}. What we record
is the action **taken**; the action **available** — how much could have been extracted
given depth — is not yet recorded. That gap is `H3_EXTRACTABLE_VALUE.md`.

Information is asymmetric in one specific, important way: the team knows its own
intent; nobody else does. Everything the crowd can know is on-chain and therefore also
known to us. There is no hidden-information advantage available to an observer that
the team does not also have — which is why detection, not prediction, is where the
value has consistently landed.

## The equilibrium, as measured

**The team's dominant strategy is immediate defection.**
- 96.9% rug rate; median first sell **29s**; median gated team exit **2.4 min**
- revealed target below 1.2× for **59.8%** of organic classic coins (median 1.11×)
- the team leads the collapse **80%** of the time

**The game is repeated for the team and one-shot for each buyer.** This asymmetry is
the single most important structural fact, and it is measured, not assumed:
- wallet PAIRS recur: 906 of 5,030 funder pairs span more than one coin, one spans 26;
  a same-slot pair spans 56 (#24)
- funders recur, with `funder_reputation.graduated_mints` recording the history
- each retail buyer, by contrast, meets that coin once

Standard theory says repetition should sustain cooperation. **It barely does:**
- teams that HELD last time hold again 14.7% vs 8.7% for teams that dumped — real,
  wallet-level z≈7.6, and still means proven holders dump their next coin **85%** of
  the time (#11)

That is the central puzzle worth explaining: repetition is present, reputation is
measurable and persistent, and defection remains overwhelmingly dominant. Either the
discount rate is extreme (the next launch is worth more than this coin's reputation),
or reputation carries no cost because buyers cannot or do not condition on it.

**The crowd, not the team, produces the upside.** 43% of coins sustain a 2× at some
point, but ~80% of those do it through or after the team's selling (TEAM_INTENT.md).
The team is not the source of the move it is selling into.

**Payoffs are negative for everyone downstream.** Median −55% at 30 min from a T+10s
entry, with no holding period showing a positive median (#15). Following the team's
own path returns 0.948× (#19), and once own-order impact is priced it is worse at every
size (#25). This is not a game an outside player wins by participating; it is one they
win by recognising and declining.

## What this frame explains that "predict the price" did not

Six falsified entry rules all asked where the price would go. The structure above says
the price is the *outcome of a strategy profile* where one player moves first, knows
their own intent, and defects almost always. Predicting the outcome requires predicting
the crowd's response to that defection — which #2 established is not predictable even
with a free, unfakeable measure of attention.

Predicting the **strategy** is a different and much less explored question, and it is
the only one this track pursues.
