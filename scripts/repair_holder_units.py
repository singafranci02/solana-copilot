"""Repair team supply_pct on coins whose holder amounts were stored in RAW units.

DISTINCT from repair_supply_denominator.py, and that distinction is the point.
That script assumes the AMOUNTS are right and the DENOMINATOR was the 1e9 guess.
On these rows the opposite is true: the denominator is fine and the amounts are
raw base units, inflated by 10^decimals. Running the denominator repair on them
made things WORSE (27,285,307% -> 31,150,142%) and broke two rows that were
passing, because its inferred scale factor is ~1 when the denominator was never
the problem.

The signature: sum(top-20 ui_amount) exceeds real supply by orders of magnitude.
The fix: find the power of ten that brings the holder sum inside supply, rescale
amounts and pcts by it, and re-sum the members. Only applied when the corrected
total lands in (0, 100]% — if no power of ten produces a sane result the row is
left alone and reported, never guessed at.

Forward-fixed by the unit-mismatch guard in graduation_monitor._parse_bc_holders,
which now returns [] rather than emitting an impossible pct. This repairs history.

    uv run python scripts/repair_holder_units.py [--apply]
"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.common.db import get_connection

RATIO_TRIGGER = 1.5      # holder sum this far past supply = a unit mismatch


async def _chain_supplies(mints):
    import aiohttp
    from src.ingest.graduation_monitor import _RPC_ENDPOINTS
    from src.ingest.rpc_holders import get_token_supply_rpc
    out = {}
    async with aiohttp.ClientSession() as s:
        for m in mints:
            v = await get_token_supply_rpc(s, m, _RPC_ENDPOINTS)
            if v:
                out[m] = v
            await asyncio.sleep(0.2)
    return out


def main() -> None:
    apply = "--apply" in sys.argv
    conn = get_connection()
    rows = conn.execute(
        """SELECT tc.rowid rid, tc.token_mint m, tc.member_addresses ma,
                  tc.supply_pct_at_graduation p, ge.bc_top_holders_json j
           FROM team_clusters tc JOIN graduation_events ge USING(token_mint)
           WHERE tc.supply_pct_at_graduation > 102""").fetchall()
    if not rows:
        print("no rows above the impossible-supply threshold")
        conn.close()
        return

    supplies = asyncio.run(_chain_supplies([r["m"] for r in rows]))
    updates, hupdates, skipped = [], [], []

    for r in rows:
        real = supplies.get(r["m"])
        holders = json.loads(r["j"] or "[]")
        if not real or not holders:
            skipped.append((r["m"], "no chain supply" if not real else "no holders stored"))
            continue
        total_ui = sum(h.get("ui_amount", 0) for h in holders)
        if total_ui <= real * RATIO_TRIGGER:
            skipped.append((r["m"], f"not a unit mismatch ({total_ui/real*100:.1f}% of supply)"))
            continue
        scale = next((10 ** d for d in range(1, 19)
                      if 0 < (total_ui / 10 ** d) / real * 100 <= 100), None)
        if scale is None:
            skipped.append((r["m"], "no power of ten yields a sane total"))
            continue
        members = set(json.loads(r["ma"] or "[]"))
        fixed = [dict(h, ui_amount=h["ui_amount"] / scale,
                      pct=round(h["ui_amount"] / scale / real * 100, 2)) for h in holders]
        new_pct = round(sum(h["pct"] for h in fixed if h["wallet"] in members), 2)
        print(f"  {r['m'][:10]}  /10^{len(str(scale))-1}  team {r['p']:>14,.1f}% -> {new_pct:>7.2f}%")
        updates.append((new_pct, r["rid"]))
        hupdates.append((json.dumps(fixed), r["m"]))

    if skipped:
        print("\n  LEFT ALONE (not this pathology — do not guess at these):")
        for m, why in skipped:
            print(f"    {m[:10]}  {why}")

    if not apply:
        print("\ndry run — pass --apply to write")
        conn.close()
        return
    conn.executemany("UPDATE team_clusters SET supply_pct_at_graduation=? WHERE rowid=?", updates)
    conn.executemany("UPDATE graduation_events SET bc_top_holders_json=? WHERE token_mint=?", hupdates)
    conn.commit()
    left = conn.execute(
        "SELECT COUNT(*) FROM team_clusters WHERE supply_pct_at_graduation > 102").fetchone()[0]
    print(f"\nrepaired {len(updates)}; remaining >102%: {left}")
    conn.close()


if __name__ == "__main__":
    main()
