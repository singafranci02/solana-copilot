"""Populate team_members.evidence_tier from frozen evidence. ADDITIVE — no membership
changes, and the script asserts that.

Pure re-derivation from stored evidence_json + wallet_funding, in the same spirit as
scripts/backfill_member_gate.py: no API calls, reproducible, and a diff in the tier
logic is a visible act rather than a quiet adjustment.

WHAT THIS DOES NOT DO. It does not touch is_member, team_clusters, post_grad_swaps.is_team
or coin_trajectory. The membership gate stays exactly as it is while we find out whether
tiering the evidence sharpens anything — the exit alarm is the project's one validated
product and it runs on that label.

    uv run python scripts/backfill_team_tiers.py
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.analyzer.team_evidence import assign_tiers, funder_fanout, funding_map
from src.common.db import get_connection


def main() -> None:
    conn = get_connection()
    before = conn.execute("SELECT COUNT(*) FROM team_members WHERE is_member = 1").fetchone()[0]
    print(f"members before: {before:,}")

    fanout = funder_fanout(conn)
    funding = funding_map(conn)
    print(f"funders {len(fanout):,} · funding traces {len(funding):,}")

    by_coin = defaultdict(list)
    for r in conn.execute(
        "SELECT token_mint, wallet, evidence_json FROM team_members WHERE is_member = 1"
    ):
        try:
            ev = json.loads(r["evidence_json"] or "{}")
        except Exception:
            ev = {}
        by_coin[r["token_mint"]].append({"wallet": r["wallet"], "evidence": ev})

    counts, updates = Counter(), []
    for mint, members in by_coin.items():
        for w, tier in assign_tiers(members, funding, fanout).items():
            counts[tier] += 1
            updates.append((tier, mint, w))

    conn.executemany(
        "UPDATE team_members SET evidence_tier = ? WHERE token_mint = ? AND wallet = ?",
        updates)
    conn.commit()

    after = conn.execute("SELECT COUNT(*) FROM team_members WHERE is_member = 1").fetchone()[0]
    assert after == before, f"MEMBERSHIP CHANGED {before} -> {after} — this script is additive"

    total = sum(counts.values())
    print(f"\ntiered {total:,} member rows across {len(by_coin):,} coins")
    for t, n in counts.most_common():
        print(f"  {t:<16}{n:>8,}  {n/max(total,1):>6.1%}")
    print(f"\nmembers after: {after:,} (unchanged — assertion passed)")
    conn.close()


if __name__ == "__main__":
    main()
