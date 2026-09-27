"""Bonding-curve accumulation reconstruction (pre-graduation behaviour).

The thesis is that HOW a team accumulates during the bonding curve predicts how
they behave post-graduation. We only had a holder snapshot AT graduation, never
the accumulation timeline. This reconstructs each top holder's BC buy/sell history
by reusing the same trade-tape engine as post_grad_swaps.

The client is Solana Tracker, NOT Helius — an earlier refactor left the parameter
named `helius` and it has already caused one misdiagnosis (a buyer-capture collapse
blamed on an exhausted Helius tier when it was the Solana Tracker outage of
2026-08-06..09). Named honestly now.

The mint-level ASC query is historical, so this is NOT timing-critical the way the
old per-wallet Helius walk was: it can be run for a coin discovered late.
"""

import asyncio
import logging
from dataclasses import dataclass

from src.common.models import TokenBuyer
from src.ingest.helius import Swap
from src.analyzer.post_grad_swaps import filter_token_swaps_window, dedup_swaps

logger = logging.getLogger(__name__)

_SNIPER_THRESHOLD_S = 30.0   # matches team_detect.py sniper definition

# Pages of ~250 trades walked forward from launch. This was the only caller that
# never set max_pages, so it inherited the global default of 6 (~1500 trades) — an
# API-budget cap meant for routine fetches. Because the walk is ASC FROM LAUNCH,
# truncation drops the tail CLOSEST TO GRADUATION: exactly the accumulation the
# thesis rests on. Measured 2026-08-19: 234 of 1,506 coins with >100 recorded buyers
# (15.5%) had their bonding-curve data ending more than an hour before graduation,
# one a full 27 hours short on a 31-hour curve.
#
# Costs nothing on short curves — the ASC walk early-stops as soon as a page's
# newest trade passes until_ts, so only genuinely long curves reach the cap.
BC_WALK_PAGES = 25


@dataclass
class BcAccumulation:
    wallet: str
    first_buy_offset_s: float | None
    bc_buy_count: int
    bc_sell_count: int
    total_sol_in: float
    accumulation_style: str | None   # "sniped" | "gradual" | "single" | None
    # SOL RECOVERED during the curve. Without it a wallet's curve PnL is gross spend,
    # which is not its cost — 71.7% of curve buyers sell before migration, so treating
    # total_sol_in as their loss overstates it by an unknown and large amount. This is
    # the missing leg that made the team's payoff uncomputable in NEGATIVE_RESULTS #28;
    # the sells were already parsed here and only their COUNT was being kept.
    # Defaulted so it must come last, and so old callers keep working.
    total_sol_out: float = 0.0


# ── pure functions ─────────────────────────────────────────────────────────────

def classify_accumulation(
    wallet_swaps: list[Swap],
    token_created_at: int,
) -> BcAccumulation:
    """Classify a single wallet's bonding-curve accumulation pattern.

    wallet_swaps: this wallet's swaps for the token, within the BC window.
    """
    wallet = wallet_swaps[0].signer if wallet_swaps else ""
    buys = [s for s in wallet_swaps if s.side == "buy"]
    sells = [s for s in wallet_swaps if s.side == "sell"]
    total_sol_in = round(sum(s.sol_amount for s in buys), 4)
    total_sol_out = round(sum(s.sol_amount for s in sells), 4)

    first_buy_offset: float | None = None
    if buys:
        first_buy_ts = min(s.timestamp for s in buys)
        first_buy_offset = float(max(0, first_buy_ts - token_created_at))

    style: str | None = None
    if len(buys) == 0:
        style = None
    elif len(buys) >= 2:
        style = "gradual"
    else:  # exactly one buy
        if first_buy_offset is not None and first_buy_offset <= _SNIPER_THRESHOLD_S:
            style = "sniped"
        else:
            style = "single"

    return BcAccumulation(
        wallet=wallet,
        first_buy_offset_s=first_buy_offset,
        bc_buy_count=len(buys),
        bc_sell_count=len(sells),
        total_sol_in=total_sol_in,
        total_sol_out=total_sol_out,
        accumulation_style=style,
    )


def to_token_buyers(swaps: list[Swap], token_mint: str) -> list[TokenBuyer]:
    """Collapse each wallet's BC buys into a TokenBuyer for the token_buyers backfill."""
    by_wallet: dict[str, list[Swap]] = {}
    for s in swaps:
        if s.side == "buy":
            by_wallet.setdefault(s.signer, []).append(s)

    out: list[TokenBuyer] = []
    for wallet, buys in by_wallet.items():
        out.append(TokenBuyer(
            token_mint=token_mint,
            wallet_address=wallet,
            bought_at=min(s.timestamp for s in buys),
            sol_amount=round(sum(s.sol_amount for s in buys), 6),
            tokens_received=round(sum(s.token_amount for s in buys), 6),
        ))
    return out


# ── IO ───────────────────────────────────────────────────────────────────────

async def reconstruct_bc_holders(
    client,
    token_mint: str,
    holder_wallets: list[str] | None,
    token_created_at: int,
    graduated_at: int,
    structural: frozenset[str] = frozenset(),
) -> tuple[dict[str, BcAccumulation], list[Swap]]:
    """Reconstruct BC accumulation from the token's trade history (Solana Tracker).

    One mint-level call returns ALL bonding-curve traders (not just top holders),
    filtered to the BC window [token_created_at, graduated_at]. `holder_wallets` is
    no longer needed for fetching. Returns (per-wallet BcAccumulation, BC swaps).

    `structural` drops swaps signed by pool/curve/program accounts (e.g. the
    migration transaction) so they never become token_buyers or bundle members.

    ASC from the start of history — deliberately NOT since_ts=token_created_at:
    Solana Tracker's creation.created_time is sometimes the indexing moment
    (≈ graduation), which would empty the window. The first trade on the tape
    IS the launch; token_created_at only tightens the window when it's earlier.
    """
    raw = await client.get_token_trades(
        token_mint, until_ts=graduated_at, sort="ASC", max_pages=BC_WALK_PAGES,
    )
    effective_created = token_created_at
    if raw:
        first_trade_ts = min(s.timestamp for s in raw)
        if not token_created_at or first_trade_ts < token_created_at:
            effective_created = first_trade_ts
    bc_swaps = dedup_swaps(
        filter_token_swaps_window(raw, token_mint, effective_created, graduated_at)
    )
    if structural:
        bc_swaps = [s for s in bc_swaps if s.signer not in structural]

    by_wallet: dict[str, list[Swap]] = {}
    for s in bc_swaps:
        by_wallet.setdefault(s.signer, []).append(s)

    profiles = {
        wallet: classify_accumulation(ws, effective_created)
        for wallet, ws in by_wallet.items()
    }
    return profiles, bc_swaps


# ── persistence ────────────────────────────────────────────────────────────────

def upsert_bc_accumulation(conn, token_mint: str, profiles: dict[str, BcAccumulation]) -> int:
    """Batch-upsert BC accumulation profiles. Returns rows written."""
    if not profiles:
        return 0
    rows = [
        (
            token_mint, p.wallet, p.first_buy_offset_s,
            p.bc_buy_count, p.bc_sell_count, p.total_sol_in, p.accumulation_style,
            p.total_sol_out,
        )
        for p in profiles.values()
    ]
    conn.executemany(
        """INSERT INTO bc_accumulation
               (token_mint, wallet_address, first_buy_offset_s,
                bc_buy_count, bc_sell_count, total_sol_in, accumulation_style,
                total_sol_out)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(token_mint, wallet_address) DO UPDATE SET
               first_buy_offset_s = excluded.first_buy_offset_s,
               bc_buy_count       = excluded.bc_buy_count,
               bc_sell_count      = excluded.bc_sell_count,
               total_sol_in       = excluded.total_sol_in,
               total_sol_out      = excluded.total_sol_out,
               accumulation_style = excluded.accumulation_style""",
        rows,
    )
    conn.commit()
    return len(rows)
