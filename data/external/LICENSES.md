# External data sources — licence registry

**Every external source must have a row here before a loader will touch it.**
`src/common/external_sources.py` refuses to load a source that is not registered, and
tags every derived row with its provenance. Retrofitting provenance is the one thing that
cannot be done later, which is why this file exists before any data does.

The column that decides everything is **COMMERCIAL**. Anything derived from a
`commercial: no` source may inform INTERNAL research and must never reach a sellable
artefact — a data product, a paid feed, or a signal sold to anyone.

All licences below were verified from the source itself on 2026-09-27, not from a paper
abstract or a search result. Two of the three turned out differently from what the
secondary descriptions claimed.

| source | licence | COMMERCIAL | what it actually contains |
|---|---|---|---|
| **RED-COHORT-2026-v1** v2.0.0 | CC-BY-4.0 (data) / MIT (code) | **YES**, with attribution | results, figures, protocol, matched-pair indices. **NO wallet or token addresses** |
| **MELT / MemeTrans** | **CC BY-NC 4.0** | **NO — NonCommercial** | 41,470 launches Dec 2024–Mar 2025; bundle traces linking accounts under one entity |
| **SolRPDS** | unverified | **NO** until verified | Solana rug-pull dataset 2021–2024. Not yet examined |

---

## RED-COHORT-2026-v1 — usable commercially, but not for what we wanted

Zenodo concept DOI `10.5281/zenodo.20978741` (v2.0.0 = `10.5281/zenodo.22947247`),
arXiv 2607.02795. Arati Uday Kamat. CC-BY-4.0 for data, MIT for the `.py` files.

**It cannot answer our recall question.** Its own README states: *"It contains no wallet
or token address"* and *"does not redistribute the six wallet-keyed input files or the
cohort catalogue"*. The 1,012-cohort catalogue described in secondary sources is NOT in
the public archive.

**What it is worth reading for instead** — independent corroboration of our own results,
by someone who hit the same class of problem:

- versions 1.0.0–1.1.1 reported a **+130.9%** buyer-flow lift and a "contamination-adjusted"
  +16.1%. Both **withdrawn** — *"came from an earlier design that did not identify the
  quantity of interest. They should not be cited."*
- an unpublished re-implementation omitted two eligibility rules and produced **−0.889**
- the corrected, preregistered estimate is **+0.308** additional non-cohort buyer wallets
  per launch [+0.157, +0.480], Rosenbaum Γ* = 1.58

A headline of +130.9% collapsing to a third of one wallet, via a sign-flipped intermediate,
is the same arc as this project's #26→#27 and #30. Their preregistration and amendment
documents are a useful external check on our own discipline.

## MELT — has exactly what we need, and is NonCommercial

arXiv 2602.13480, `github.com/git-disl/MELT` (renamed from MemeTrans). Sihao Hu.
**Creative Commons Attribution-NonCommercial 4.0** — stated in both `LICENSE` and README.

It genuinely carries the thing RED-COHORT withholds: `bundle.zip`, *"Bundle trace data"*,
linking accounts controlled by one entity across 41,470 launches. That is the common-control
ground truth our membership gate has never been tested against at scale (#31 measured recall
on n=57).

**Two hard constraints:**

1. **NonCommercial.** Under the quarantine rule, MELT may inform internal validation of the
   detector and must never touch a sellable artefact. Every derived row carries
   `source='melt'` so contamination can be disproved rather than argued about.
2. **Different era.** MELT covers **December 2024 – March 2025**; our population is
   May–August 2026, after Mayhem mode existed. So MELT validates the DETECTOR and must
   never augment the training population — the classic-vs-Mayhem discipline in
   `eval._common.load_samples(platforms=...)` applies unchanged.

Distribution is via Google Drive links in the repo README (raw transactions are >1TB and
not redistributed). Downloading is a deliberate act, not an automated one.

**Worth noting for calibration:** MELT's own published model results are AUCs of
**0.546–0.574** (the numbers are in their `results/*.csv` filenames). An independent group
with 41k launches and 122 features lands just above a coin flip — consistent with this
project's nine failed attempts at prediction, and a useful sanity check on ambition.

## SolRPDS — not yet examined

arXiv 2504.07132. Listed in `docs/RESEARCH_PLAN.md` Phase 1. Licence unverified, so it is
`commercial: no` by default and no loader may touch it until a row above says otherwise.
