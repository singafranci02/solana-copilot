"""Evidence TIER for a team member — how strongly is common control actually shown?

WHY. The membership gate admits 78.7% of members on `overlap >= 1.0`, which reads
"bought during the curve and still holds at graduation". That is a BEHAVIOURAL
COINCIDENCE, not evidence of a team: every patient early buyer qualifies. Measured on
12,076 gated members, 32.6% carry NO coordination evidence at all, and only 11.3% carry
the funding link that is the actual insider fingerprint.

This module does not change who is a member. It records HOW WELL EVIDENCED each one is,
so a downstream analysis can ask for precision when it needs precision and coverage when
it needs coverage. `is_member` is untouched — see scripts/backfill_team_tiers.py.

THE TIERS, strongest first:

  A_PROVEN       funded by the creator, or funded in the SAME TRANSACTION as another
                 candidate on the same coin. The second is proof rather than inference:
                 one transaction paying two wallets is one entity paying itself.
  B_STRONG       shares a funder that passes the fanout cap below, or sits on a
                 same-block bundle edge. Strong circumstantial, not proof.
  C_BEHAVIOURAL  bought and held, nothing else. Indistinguishable from retail that
                 did not sell.

THE FANOUT CAP, and why it is pinned here rather than tuned.

`shared_funder` currently links 53.3% of all traced wallets, which cannot mean "private
operator" — a funder with hundreds of children is an exchange, a bot service or a
launch tool. The fanout distribution of 25,666 non-CEX funders (measured 2026-08-26,
BEFORE any behavioural outcome was consulted):

    p50/p75/p90    1        p99      9
    p95            2        p99.9  165        max  4,383

p95 = 2 is tighter than the smallest plausible team, so a percentile is the wrong
instrument. The rule instead ties to a measured fact about this project: THE LARGEST
TEAM EVER OBSERVED HAS 23 MEMBERS (src/analyzer/team_detect.py). A funder that pays more
wallets than the biggest team we have ever seen is not that team's funder.

MAX_FUNDER_FANOUT = 25 is therefore a consequence of an observed team size, not a knob
turned until the answer improved. Changing it is a visible act in the diff, and any
change must cite a new team-size measurement — never an outcome it made better.
"""

from __future__ import annotations

from collections import defaultdict

# largest observed team is 23 members; a funder above this is a service, not an operator
MAX_FUNDER_FANOUT = 25

TIER_A = "A_PROVEN"
TIER_B = "B_STRONG"
TIER_C = "C_BEHAVIOURAL"
TIERS = (TIER_A, TIER_B, TIER_C)

_STRONG_EDGES = frozenset({"same_slot_real", "funder"})


def funder_fanout(conn) -> dict:
    """funder -> distinct wallets it funded. CEX funders are excluded upstream."""
    return {r["funder"]: r["k"] for r in conn.execute(
        """SELECT funder, COUNT(DISTINCT wallet) k FROM wallet_funding
           WHERE funder IS NOT NULL AND funder != 'cex' GROUP BY funder""")}


def funding_map(conn) -> dict:
    """wallet -> (funder, funding tx signature). Hop 1 only — the direct payer."""
    return {r["wallet"]: (r["funder"], r["tx_signature"]) for r in conn.execute(
        """SELECT wallet, funder, tx_signature FROM wallet_funding
           WHERE hop = 1 AND funder IS NOT NULL AND funder != 'cex'""")}


def assign_tiers(members: list, funding: dict, fanout: dict) -> dict:
    """{wallet: tier} for one coin's members. Pure — same inputs, same output.

    members: [{"wallet": str, "evidence": dict}] from team_members.evidence_json
    """
    # wallets on THIS coin sharing one funding transaction are provably one entity
    by_tx = defaultdict(set)
    for m in members:
        _f, tx = funding.get(m["wallet"], (None, None))
        if tx:
            by_tx[tx].add(m["wallet"])
    same_tx = {w for ws in by_tx.values() if len(ws) > 1 for w in ws}

    out = {}
    for m in members:
        w, ev = m["wallet"], (m.get("evidence") or {})
        edges = set(ev.get("coord_edges") or [])
        if w in same_tx or ev.get("funding") == "creator_linked":
            out[w] = TIER_A
            continue
        funder, _tx = funding.get(w, (None, None))
        shared_ok = (ev.get("funding") == "shared_funder" and funder is not None
                     and fanout.get(funder, 10 ** 9) <= MAX_FUNDER_FANOUT)
        if shared_ok or (edges & _STRONG_EDGES):
            out[w] = TIER_B
            continue
        out[w] = TIER_C
    return out
