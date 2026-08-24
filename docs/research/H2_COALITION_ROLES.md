# H2 — Is the first defector a stable role?

**Status:** OPEN, and **fully testable on stored data today** — no new collection.

## Hypothesis

Within a team coalition, whoever sells first captures the most value; everyone else
sells into the impact of the wallets ahead of them. Game theory offers two very
different coalition structures, and they are distinguishable:

- **Designated seller:** the same wallet leads the exit across the funder's coins. The
  coalition has *roles*, and the ordering is planned.
- **Race:** whoever gets there first, varying coin to coin. The coalition is unstable
  internally and the exit is a scramble.

Which one holds changes what the exit alarm is detecting: a scripted unwind or a
stampede.

## Why this is not #8

#8 found prior exit *tempo* adds nothing **as a model feature on top of existing
features**. This asks a different question — whether coalition *structure* is stable —
and its value is descriptive/product, which CLAUDE.md explicitly rates as worth as much
as recognising a rug. A negative here would not be a re-run of #8.

## Test

Data already stored: **71,743 rows** in `team_member_behavior` carrying `exit_order`,
`is_first_seller`, `participated_coordinated_sell`, plus `exit_spread_s` and
`leader_wallet` from `exit_choreography.py` (already rolled up onto `team_fingerprints`
as `leader_wallet` / `leader_consistency`).

- For funders with ≥3 coins: how often does the same wallet hold `exit_order = 1`?
- **Compare against the correct null**, which is not 50/50: for a team of k members the
  chance of a repeat leader by luck is ~1/k, so the baseline must be computed per team
  size. This is where a naive version of this test would fool itself.
- Does `exit_spread_s` persist per funder (split-half correlation across their coins)?

## Coverage control

`leader_wallet` is only observable where team membership was gated successfully and the
tape captured the sells. Coins with thinner enrichment will under-report leaders. Per
the #24 lesson, control for **enrichment coverage** — number of gated members and tape
density — not just for team size.

## Kill condition

Leader identity indistinguishable from a random draw within the team once team size is
controlled for. Also killed if the effect exists but only on coins with the densest
enrichment (that is a coverage artifact, not a role).

## n-gate

500 (funder, coin) pairs with ≥3 coins per funder and a gated leader.
