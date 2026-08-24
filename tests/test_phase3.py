"""Phase 3: flow features, funding info parsing, creator reputation,
serial-deployer lookup, feature snapshot."""

import json
import sqlite3
from pathlib import Path

import pytest

from src.analyzer.flow_features import compute_bc_flow_features, _gini
from src.analyzer.smart_money import update_creator_reputation, get_creator_reputation
from src.analyzer.team_detect import get_past_deployments
from src.ingest.rpc import _funder_from_tx
from src.ingest.helius import Swap

_SCHEMA = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()

W1 = "AVzP2GeRmqGphJsMxWoqjpUifPpCret7LqWhD8NWQK49"
W2 = "GugU1tP7doLeTw9hQP51xRJyS8Da1fWxuiy2rVrnMD2m"
CREATOR = "9DrvZvyWh1HuAoZxvYWMvkf2XCzryCpGgHqrMjyDWpmo"
MINT = "M" * 44


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript(_SCHEMA)
    yield c
    c.close()


def _swap(wallet, ts, side="buy", sol=1.0):
    return Swap(side=side, token_mint=MINT, sol_amount=sol, token_amount=100.0,
                signer=wallet, timestamp=ts, slot=ts)


def test_bc_flow_features():
    t0 = 1_000
    swaps = [
        _swap(W1, t0 + 5, sol=10.0),          # first-60s buy
        _swap(W2, t0 + 5, sol=1.0),           # same second, distinct wallet → bundle
        _swap(W1, t0 + 200, sol=2.0),
        _swap(W2, t0 + 300, side="sell", sol=3.0),
    ]
    f = compute_bc_flow_features(swaps, t0)
    assert f.n_trades == 4
    assert f.n_buyers == 2
    assert f.n_sellers == 1
    assert f.buys_first_60s == 2
    assert f.same_second_bundle_count == 1
    assert f.sol_in == 13.0
    assert f.sol_out == 3.0
    assert f.top5_buyer_share == 1.0
    assert 0 < f.gini_buy_size < 1     # 12 vs 1 SOL → unequal


def test_gini_bounds():
    assert _gini([1.0, 1.0, 1.0]) == 0.0
    assert _gini([]) == 0.0
    assert _gini([5.0]) == 0.0
    # max Gini for n values is (n-1)/n → 0.5 at n=2, →1 as n grows
    assert _gini([0.01, 100.0]) == pytest.approx(0.5, abs=0.01)
    assert _gini([0.01] * 9 + [1000.0]) > 0.85


def test_funder_from_tx_transfer_checked_and_inner():
    tx = {
        "transaction": {"message": {"instructions": []}},
        "meta": {"innerInstructions": [{"instructions": [{
            "parsed": {"type": "transferChecked",
                       "info": {"destination": W1, "source": W2, "lamports": 5_000_000}},
        }]}]},
    }
    assert _funder_from_tx(tx, W1) == (W2, 5_000_000)
    # createAccount funding (newAccount instead of destination)
    tx2 = {"transaction": {"message": {"instructions": [{
        "parsed": {"type": "createAccount",
                   "info": {"newAccount": W1, "source": W2, "lamports": 1_000}},
    }]}}}
    assert _funder_from_tx(tx2, W1) == (W2, 1_000)
    assert _funder_from_tx({"transaction": {"message": {"instructions": []}}}, W1) is None


def test_creator_reputation_gates(conn):
    for i in range(7):
        update_creator_reputation(CREATOR, f"m{i}" + "x" * 40, "rug", conn)
    rep = get_creator_reputation(CREATOR, conn)
    assert rep["n"] == 7 and rep["rug_rate"] == 1.0
    assert rep["is_serial_rugger"] is False   # n<8 gate holds
    update_creator_reputation(CREATOR, "m7" + "x" * 40, "rug", conn)
    assert get_creator_reputation(CREATOR, conn)["is_serial_rugger"] is True
    assert get_creator_reputation(None, conn) is None


def test_get_past_deployments_sql(conn):
    for i, mint in enumerate(("a" * 44, "b" * 44)):
        conn.execute(
            "INSERT INTO tokens (mint, symbol, name, launchpad, created_at, creator_wallet) "
            "VALUES (?, 'T', 'T', 'pump.fun', ?, ?)", (mint, i, CREATOR),
        )
    conn.commit()
    assert get_past_deployments(CREATOR, conn) == ["a" * 44, "b" * 44]
    assert get_past_deployments(CREATOR) == []          # no conn → legacy behavior
    assert get_past_deployments("", conn) == []


def test_structural_read_serial_rugger_factor():
    from src.strategy.rules import structural_read
    read = structural_read({
        "creator_rep": {"n": 9, "rug_rate": 0.9, "is_serial_rugger": True},
    })
    assert any("serial rugger" in f for f in read.dominant_factors)


def test_feature_snapshot_written(conn):
    from src.ingest.graduation_monitor import _snapshot_features
    from src.common.models import GraduationEvent
    from src.strategy.rules import structural_read

    conn.execute(
        "INSERT INTO tokens (mint, symbol, name, launchpad, created_at) "
        "VALUES (?, 'T', 'T', 'pump.fun', 1)", (MINT,),
    )
    ctx = {"smart_money_count": 1, "top_holder_pct": 5.0, "unique_bc_buyers": 42}
    read = structural_read(ctx)
    event = GraduationEvent(token_mint=MINT, graduated_at=2,
                            detection_lag_seconds=0, pumpswap_pool_address=None,
                            bc_top_holders=[])
    _snapshot_features(event, ctx, read, conn)

    row = conn.execute("SELECT * FROM graduation_feature_snapshot").fetchone()
    feats = json.loads(row["features_json"])
    assert row["pipeline_version"] == 2
    assert feats["unique_bc_buyers"] == 42
    assert feats["verdict"] == read.verdict


def test_structural_read_launch_slot_snipe_factor():
    from src.strategy.rules import structural_read
    r = structural_read({"launch_slot_snipe_count": 4})
    assert any("launch slot" in f for f in r.dominant_factors)
    assert not any("launch slot" in f for f in structural_read({"launch_slot_snipe_count": 2}).dominant_factors)


def test_structural_read_leader_consistency_gated():
    from src.strategy.rules import structural_read
    r = structural_read({"funder_leader_consistency": 0.8, "funder_choreography_n": 9})
    assert any("operated ring" in f for f in r.dominant_factors)
    # below the n>=8 gate → no factor
    r2 = structural_read({"funder_leader_consistency": 0.8, "funder_choreography_n": 5})
    assert not any("operated ring" in f for f in r2.dominant_factors)


def test_model_verdict_is_failsafe(monkeypatch):
    """A missing/broken artifact must NEVER break the live pipeline — returns None."""
    from src.strategy import model_verdict
    monkeypatch.setattr(model_verdict, "_cache", None)
    monkeypatch.setattr(model_verdict, "_load_failed", False)
    monkeypatch.setattr(model_verdict, "_ARTIFACT", Path("/nonexistent/model.pkl"))
    assert model_verdict.predict({"team_supply_pct": 10.0}) is None
    # and it must not retry-thrash: the failure is cached
    assert model_verdict._load_failed is True


# ── revealed target — the team's strategy, in behaviour ───────────────────────
# (docs/research/H1..H4 all key off this; docs/TEAM_INTENT.md is the distribution
#  it must reproduce)

def _traj(pts, team_ts):
    from src.analyzer.trajectory import compute_trajectory
    return compute_trajectory("M", pts, graduated_at=0, team_first_sell_ts=team_ts)


def test_revealed_target_uses_the_sustain_rule_not_the_raw_max():
    """One spike before the sell is not a target the team 'allowed' — it is a bad
    print. Three prints at 2.0 are; a lone 50.0 is not."""
    pts = [(0, 1.0), (10, 2.0), (20, 2.0), (30, 2.0), (40, 50.0), (60, 0.5)]
    assert _traj(pts, 50).revealed_target_multiple == 2.0


def test_revealed_target_ignores_prints_after_the_team_sells():
    """The crowd's move after the exit is not the team's revealed ambition — 80% of
    2x moves happen through/after team selling (TEAM_INTENT.md)."""
    pts = [(0, 1.0), (10, 1.1), (20, 1.1), (30, 1.1), (100, 9.0), (110, 9.0), (120, 9.0)]
    assert _traj(pts, 50).revealed_target_multiple == 1.1


def test_instant_dumper_reads_one_not_none():
    """Sold into the very first trade: they allowed nothing. That is 1.0, and it must
    not vanish from the distribution — it IS the modal behaviour."""
    pts = [(10, 1.0), (20, 0.4)]
    assert _traj(pts, 10).revealed_target_multiple == 1.0


def test_revealed_target_is_none_without_an_observed_team_exit():
    pts = [(0, 1.0), (10, 3.0), (20, 3.0), (30, 3.0)]
    assert _traj(pts, None).revealed_target_multiple is None
