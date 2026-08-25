"""Strategy panel — the partition and the two time conventions are the whole point."""

from src.analyzer.hazard_data import GRID_EDGES
from src.analyzer.strategy_panel import (
    CLASSES, GRADUATION_SOL, build_panel, classify,
)


def _row(ts, side, wallet, sol, price=1.0, tokens=0.0,
         team=0, sniper=0, smart=0):
    return {"ts_offset": ts, "side": side, "wallet": wallet, "sol": sol,
            "price": price, "tokens": tokens, "is_team": team,
            "is_sniper": sniper, "is_smart_money": smart}


def test_classes_partition_the_tape_exhaustively_and_disjointly():
    """Every row lands in exactly one class, or every best-response arm is inflated."""
    rows = [_row(1, "buy", "a", 1, team=1, smart=1),   # team wins precedence
            _row(2, "buy", "b", 1, sniper=1, smart=1), # sniper beats smart
            _row(3, "buy", "c", 1, smart=1),
            _row(4, "buy", "d", 1)]
    assert [classify(r) for r in rows] == ["team", "sniper", "smart_money", "crowd"]
    assert set(CLASSES) == {"team", "sniper", "smart_money", "crowd"}


def test_panel_reconciles_to_the_raw_tape():
    """Class counts must sum to the tape. If they don't, the partition is wrong."""
    rows = [_row(1, "buy", "a", 1.0, team=1), _row(2, "sell", "b", 2.0),
            _row(5, "buy", "c", 3.0, sniper=1), _row(700, "sell", "d", 4.0, smart=1)]
    panel = build_panel("M", rows)
    tot = sum(a.n_buys + a.n_sells for p in panel for a in p.actions.values())
    assert tot == len(rows)
    sol = sum(a.sol_in + a.sol_out for p in panel for a in p.actions.values())
    assert abs(sol - 10.0) < 1e-9


def test_intervals_are_the_pre_registered_grid():
    panel = build_panel("M", [_row(1, "buy", "a", 1.0)])
    assert len(panel) == len(GRID_EDGES) - 1
    assert [(p.t_start, p.t_end) for p in panel] == list(zip(GRID_EDGES, GRID_EDGES[1:]))


def test_state_is_strictly_before_the_interval_start():
    """The leak rule: a trade INSIDE the interval must not appear in that interval's
    state. Interval 0 must still read the graduation depth even though a 50 SOL buy
    lands inside it."""
    panel = build_panel("M", [_row(5, "buy", "a", 50.0)])
    assert panel[0].t_start == 0
    assert panel[0].depth_sol == GRADUATION_SOL          # unchanged by its own trade
    assert panel[1].depth_sol == GRADUATION_SOL + 50.0   # visible to the NEXT one


def test_depth_tracks_net_flow_and_floors_when_drained():
    rows = [_row(1, "sell", "a", 80.0), _row(2, "sell", "b", 40.0)]
    panel = build_panel("M", rows)
    assert panel[-1].depth_sol >= 2.0                    # floored, never negative


def test_new_wallets_counted_once_across_the_whole_coin():
    rows = [_row(1, "buy", "a", 1.0), _row(100, "buy", "a", 1.0),
            _row(101, "buy", "z", 1.0)]
    panel = build_panel("M", rows)
    assert sum(a.new_wallets for p in panel for a in p.actions.values()) == 2


def test_overhang_is_none_without_a_team_position():
    assert build_panel("M", [_row(1, "buy", "a", 1.0)])[0].overhang_tv is None


def test_overhang_rises_as_the_pool_drains():
    """Diamond-Dybvig: the same position gets harder to exit as others leave."""
    rows = [_row(1, "sell", "x", 40.0, price=1.0)]
    panel = build_panel("M", rows, team_tokens_at_grad=10.0)
    assert panel[1].overhang_tv > panel[0].overhang_tv
