"""Evidence tiers. The fanout cap and the purity property are what keep this honest."""

from src.analyzer.team_evidence import (
    MAX_FUNDER_FANOUT, TIER_A, TIER_B, TIER_C, TIERS, assign_tiers,
)


def _m(w, **ev):
    return {"wallet": w, "evidence": ev}


def test_same_funding_transaction_is_proof_not_inference():
    """Two wallets paid by ONE transaction are one entity. This is the only signal here
    that owes nothing to how anyone traded — it is what breaks the circular validation."""
    members = [_m("A"), _m("B"), _m("C")]
    funding = {"A": ("F", "TX1"), "B": ("F", "TX1"), "C": ("G", "TX2")}
    t = assign_tiers(members, funding, {"F": 2, "G": 1})
    assert t["A"] == TIER_A and t["B"] == TIER_A
    assert t["C"] != TIER_A          # alone in its tx — no proof of anything


def test_creator_funded_is_proven():
    t = assign_tiers([_m("A", funding="creator_linked")], {}, {})
    assert t["A"] == TIER_A


def test_high_fanout_funder_is_demoted_not_trusted():
    """THE CAP. shared_funder links 53.3% of traced wallets; a funder paying hundreds is
    a service. Without this, B_STRONG would swallow half the population."""
    members = [_m("A", funding="shared_funder")]
    small = assign_tiers(members, {"A": ("F", None)}, {"F": MAX_FUNDER_FANOUT})
    big = assign_tiers(members, {"A": ("F", None)}, {"F": MAX_FUNDER_FANOUT + 1})
    assert small["A"] == TIER_B
    assert big["A"] == TIER_C


def test_bundle_edge_is_strong_but_not_proof():
    t = assign_tiers([_m("A", coord_edges=["same_slot_real"])], {}, {})
    assert t["A"] == TIER_B


def test_weak_edges_do_not_promote():
    """buy_size / lockstep / behavioural are similarity, not common control."""
    t = assign_tiers([_m("A", coord_edges=["buy_size", "lockstep_sell", "behavioral"])], {}, {})
    assert t["A"] == TIER_C


def test_bought_and_held_alone_is_behavioural():
    """The criterion admitting 78.7% of members lands in the weakest tier."""
    t = assign_tiers([_m("A", overlap=1.0)], {}, {})
    assert t["A"] == TIER_C


def test_tiers_partition_every_member_exactly_once():
    members = [_m("A", funding="creator_linked"), _m("B", coord_edges=["funder"]),
               _m("C", overlap=1.0), _m("D")]
    t = assign_tiers(members, {}, {})
    assert set(t) == {"A", "B", "C", "D"}
    assert all(v in TIERS for v in t.values())


def test_assignment_is_pure():
    """Same inputs, same tiers — it must be re-derivable from frozen evidence."""
    members = [_m("A", funding="shared_funder"), _m("B", coord_edges=["same_slot_real"])]
    f, fo = {"A": ("F", "T")}, {"F": 3}
    assert assign_tiers(members, f, fo) == assign_tiers(members, f, fo)
