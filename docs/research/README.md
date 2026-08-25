# Research track — strategy, not price

## Why this exists

Every falsified attempt in `eval/NEGATIVE_RESULTS.md` predicted the **payoff**: where
the price would go. #1, #5, #6, #9, #14 and #15 are six independent versions of that
one question, and all six are closed. #15 explains them as a single phenomenon rather
than six coincidences — a median −55%/30min drift against a right tail that is
measured-unpredictable.

Game theory does not predict payoffs. It predicts **strategies and equilibria**. This
track asks the question the project has never systematically asked: *what will the
team DO?* — not *what will the price do?*

This is not a relabelling of a closed question, and the distinction is the whole
licence for the track. `docs/TEAM_INTENT.md` already reached it independently:

> Any product claim should be about **when the team leaves**, never about where the
> coin can go. The first is measured and predictable; the second is not.

## Scope — what the tape can and cannot see

Deliberately excluded, because the data cannot observe them:

| excluded | why |
|---|---|
| DAO voting games, quorum rules, power indices | no DAOs in this population |
| Shapley value, core, nucleolus, profit-splitting | off-chain splits never touch the tape |
| mechanism design / incentive-compatible sharing | pump.fun sets the mechanism; we observe it |
| alpha-group signal-leakage design | not the object of study |

In scope, because it is measurable: **repeated play, coalition defection ordering,
costly signalling, and the payoff function.**

## Division of labour — READ THIS BEFORE PROPOSING A FEATURE

**`docs/V5_DESIGN.md` is the authority on the model side, and it already contains the
game theory.** Its behavioural grounding cites Diamond-Dybvig (run logic), Morris-Shin
global games, Abreu-Brunnermeier (preemption/timing), Crawford-Sobel (why uncostly
holding is uninformative) and Kyle 1985 (informed sellers camouflaging in retail inflow
— that *is* `tv_net_flow_recent`). The v5 hazard model is already two-player: Model A is
the team's decision function, Model B is the coin's death hazard conditioned on the
team's action.

**This track is the DESCRIPTIVE complement, and it does not touch Model A.**

The reason is arithmetic, not taste. Model A trains fold-1 on ~92 coins / **~67 events**
against a hard budget of **≤16 estimated columns, currently 14** — two open slots,
admitted only through pre-registered walk-forward increment tests, under a **max-3-looks
counter**. A wide "game panel" bolted onto that model would destroy it. EPV binds the
*model*; it does not bind *description*, and best-response tests are pairwise.

So: if a hypothesis here produces something worth modelling, it goes into V5_DESIGN's
increment queue as a slot candidate — it does not get added to the model from here.

## Rules every hypothesis doc obeys

Modelled on `eval/preregistration.py`, which exists because "no significant difference"
is what small samples always say and is trivially reframed as permission.

1. **State the kill condition before looking.** A hypothesis without a result that
   would end it is not a hypothesis.
2. **n-gate.** No claim below 500 rows (120 for exit-alarm-shaped questions). Below
   that, report "suspended", not a number.
3. **Out-of-time only.** Train past, test future. Group by coin — a coin never appears
   on both sides.
4. **Lift over base rate.** Never absolute precision (#18: a 94.2%-precision alarm was
   2.3 points *worse* than never firing).
5. **Quote the mean.** Never the win rate or median (#19: a 55.4% win rate carried a
   0.963 mean).
6. **Control for collection coverage, not just activity.** #24's lesson, and the
   easiest one to miss: `funder_edges` survived a Bonferroni-corrected activity control
   at p=0.002 and was measuring how many wallets we happened to have traced. Any
   feature derived from an enrichment we perform selectively inherits that selection.
7. **Check the label is ATTAINABLE for every row** before believing anything predicts
   it (#20 — the thesis head was predicting its own label's precondition).
8. **Never compute and interpret in the same turn.** Emit `{metric, base_rate,
   bootstrap_CI, n}` first, interpret second.
9. **A killed hypothesis goes to `NEGATIVE_RESULTS.md`** and its doc is marked CLOSED.
   Never quietly edited into something that survived.

## The hard boundary

No new price-prediction head. No moon/10× head. No social layer (#2 — on-chain crowd
arrival is a free, unfakeable measure of attention and it fails). No entry signal.

If any hypothesis here starts producing a long-side entry rule it has drifted, and the
standing rule applies: **do not test another long-entry variant without first showing
the median post-graduation drift has changed sign.**

## Index

| doc | question | status |
|---|---|---|
| `GAME_STRUCTURE.md` | who the players are and what the equilibrium already looks like | descriptive |
| `H1_REPEATED_GAME.md` | does pipeline size discipline defection? | open |
| `H2_COALITION_ROLES.md` | is the first defector a stable role? | open, testable today |
| `H3_EXTRACTABLE_VALUE.md` | the payoff function, and what to collect next | design |
| `H4_COSTLY_SIGNALS.md` | do costly signals predict strategy where cheap talk failed? | open, overlaps V5_DESIGN |
| `H5_BEST_RESPONSE.md` | do players condition on each other? | **CLOSED — no** (#26) |

**Read H5 first.** It tested the defining property of a game and the answer was no: the
median team exit is 48s and 42.7% land in the first 30s interval, so interaction is
undefined by construction for half the population. This is a race with a pre-committed
strategy, not an interactive game. Game theory earns its place here as a **commitment**
frame — the estimable object is the parameters of an ex-ante choice. H1/H2/H4 survive
because they ask about the commitment; anything asking about interaction does not.
