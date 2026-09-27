"""The measured impact curve — a cost model, so the invariants are about direction."""

import sqlite3

import pytest

from src.analyzer.follow_return import returns_from_rows
from src.analyzer.impact import (
    FIT_MAX_SOL, buy_impact, extrapolated, round_trip_factor, sell_impact,
)


def test_zero_size_costs_nothing():
    """size 0 is the historical mid-price fill; every stored row assumes it."""
    assert buy_impact(0) == 0.0
    assert sell_impact(0) == 0.0
    assert round_trip_factor(0) == 1.0


def test_impact_grows_with_size_but_sub_linearly():
    """Measured exponents are 0.693 (buy) / 0.477 (sell): doubling size must cost
    more, but strictly less than double."""
    for f in (buy_impact, sell_impact):
        assert f(2.0) > f(1.0)
        assert f(2.0) < 2 * f(1.0)


def test_selling_costs_more_than_buying_at_tradeable_sizes():
    """A one-sided, sell-dominated tape — this asymmetry is the measurement, not a
    modelling choice, and an inversion means the fit was overwritten wrongly."""
    for s in (0.1, 0.5, 1.0, 2.0):
        assert sell_impact(s) > buy_impact(s)


def test_round_trip_factor_is_a_penalty_never_a_bonus():
    prev = 1.0
    for s in (0.25, 0.5, 1.0, 2.0, 5.0):
        f = round_trip_factor(s)
        assert 0 < f < 1
        assert f < prev          # strictly worse with size
        prev = f


def test_extrapolation_is_flagged_past_the_fitted_range():
    assert not extrapolated(FIT_MAX_SOL)
    assert extrapolated(FIT_MAX_SOL + 0.01)


def _tape(n=40, px=1.0):
    """A flat tape: no take-profit is reachable, so the exit is the deadline fill."""
    return [{"ts": 100 + i, "side": "buy" if i == 0 else "sell", "px": px,
             "is_team": 1 if i == 0 else 0, "wa": "W"} for i in range(n)] + \
           [{"ts": 100 + 600 + i, "side": "sell", "px": px, "is_team": 0, "wa": "X"}
            for i in range(10)]


def test_size_zero_reproduces_the_mid_fill_exactly():
    """The refactor must be behaviour-preserving at size 0, or every stored
    wallet_follow_returns row silently changes meaning."""
    rows = _tape()
    assert returns_from_rows(rows, 0.0) == returns_from_rows(rows)


def test_a_sized_order_returns_strictly_less_on_the_same_tape():
    rows = _tape()
    base = returns_from_rows(rows, 0.0)
    sized = returns_from_rows(rows, 2.0)
    assert base and sized
    assert sized[0][2] < base[0][2]
