"""Who is actually playing — a hybrid rules+clustering taxonomy of tape participants.

WHY THIS EXISTS. NEGATIVE_RESULTS #26 concluded the tape "is not a game" using three
booleans (is_team/is_sniper/is_smart_money) and a residual "crowd" that was 96.87% of
trades. Measured afterwards, that residual was not the crowd: wallets appearing on 5+
coins are 6.5% of it but carry 42.8% of all trades, and one appears on 276 coins. So the
best-response tests were largely asking "does the team respond to BOTS".

That is attenuation bias with a mechanism: if retail follows the team and arbitrage bots
fade it, a mixture of the two averages to zero. A null obtained that way is an artifact
of the partition, not a fact about the market.

METHOD, following the on-chain classification literature (Meiklejohn-style entity
clustering; behavioural-tier/microstructure-signature work; MELT): GROUP BY BEHAVIOUR
AND LABEL THE CLUSTERS AFTERWARDS — do not impose the taxonomy up front. Rules are used
only where the definition is unambiguous and auditable; everything genuinely ambiguous
is clustered.

  excluded   pool/curve/program accounts and CEX hot wallets (measured at 0 in this
             tape already — the rule is a guard, not a fix)
  transient  seen on exactly ONE coin in the window. ~66% of wallets, and the only
             defensible "retail" class. A real class, not a failure to classify.
  c0..cK     discovered behavioural clusters over recurring wallets

THE LEAK THIS MODULE REFUSES TO TAKE. `wallet_behavior` is a CURRENT-STATE table (it
carries only last_updated), so classifying a past coin from it injects post-graduation
outcomes — V5_DESIGN's documented burn class. Fingerprints here are therefore recomputed
AS-OF a cutoff from coins that graduated strictly earlier. Same feature definitions as
wallet_behavior.py, different and safe provenance.

`avg_exit_order` is deliberately NOT a clustering input: it exists only for wallets
already known to be team members (17% coverage), so clustering on it would smuggle the
answer in. It is held out to VALIDATE the clusters instead.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

# well-populated subset of the wallet_behavior vector (>=76% each); see the module
# docstring for why avg_exit_order is excluded
# NOTE: `pct_sniped` was removed after the first fit — it was computed identically to
# `sniper_rate` (both sniped/n), so it double-weighted sniping in every distance.
FEATURES = ("sniper_rate", "avg_first_buy_offset_s", "cv_buy_size",
            "avg_buy_size_sol", "exit_one_shot_frac", "avg_hold_duration_s")

SNIPER_OFFSET_S = 120.0     # matches wallet_behavior.py's sniper_rate definition
MIN_COINS_RECURRING = 2     # 1 coin == transient; 2+ is eligible for clustering
MIN_COINS_FINGERPRINT = 3   # matches wallet_behavior's n_coins_bc >= 3 noise gate


@dataclass
class Taxonomy:
    labels: dict            # wallet -> class name
    centroids: np.ndarray
    names: list
    mu: np.ndarray
    sd: np.ndarray
    silhouette: float
    k: int

    def classify(self, wallet: str) -> str:
        return self.labels.get(wallet, "transient")


def fingerprints_asof(conn, before_ts: int) -> dict:
    """Per-wallet behavioural fingerprint from coins graduating STRICTLY BEFORE cutoff.

    Bulk, not per-wallet — wallet_behavior.py queries one address at a time, which is
    fine at its call site and far too slow here."""
    acc: dict = {}

    for r in conn.execute(
        """SELECT ba.wallet_address w, ba.first_buy_offset_s off, ba.total_sol_in sol,
                  ba.accumulation_style st, ba.token_mint m
           FROM bc_accumulation ba
           JOIN graduation_events ge ON ge.token_mint = ba.token_mint
           WHERE ge.graduated_at < ?""", (before_ts,)):
        d = acc.setdefault(r["w"], {"off": [], "sol": [], "sniped": 0, "n": 0,
                                    "coins": set(), "hold": [], "oneshot": []})
        d["coins"].add(r["m"])
        d["n"] += 1
        if r["off"] is not None:
            d["off"].append(float(r["off"]))
        if r["sol"] is not None:
            d["sol"].append(float(r["sol"]))
        if r["st"] == "sniped" or (r["off"] is not None and float(r["off"]) < SNIPER_OFFSET_S):
            d["sniped"] += 1

    # exit behaviour: one-shot-ness and hold duration, same definitions as wallet_behavior
    cur = conn.execute(
        """SELECT p.wallet_address w, p.token_mint m, p.token_amount amt, p.ts ts,
                  ge.graduated_at g
           FROM post_grad_swaps p
           JOIN graduation_events ge ON ge.token_mint = p.token_mint
           WHERE p.side = 'sell' AND ge.graduated_at < ?
           ORDER BY p.wallet_address, p.token_mint, p.ts""", (before_ts,))
    cur_w = cur_m = None
    sells: list = []

    def _flush():
        if not cur_w or not sells:
            return
        d = acc.get(cur_w)
        if d is None:
            return
        tot = sum(s[0] for s in sells)
        if tot > 0:
            d["oneshot"].append(max(s[0] for s in sells) / tot)
        d["hold"].append(float(sells[0][1]))

    for r in cur:
        if (r["w"], r["m"]) != (cur_w, cur_m):
            _flush()
            cur_w, cur_m, sells = r["w"], r["m"], []
        sells.append((float(r["amt"] or 0.0), (r["ts"] or 0) - (r["g"] or 0)))
    _flush()

    out = {}
    for w, d in acc.items():
        n_coins = len(d["coins"])
        if n_coins < MIN_COINS_FINGERPRINT:
            continue
        sol = d["sol"]
        mean_sol = float(np.mean(sol)) if sol else 0.0
        out[w] = {
            "n_coins": n_coins,
            "sniper_rate": d["sniped"] / max(d["n"], 1),
            "avg_first_buy_offset_s": float(np.mean(d["off"])) if d["off"] else 0.0,
            "avg_buy_size_sol": mean_sol,
            "cv_buy_size": (float(np.std(sol)) / mean_sol) if mean_sol > 0 else 0.0,
            "exit_one_shot_frac": float(np.mean(d["oneshot"])) if d["oneshot"] else 1.0,
            "avg_hold_duration_s": float(np.mean(d["hold"])) if d["hold"] else 0.0,
        }
    return out


def _matrix(fp: dict):
    ws = sorted(fp)
    X = np.array([[fp[w][f] for f in FEATURES] for w in ws], dtype=float)
    # log-compress the heavy-tailed columns before standardising, or one whale's buy
    # size dominates every distance and the clustering degenerates to "big vs small"
    for j, f in enumerate(FEATURES):
        if f in ("avg_buy_size_sol", "avg_hold_duration_s", "avg_first_buy_offset_s"):
            X[:, j] = np.log1p(np.clip(X[:, j], 0, None))
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1.0
    return ws, (X - mu) / sd, mu, sd


def fit_taxonomy(fp: dict, k_range=(3, 9), seed: int = 0, sample: int = 20000) -> Taxonomy:
    """k-means over the recurring wallets, k chosen by silhouette; labels post-hoc."""
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_score

    ws, X, mu, sd = _matrix(fp)
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(X), min(sample, len(X)), replace=False)

    best = None
    for k in range(*k_range):
        km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(X[idx])
        s = float(silhouette_score(X[idx], km.labels_, sample_size=min(5000, len(idx)),
                                   random_state=seed))
        if best is None or s > best[0]:
            best = (s, k, km)
    sil, k, km = best

    assign = km.predict(X)
    names = _name_clusters(km.cluster_centers_)
    labels = {w: names[a] for w, a in zip(ws, assign)}
    return Taxonomy(labels=labels, centroids=km.cluster_centers_, names=names,
                    mu=mu, sd=sd, silhouette=sil, k=k)


def _name_clusters(centroids: np.ndarray) -> list:
    """Descriptive name from the strongest standardised deviation, plus the index.

    The index is kept because an auto-generated name is a convenience, not a claim —
    the centroid table in the docs is what a reader should judge."""
    out = []
    for i, c in enumerate(centroids):
        j = int(np.argmax(np.abs(c)))
        direction = "hi" if c[j] > 0 else "lo"
        out.append(f"c{i}_{direction}_{FEATURES[j].replace('avg_', '').replace('_s', '')}")
    return out


# ── RECURRENCE TAXONOMY ───────────────────────────────────────────────────────
# The behavioural clustering above needs a fingerprint window, and bc_accumulation's
# coverage is concentrated in a few recent weeks, so a strict temporal holdout leaves a
# ~5-day test window. This taxonomy needs no window at all.
#
# It splits players on the one fact that is both leak-free and directly targets the
# measured contamination: HOW MANY OTHER COINS has this wallet traded? A genuine retail
# buyer appears once. The wallets carrying 42.8% of all trades appear on 5+, and one
# appears on 276 — that is infrastructure, and lumping it in with retail is what
# attenuated NEGATIVE_RESULTS #26 toward null.
#
# LEAVE-ONE-OUT BY CONSTRUCTION: the count for coin X excludes coin X, so a wallet is
# never classified using the coin it is being measured on. No cutoff date, no
# current-state table, nothing to leak.

RECURRENCE_BANDS = ((1, "transient"), (4, "occasional"), (19, "frequent"))


def recurrence_class(n_other_coins: int) -> str:
    """Class from the number of OTHER coins this wallet traded (excludes the current)."""
    for hi, name in RECURRENCE_BANDS:
        if n_other_coins <= hi:
            return name
    return "infrastructure"


def coin_counts(conn, mints=None) -> dict:
    """wallet -> number of distinct coins traded, over the whole post-grad tape."""
    q = "SELECT wallet_address w, COUNT(DISTINCT token_mint) k FROM post_grad_swaps"
    args = ()
    if mints:
        q += f" WHERE token_mint IN ({','.join('?' * len(mints))})"
        args = tuple(mints)
    return {r["w"]: r["k"] for r in conn.execute(q + " GROUP BY wallet_address", args)}
