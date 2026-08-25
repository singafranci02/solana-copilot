"""Per-interval, per-PLAYER-CLASS action panel — the game as a panel, not a scalar.

Why this exists: the research track was resting on `revealed_target_multiple`, one
scalar summarising one player's one decision. That is a statistic, not a game. A game
needs several players, their action spaces, and above all a BEST-RESPONSE structure —
one player's action conditioned on another's. This module produces the representation
those tests need.

DESCRIPTIVE ONLY. Nothing here is a model feature. Model A is EPV-bound (~67 fold-1
events, budget <=16 columns, currently 14, protected by a 3-look counter — see
docs/V5_DESIGN.md); adding a wide panel to it would destroy it. EPV binds the model,
not description, and the best-response tests these rows feed are pairwise.

Intervals are `hazard_data.GRID_EDGES` verbatim, so a panel row lines up exactly with
the person-period row for the same coin and interval.

TWO DIFFERENT TIME CONVENTIONS, deliberately, and confusing them would be the bug:
  * STATE  (depth, price, team_sold_frac, overhang) is computed from tape rows
    STRICTLY BEFORE t_start — the hazard_data._tv convention.
  * ACTION (buys/sells/volume/wallets per class) is what happened DURING [t_start,
    t_end). It is the observable outcome of that step, not a predictor of it.
A best-response test reads one player's ACTION in interval i against another's ACTION
in i-1; both are observed, so this is measurement, never prediction.

DEPTH is reconstructed from the tape (GRADUATION_SOL + cumulative net SOL), never from
current API state. V5_DESIGN forbids backfilling pool depth because post-exit depth
encodes the label; the tape reconstruction reads only trades before t and so cannot.
Measured 2026-08-25: it agrees with graduation_market.liquidity_usd on LEVEL (implied
171.8 USD per tape-SOL, i.e. the SOL price) while correlating at nil, because both are
near-constant at migration (p90/p10 = 2.0x). Depth disperses to 46x by T+300s, which is
why overhang is meaningful as a time-varying quantity and near-useless as a static one.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from src.analyzer.hazard_data import GRID_EDGES

GRADUATION_SOL = 85.0        # SOL deposited into the pool at migration
MIN_DEPTH_SOL = 2.0          # floor; below this the pool is drained, not measurable

# Precedence, applied in this order — the classes must PARTITION the tape (exhaustive
# and disjoint), or the reconciliation gate in the tests fails. A wallet flagged both
# team and smart-money is a TEAM member first: the team relationship is the stronger
# claim and double-counting would inflate both arms of a best-response test.
CLASSES = ("team", "sniper", "smart_money", "crowd")


def classify(row) -> str:
    if row["is_team"]:
        return "team"
    if row["is_sniper"]:
        return "sniper"
    if row["is_smart_money"]:
        return "smart_money"
    return "crowd"


@dataclass
class ClassAction:
    n_buys: int = 0
    n_sells: int = 0
    sol_in: float = 0.0
    sol_out: float = 0.0
    wallets: set = field(default_factory=set)
    new_wallets: int = 0

    @property
    def net_sol(self) -> float:
        return self.sol_in - self.sol_out

    @property
    def n_wallets(self) -> int:
        return len(self.wallets)


@dataclass
class PanelInterval:
    token_mint: str
    interval_idx: int
    t_start: int
    t_end: int
    # ── state: STRICTLY BEFORE t_start ────────────────────────────────────────
    depth_sol: float = GRADUATION_SOL
    price_vs_anchor: float = 1.0
    team_sold_tokens: float = 0.0
    overhang_tv: float | None = None      # team position (SOL) / pool depth (SOL)
    prints_before: int = 0                # tape-density control — see #17/#24
    # ── action: DURING [t_start, t_end) ───────────────────────────────────────
    actions: dict = field(default_factory=dict)

    def act(self, cls: str) -> ClassAction:
        return self.actions.get(cls, ClassAction())


def build_panel(
    token_mint: str,
    tape: list,                       # rows with ts_offset, side, wallet, sol, price, flags
    team_tokens_at_grad: float | None = None,
    edges: tuple[int, ...] = GRID_EDGES,
) -> list[PanelInterval]:
    """One PanelInterval per grid interval. `tape` must be sorted by ts_offset."""
    out: list[PanelInterval] = []
    seen_wallets: set[str] = set()
    anchor = _anchor(tape)

    depth = GRADUATION_SOL
    team_sold = 0.0
    idx_row = 0
    last_price = anchor
    prints = 0

    for i in range(len(edges) - 1):
        a, b = edges[i], edges[i + 1]
        pi = PanelInterval(token_mint, i, a, b,
                           depth_sol=max(depth, MIN_DEPTH_SOL),
                           price_vs_anchor=(last_price / anchor) if anchor else 1.0,
                           team_sold_tokens=team_sold,
                           prints_before=prints)
        if team_tokens_at_grad is not None and anchor:
            remaining = max(0.0, team_tokens_at_grad - team_sold)
            pi.overhang_tv = (remaining * last_price) / max(depth, MIN_DEPTH_SOL)
        out.append(pi)

        # actions DURING this interval, advancing the running state as we go
        while idx_row < len(tape) and tape[idx_row]["ts_offset"] < b:
            r = tape[idx_row]
            idx_row += 1
            if r["ts_offset"] < a:            # defensive; tape is sorted
                continue
            cls = classify(r)
            act = pi.actions.setdefault(cls, ClassAction())
            sol = float(r["sol"] or 0.0)
            if r["side"] == "buy":
                act.n_buys += 1
                act.sol_in += sol
                depth += sol
            else:
                act.n_sells += 1
                act.sol_out += sol
                depth -= sol
                if cls == "team":
                    team_sold += float(r["tokens"] or 0.0)
            w = r["wallet"]
            if w:
                act.wallets.add(w)
                if w not in seen_wallets:
                    seen_wallets.add(w)
                    act.new_wallets += 1
            if r["price"] and r["price"] > 0:
                last_price = float(r["price"])
                prints += 1
    return out


def _anchor(tape) -> float | None:
    """Robust first price: median of the first k>=3 priced prints. A lone first print
    re-admits the single-bad-print artifact this project has been burned by 3 times."""
    priced = [float(r["price"]) for r in tape if r["price"] and r["price"] > 0]
    if not priced:
        return None
    k = priced[:3]
    return sorted(k)[len(k) // 2]
