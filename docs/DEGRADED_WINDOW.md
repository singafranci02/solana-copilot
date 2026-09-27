# DEGRADED COLLECTION — Solana Tracker key invalid, from 2026-09-27T11:21:06Z (epoch 1790508066)

Collection RESUMED 2026-09-27T11:21:06Z after the 34-day pause, but the Solana Tracker API key
returns `{"error":"Invalid API key"}` (HTTP 401 — invalid key, NOT 403/out-of-credits).
Owner is renewing the plan; this window stays OPEN until the key is replaced and this
file records an end time.

## Why collection was left RUNNING rather than paused again

Stopping loses everything for these coins. Running loses only the Solana Tracker subset,
and the Helius-based swap tape — the foundation of almost all research here — keeps
collecting. Collecting a known-partial coin beats collecting nothing, PROVIDED the gap is
recorded, which is what this file is for.

## What IS still being collected (Helius / RPC / free sources)

  graduation_events          graduation detection via websocket
  post_grad_swaps            the swap tape (src/ingest/helius.py parse_swap)
  holder_snapshots           top holders at graduation
  graduation_social          INCLUDING the new website_self_hosted column

## What is NOT, for every coin graduating inside this window

  bc_accumulation            <-- INCLUDING total_sol_out, the column added specifically
                                 to make the team's payoff computable (#28). It will
                                 have ZERO rows for this window.
  token_buyers               BC-phase purchase records
  graduation_market          liquidity / market cap / price at graduation

NONE of these are recoverable later: the bonding-curve transaction window closes, and
market state at graduation is point-in-time. Re-running a backfill after the key is fixed
will NOT repair coins from this window.

## THE TRAP THIS FILE EXISTS TO PREVENT

A coin with no bc_accumulation rows looks like a THIN COIN, not a broken feed.
NEGATIVE_RESULTS #23: the last Solana Tracker outage collapsed buyer capture to 0.0%
across 387 coins and was misattributed to Helius before anyone noticed — the parameter is
merely NAMED `helius`. Any analysis touching BC data across this window must exclude it
explicitly, the way hazard_data.QUARANTINE_UTC excludes the 2026-07-22..24 burst.

## To close this window

1. replace SOLANA_TRACKER_API_KEY in .env
2. verify: scratchpad st_check, or any /tokens/* call returning HTTP 200
3. `launchctl kickstart -k gui/$UID/com.solana-copilot.graduation-monitor`
4. append the end epoch here, so the excluded range is exact
