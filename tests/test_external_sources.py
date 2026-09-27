"""Licence quarantine. These tests are the control; the registry alone is only a document."""

import pytest

from src.common.external_sources import (
    SOURCES, CommercialUseDenied, SourceNotRegistered,
    assert_commercial_ok, provenance, require,
)


def test_unregistered_source_cannot_be_loaded_at_all():
    """A loader pointed at an unknown dataset must refuse, not guess. Silently loading
    an unlicensed source is how the commercial path gets contaminated invisibly."""
    with pytest.raises(SourceNotRegistered):
        require("some_dataset_nobody_checked")


def test_noncommercial_source_is_denied_at_the_sellable_boundary():
    """MELT is CC BY-NC 4.0 and carries exactly the bundle traces we want, which is
    precisely why this has to raise rather than warn."""
    with pytest.raises(CommercialUseDenied):
        assert_commercial_ok("melt")


def test_cc_by_source_is_allowed_commercially():
    assert_commercial_ok("red_cohort")          # CC-BY-4.0, attribution only


def test_unverified_licence_defaults_to_denied():
    """SolRPDS has no verified licence, so it must fail closed — 'can't verify' is
    never 'safe'."""
    assert SOURCES["solrpds"].licence == "UNVERIFIED"
    with pytest.raises(CommercialUseDenied):
        assert_commercial_ok("solrpds")


def test_every_registered_source_records_its_era():
    """Era mismatch decides whether a source may augment training or only validate the
    detector — MELT predates our population by 14 months."""
    for key, src in SOURCES.items():
        assert src.era, f"{key} has no era recorded"


def test_provenance_tag_carries_the_licence_and_commercial_flag():
    p = provenance("melt")
    assert p["source"] == "melt"
    assert p["commercial"] is False
    assert "NC" in p["licence"]
