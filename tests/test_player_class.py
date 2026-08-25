"""Player taxonomy — the leak rule and the partition are what make it trustworthy."""

import sqlite3

import numpy as np
import pytest

from src.analyzer.player_class import (
    FEATURES, MIN_COINS_FINGERPRINT, fingerprints_asof, fit_taxonomy,
)


def _db():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript("""
        CREATE TABLE graduation_events (token_mint TEXT, graduated_at INT);
        CREATE TABLE bc_accumulation (token_mint TEXT, wallet_address TEXT,
            first_buy_offset_s REAL, total_sol_in REAL, accumulation_style TEXT);
        CREATE TABLE post_grad_swaps (token_mint TEXT, wallet_address TEXT, side TEXT,
            token_amount REAL, ts INT);
    """)
    return c


def test_exit_order_is_never_a_clustering_input():
    """It exists only for known team members (17% coverage), so clustering on it would
    smuggle the answer in. It is held out to validate, not to fit."""
    assert "avg_exit_order" not in FEATURES
    assert "pnl_proxy" not in FEATURES          # ditto — an outcome, not a behaviour


def test_fingerprints_ignore_coins_at_or_after_the_cutoff():
    """THE LEAK RULE. wallet_behavior is current-state; this recomputation exists purely
    so a past coin is never classified using its own future."""
    c = _db()
    for i, ts in enumerate([100, 200, 300, 9000, 9100, 9200]):
        c.execute("INSERT INTO graduation_events VALUES (?,?)", (f"M{i}", ts))
        c.execute("INSERT INTO bc_accumulation VALUES (?,?,?,?,?)",
                  (f"M{i}", "W", 10.0, 1.0, "sniped"))
    before = fingerprints_asof(c, 1000)
    assert "W" in before                      # 3 pre-cutoff coins meets the gate
    assert before["W"]["n_coins"] == 3         # the 3 post-cutoff coins are invisible
    after = fingerprints_asof(c, 99999)
    assert after["W"]["n_coins"] == 6


def test_noise_gate_excludes_wallets_below_the_coin_minimum():
    c = _db()
    for i in range(MIN_COINS_FINGERPRINT - 1):
        c.execute("INSERT INTO graduation_events VALUES (?,?)", (f"M{i}", 10))
        c.execute("INSERT INTO bc_accumulation VALUES (?,?,?,?,?)",
                  (f"M{i}", "W", 5.0, 1.0, "gradual"))
    assert fingerprints_asof(c, 1000) == {}


def test_sniper_rate_uses_the_same_definition_as_wallet_behavior():
    """style='sniped' OR first-buy offset < 120s — matching the existing module, so the
    two cannot silently diverge."""
    c = _db()
    for i, off in enumerate([5.0, 5000.0, 7.0]):
        c.execute("INSERT INTO graduation_events VALUES (?,?)", (f"M{i}", 10))
        c.execute("INSERT INTO bc_accumulation VALUES (?,?,?,?,?)",
                  (f"M{i}", "W", off, 1.0, "gradual"))
    fp = fingerprints_asof(c, 1000)
    assert fp["W"]["sniper_rate"] == pytest.approx(2 / 3)


def test_one_shot_exit_fraction_is_one_for_a_single_sell():
    c = _db()
    for i in range(3):
        c.execute("INSERT INTO graduation_events VALUES (?,?)", (f"M{i}", 10))
        c.execute("INSERT INTO bc_accumulation VALUES (?,?,?,?,?)",
                  (f"M{i}", "W", 5.0, 1.0, "sniped"))
        c.execute("INSERT INTO post_grad_swaps VALUES (?,?,?,?,?)",
                  (f"M{i}", "W", "sell", 100.0, 60))
    assert fingerprints_asof(c, 1000)["W"]["exit_one_shot_frac"] == pytest.approx(1.0)


def test_clusters_partition_the_fingerprinted_wallets():
    """Every fingerprinted wallet gets exactly one label."""
    rng = np.random.default_rng(0)
    fp = {f"W{i}": {f: float(rng.random()) for f in FEATURES} | {"n_coins": 3}
          for i in range(400)}
    tax = fit_taxonomy(fp, k_range=(3, 5))
    assert set(tax.labels) == set(fp)
    assert len(set(tax.labels.values())) == tax.k
    assert all(tax.labels[w] in tax.names for w in fp)


# ── recurrence taxonomy — the partition that overturned #26 ───────────────────

def test_recurrence_bands_are_ordered_and_total():
    from src.analyzer.player_class import recurrence_class
    assert recurrence_class(0) == "transient"        # leave-one-out can reach 0
    assert recurrence_class(1) == "transient"
    assert recurrence_class(2) == "occasional"
    assert recurrence_class(4) == "occasional"
    assert recurrence_class(5) == "frequent"
    assert recurrence_class(19) == "frequent"
    assert recurrence_class(20) == "infrastructure"
    assert recurrence_class(276) == "infrastructure"


def test_every_count_lands_in_exactly_one_class():
    from src.analyzer.player_class import recurrence_class
    names = {recurrence_class(n) for n in range(0, 400)}
    assert names == {"transient", "occasional", "frequent", "infrastructure"}
