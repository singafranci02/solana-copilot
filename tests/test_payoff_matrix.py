"""Payoff arithmetic. Conservation is the property that makes the table trustworthy."""

from eval.payoff_matrix import coin_payoffs


def _t(side, w, sol, tokens=0.0, price=1.0, team=0):
    return {"side": side, "w": w, "sol": sol, "tokens": tokens,
            "price": price, "is_team": team}


def test_realised_pnl_is_sells_minus_buys():
    tape = [_t("buy", "A", 10.0), _t("sell", "A", 15.0)]
    pnl, _ = coin_payoffs(tape, {}, {"A": 1}, "M", realised_only=True)
    assert pnl["transient"] == 5.0


def test_a_loser_reads_negative():
    tape = [_t("buy", "A", 10.0), _t("sell", "A", 3.0)]
    pnl, _ = coin_payoffs(tape, {}, {"A": 1}, "M", realised_only=True)
    assert pnl["transient"] == -7.0


def test_bonding_curve_cost_is_subtracted():
    """THE TRAP. A team member accumulates pre-graduation, so the tape shows only sells.
    Without the bc_accumulation leg they read as infinitely profitable."""
    tape = [_t("sell", "T", 40.0, team=1)]
    without = coin_payoffs(tape, {}, {"T": 1}, "M", realised_only=True)[0]["team"]
    with_cost = coin_payoffs(tape, {"T": 25.0}, {"T": 1}, "M", realised_only=True)[0]["team"]
    assert without == 40.0          # the wrong answer
    assert with_cost == 15.0        # the right one


def test_conservation_of_post_graduation_flows():
    """THE GATE. Post-grad flows must balance EXACTLY: every SOL a participant gains
    came out of the pool. Checked on post-grad flows alone — the curve leg is a
    different era and mixing the two is what broke the first version by 1,645 SOL."""
    tape = [_t("buy", "A", 10.0), _t("buy", "B", 6.0),
            _t("sell", "T", 12.0, team=1), _t("sell", "A", 1.0)]
    counts = {"A": 1, "B": 30, "T": 1}
    _, residual = coin_payoffs(tape, {}, counts, "M", realised_only=True)
    assert abs(residual) < 1e-9


def test_curve_cost_does_not_disturb_the_post_grad_identity():
    """The curve leg changes PnL but must leave the conservation residual at zero."""
    tape = [_t("buy", "A", 10.0), _t("sell", "T", 12.0, team=1)]
    counts = {"A": 1, "T": 1}
    pnl, residual = coin_payoffs(tape, {"T": 25.0}, counts, "M", realised_only=True)
    assert abs(residual) < 1e-9
    assert pnl["team"] == -13.0


def test_curve_buyers_absent_from_the_tape_are_not_dropped():
    """INVISIBLE LOSERS. A wallet that bought the curve and never traded again has no
    recurrence class; dropping it would delete a population of losers and flatter
    every other class."""
    tape = [_t("buy", "A", 1.0)]
    pnl, _ = coin_payoffs(tape, {"GHOST": 8.0}, {"A": 1}, "M", realised_only=True)
    assert pnl["bc_only"] == -8.0


def test_classes_separate_by_recurrence_and_team_wins_precedence():
    tape = [_t("buy", "A", 1.0), _t("buy", "B", 1.0),
            _t("buy", "C", 1.0), _t("buy", "T", 1.0, team=1)]
    counts = {"A": 1, "B": 6, "C": 40, "T": 99}
    pnl, _ = coin_payoffs(tape, {}, counts, "M", realised_only=True)
    assert set(pnl) == {"transient", "frequent", "infrastructure", "team"}
    assert pnl["team"] == -1.0      # T is team despite 99 coins


def test_marking_the_remainder_never_exceeds_the_gross_value():
    """Impact haircut: you cannot sell a position at the last print."""
    tape = [_t("buy", "A", 1.0, tokens=100.0, price=2.0)]
    marked = coin_payoffs(tape, {}, {"A": 1}, "M", realised_only=False)[0]["transient"]
    realised = coin_payoffs(tape, {}, {"A": 1}, "M", realised_only=True)[0]["transient"]
    gross = 100.0 * 2.0
    assert realised == -1.0
    assert realised < marked < realised + gross
