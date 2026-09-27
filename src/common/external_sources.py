"""Licence quarantine for external datasets. The registry is enforced, not advisory.

WHY THIS EXISTS BEFORE ANY DATA DOES. The owner may sell a data product or a signal
later. Some public datasets permit that and some forbid it, and the difference is not
visible once rows are merged — you cannot reconstruct afterwards which derived number
touched a NonCommercial source. Provenance is the one thing that genuinely cannot be
retrofitted, so the guard ships before the first loader.

The rule: a source not registered in data/external/LICENSES.md cannot be loaded at all,
and anything derived from a `commercial=False` source may inform INTERNAL research while
never reaching a sellable artefact.

This is not hypothetical. Verified from the sources themselves on 2026-09-27:

  RED-COHORT  CC-BY-4.0    commercial OK   -- but contains no wallet or token address,
                                              so it cannot answer what we wanted it for
  MELT        CC BY-NC 4.0 NONCOMMERCIAL   -- and it DOES carry the bundle traces we
                                              need, which is exactly the awkward case
                                              this module exists to handle

Both secondary descriptions were wrong about one of those, which is the other reason the
registry records what was verified rather than what a paper abstract claimed.
"""

from __future__ import annotations

from dataclasses import dataclass

REGISTRY_DOC = "data/external/LICENSES.md"


@dataclass(frozen=True)
class ExternalSource:
    key: str
    name: str
    licence: str
    commercial: bool          # may anything derived from this be SOLD?
    era: str                  # population window — mismatch decides how it may be used
    notes: str


SOURCES: dict[str, ExternalSource] = {
    "red_cohort": ExternalSource(
        key="red_cohort",
        name="RED-COHORT-2026-v1 v2.0.0 (Kamat)",
        licence="CC-BY-4.0 (data) / MIT (code)",
        commercial=True,
        era="2026",
        notes="Results and protocol only — contains NO wallet or token address. "
              "Cannot supply common-control labels; value is corroboration and method.",
    ),
    "melt": ExternalSource(
        key="melt",
        name="MELT / MemeTrans (Hu)",
        licence="CC BY-NC 4.0",
        commercial=False,
        era="2024-12..2025-03",
        notes="Carries bundle traces linking accounts under one entity. NonCommercial, "
              "and 14 months before our population — validates the DETECTOR only, "
              "never augments the training set.",
    ),
    "solrpds": ExternalSource(
        key="solrpds",
        name="SolRPDS",
        licence="UNVERIFIED",
        commercial=False,
        era="2021..2024",
        notes="Not yet examined. Denied until a verified licence row exists.",
    ),
}


class SourceNotRegistered(RuntimeError):
    """Raised when a loader is pointed at a source with no licence row."""


class CommercialUseDenied(RuntimeError):
    """Raised when a NonCommercial source is about to reach a sellable artefact."""


def require(key: str) -> ExternalSource:
    """Resolve a source, or refuse. A loader calls this before reading anything."""
    src = SOURCES.get(key)
    if src is None:
        raise SourceNotRegistered(
            f"'{key}' has no licence row. Add it to {REGISTRY_DOC} with a VERIFIED "
            f"licence before loading it — registered sources: {sorted(SOURCES)}")
    return src


def assert_commercial_ok(key: str) -> None:
    """Gate for anything that will be sold. Call it at the artefact boundary.

    Deliberately raises rather than warning: a warning in a log is not a control, and
    the failure it guards against is invisible after the fact."""
    src = require(key)
    if not src.commercial:
        raise CommercialUseDenied(
            f"{src.name} is {src.licence} — derived output may NOT be sold. "
            f"Internal research only. See {REGISTRY_DOC}.")


def provenance(key: str) -> dict:
    """Tag to attach to every derived row, so contamination can be DISPROVED."""
    src = require(key)
    return {"source": src.key, "licence": src.licence,
            "commercial": src.commercial, "era": src.era}
