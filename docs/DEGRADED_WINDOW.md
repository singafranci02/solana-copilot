# DEGRADED COLLECTION — Solana Tracker key invalid

    window START : 2026-09-27T11:21:06Z  (epoch 1790508066)  collection resumed
    window END   : 2026-09-27T13:20Z     (epoch ~1790515200) graduation+pump monitors STOPPED again
    status       : monitors STOPPED. Reopen only when the key works.

The Solana Tracker key returns `{"error":"Invalid API key"}` (HTTP 401 — invalid key,
NOT 403/out-of-credits). It expired during the 34-day pause. Owner is renewing it.

## What actually happened, including two wrong calls that are worth recording

Collection was resumed at 11:21Z on the reasoning that "the Helius swap tape keeps
collecting, and the tape is the foundation of nearly all the research, so running beats
not running". **BOTH HALVES OF THAT WERE WRONG.**

1. **The tape is NOT Helius-fed.** `post_grad_swaps.py` imports `Swap` and `parse_swap`
   from `helius.py`, which is only the PARSER. The FETCH is Solana Tracker
   (`data.solanatracker.io/trades/<mint>`). With the key dead the tape collected
   **zero rows in two hours**. Reading an import list is not reading a data path.
2. **Running was not harmless.** With no token metadata (the same 401), social capture
   still wrote a row per coin — and `graduation_social.has_twitter` is
   `NOT NULL DEFAULT 0`, so "we could not check" was recorded as "this coin has no
   Twitter". 72 of 72 rows came out all-zero. Historical capture finds 42.4% DO have
   Twitter, so those rows are false negatives, not observations.

## Rows written during the window — what to trust

| table | rows | verdict |
|---|---|---|
| `graduation_events` | 72 | **TRUE.** The coin did graduate. Re-derivable from chain anyway |
| `graduation_market` | 73 | **HONEST.** `liquidity_usd` is nullable and all 73 are NULL = unknown |
| `graduation_social` | 72 | **FALSE NEGATIVES.** All-zero rows asserting "no socials" that were never checked |
| `post_grad_swaps` | **0** | nothing collected |
| `bc_accumulation` | **0** | nothing collected |

**Exclude `graduation_social` rows with `captured_at` inside this window** from any
analysis of social presence, the way `hazard_data.QUARANTINE_UTC` excludes the
2026-07-22..24 ingest burst. Deleting them is cleaner still — they carry no information
and their absence is honest — but that is the owner's call, not an automatic one.

## The lesson, which is the same one as #23

A missing measurement recorded as a zero is worse than no row at all. #23 lost 387 coins
to the same shape of error: buyer capture collapsed to 0.0% during a Solana Tracker
outage and read as "thin coins" rather than "broken feed" — and was misattributed to
Helius for a while, because the parameter was merely NAMED `helius`. That is now twice.

**The structural fix, when the key is back:** a column that cannot represent "not
checked" will eventually record a failure as a finding. `has_twitter` should be nullable,
or social capture should refuse to write a row when the metadata fetch failed.

## To reopen the window

1. replace `SOLANA_TRACKER_API_KEY` in `.env`
2. verify a `/tokens/*` call returns HTTP 200
3. `launchctl load -w ~/Library/LaunchAgents/com.solana-copilot.graduation-monitor.plist`
   and the same for `pump-monitor`
4. backfill the tape for window coins — `scripts/backfill_post_grad_swaps.py`.
   Mint-level trade history persists at the source, so the TAPE is recoverable.
   `bc_accumulation` is NOT: the wallet recent-tx window closes.
