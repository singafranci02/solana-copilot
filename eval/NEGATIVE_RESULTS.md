# Negative results

Things we tested, that did not work, and must not be quietly retried. Each one cost
real time; the point of writing them down is that they only cost it once.

---

## 1. The 10× pump is not predictable. From anything we have.

**Hypothesis:** graduation structure can't see the pump because the pump is a *crowd*
phenomenon, and the crowd hasn't arrived yet at T+0. Measure the crowd 5 minutes later
(order flow: distinct wallets, arrival acceleration, retail net inflow) and the 10×
becomes predictable.

**Result: FAILED. Twice, independently.**

| predicting `reached_10x` from | ROC | note |
|---|---|---|
| structure @ graduation (T+0) | **0.583** | coin flip |
| early order flow @ T+5min | 0.746 | ⚠️ **LEAKY — not a result** |
| early flow, `price_run` removed | 0.623 | |
| early flow, only 10× still FUTURE at T+5m | 0.592 | |
| early flow, **both corrections** | **0.517** | coin flip |

**The trap, in detail.** The first pass looked like a win (ROC 0.746, top-5% picks 10×
44% of the time, a 5.7× lift). It was not. `price_run` = peak/first *within the window*,
and **36% of coins that reached 10× did so inside the first 5 minutes** — so for a third
of the positives the feature literally contained the label. The model had learned
"is it already at 10×?", which is a question with no value: by the time it fires, the
move is in the price.

This is the exact failure the north star warns about — **detection, not discrimination.**
A pump detector that only lights up once the pump is visible is a chart with extra steps.

**The two corrections that expose it:**
1. drop `price_run` (kills the direct label channel),
2. drop the coins already at 10× by minute 5 (asks the only question worth asking:
   *will it 10× from HERE?*).

Apply both and it is 0.517. There is no signal.

**Therefore: never add a moon/10× head to `early_attention.py`.** The docstring says so;
this is why.

---

## 2. …which also settles the social/attention layer. Don't build it.

The standing plan was a Twitter/Telegram follower-velocity layer, on the theory that
attention drives pumps and we weren't measuring attention.

We *are* measuring attention — better than any social API can. Crowd arrival in the order
flow (`n_wallets`, `accel`, `new_wallet_rate`, `retail_net_sol`) is attention that has
already **converted into money**: direct, unfakeable, free, no API key, no rate limit.
Follower counts are a lagging, botted, gameable *proxy* for it.

The direct measurement does not predict the pump (§1). Paying for a worse proxy of a
quantity that already failed is not a plan, it's a purchase. **Deferred indefinitely**,
and it needs a new argument — not a new vendor — to come back.

---

## 3. Network topology of the buyer graph adds nothing.

Freeman centralization, average degree, clustering coefficient, Louvain community counts,
rebuilt point-in-time from same-slot co-buys / shared funders / near-identical buy sizes.

Topology **alone** predicts rug at ROC 0.78–0.80 — genuinely informative. But added to the
existing feature set it moves the model **not at all**. It is *redundant*, not useless:
the coordination engine and funder-reputation features already carry the same information,
in a form the model can use more directly. Not shipped. See `eval/topology.py`.

---

## 4. Isotonic calibration degrades the rug head.

Under a ~91% base rate, PAV/isotonic has too few negatives to fit against and overfits the
tail: rug ROC **0.804 → 0.752**. **Platt scaling** is what works here (and is what ships).
Don't "upgrade" the calibrator without re-measuring.

---

## What DOES work (for contrast)

The rug is extremely predictable. That is the whole product.

| target | ROC | leak-audited |
|---|---|---|
| team will distribute | **0.937** | ✅ |
| coin will rug | **0.912** | ✅ |
| survives ≥60min, from structure @T+0 | **0.806** | ✅ dropping `price_run` doesn't degrade it |
| survives ≥60min, still-alive coins @T+5m | **0.904** | ✅ top-5% survive **100%** |

The user's own framing was right all along: *"every coin is a rug — it's all about finding
out when the rug is coming."* That question we answer well. The 10× is a different game,
and we have no edge in it.

---

## 5. There is no profitable BUY signal. Not even gated on the models that work.

**Hypothesis (worth testing, and tested properly):** some teams *rug* — they kill the
coin — while others *distribute skillfully*: they push the price down, the coin absorbs
it and recovers. Separate the two, buy the dip after a skillful dump.

**The first half is TRUE.** After a team's first sell, a bounce genuinely exists: 39%
of coins hit a sustained +50% within the hour, and 14% are *higher* an hour later. It
is not a uniform death spiral.

**The second half is FALSE. Every entry rule loses money.**

Buy 5 min after the team's first sell, sell at first sustained +50%, else hold 1h,
3% round-trip costs:

| gate | mean return |
|---|---|
| no gate | **0.885×** (−11.5% per trade) |
| gated: top-10% survival score | 0.822–0.865× |
| gated: top-5% survival score | 0.858–0.983× |

Entering at T+5min post-graduation instead (the natural use of the survival model),
across take-profits of 1.3/1.5/2/3× and gates of top-20/10/5%: **every single cell is
below 1.00.** The most favourable one bootstraps to a 95% CI of **[0.690, 1.063]** —
91% probability the true edge is at or below break-even.

**Why it fails even though the model works.** The survival head is genuinely strong:
top-10% picks survive ≥60min 43% of the time against an 11% base — a real 4× lift.
**Surviving is not the same as going up.** The coins that live simply bleed slower. The
bounce is real but too small and too unreliable to cover fees plus the 55% of trades
that bleed out.

Discrimination is real. Long-side profit is not. Do not rebuild this as a buy signal.

**What this leaves — and it is genuinely valuable.** Invert it. For someone *already
holding*, the team-exit alert is a real exit signal (n=1690):

| | |
|---|---|
| price 1h after the team's first sell (median) | **0.23×** |
| P(you are better off exiting on the alert) | **86%** |
| median value preserved by exiting | **77% of position** |
| P(you'd have gained >20% by holding) | 9% |

The product is **risk and exit**, not entry. Value = losses avoided, not alpha captured.
Say that plainly; anything else is a claim the tape does not support.

---

## 6. Sell *structure* discriminates the bounce — but the payoff geometry still kills the trade.

**Hypothesis:** a team that exits in an orderly ladder (even clips, staggered, then stops)
is distributing, not rugging — and the coin bounces. Buy that, skip the panic dumps.

**The behavioural claim is REAL.** Out-of-time on the 0–15min window (n=940), sell
structure predicts a sustained ≥2× bounce at ROC 0.616, and the hand-built archetype
separates cleanly:

| 0–15min archetype | n | bounce rate | mean return |
|---|---|---|---|
| **ORDERLY** (even clips + team finished + market absorbing) | 68 | **29.4%** | 0.960× |
| PANIC (erratic clips + still selling at the end) | 131 | 24.4% | 0.933× |
| everything else | 741 | 17.9% | 0.858× |

Single strongest reads (low vs high tercile): **fewer team sellers → 29.1% bounce vs
11.3%**; team sells early and stops → 27.9% vs 13.4%.

**The trade is still dead, and this time the reason is arithmetic, not data.**

    when it bounces : you capture  +46%
    when it doesn't : you eat      -41%
    => BREAK-EVEN HIT RATE NEEDED  = 47.1%
    best hit rate any slice reached =  29.4%

The payoff is symmetric-ish while the hit rate caps near 29%. **Even a perfect
sell-structure model would have to more than double the best observed hit rate just to
reach zero.** Better features cannot close a gap this shape.

Letting winners run doesn't rescue it either. A first pass showed "mean 4.26×" — that was
**one 1115× print** (the single-bad-print artifact, for the third time). With executable
fills (robust median entry AND exit), every rule loses: median **0.68×**, P(profit) 8–25%,
and stripping the single best trade drops the mean to 0.79×.

**Kept:** the sell-structure features are excellent *risk* signals (many team sellers =
coin is dead). They feed the exit alarm's severity. They must never feed an entry signal.

---

## 7. "Is it a real project (website/X)?" does not predict anything. It is slightly INVERTED.

The `project_classifier` (heuristics + local LLM, already live) has labeled 265 projects
and 1,830 memes that also have a trajectory:

| | PROJECT | MEME |
|---|---|---|
| survives ≥60min | **16.2%** | **20.1%** |
| reached 10× | 6.0% | 9.7% |
| peak ≥2× | 34.7% | 42.0% |
| median peak | 1.57× | 1.70× |

Real projects do **worse**, not better (z = −1.58 on survival — not significant, but the
point estimate is the wrong way round for the hypothesis, and it is nowhere near a lift).

A deeper LLM agent that visits the site and grades quality/novelty is a *finer* instrument
than this binary label — but it now carries the burden of proof, because the coarse version
shows nothing and if anything leans negative. Memecoins pump *because* they are memes.
Do not build the agent as a signal without first showing quality separates outcomes
*within* the 345 already-labeled projects.

---

## 8. Team prior exit tempo adds nothing on top of existing features.

Hypothesis: gated team members' exit speed on their PREVIOUS coins predicts this
coin's exit (behavioral tempo persistence). Point-in-time safe, 81% coverage.

Alone: ROC 0.605 — the persistence is real. Added to the current feature set:
0.739 → 0.739, exactly zero lift. Funder reputation, team scores and the wallet
graph already carry the operator-history information. Tested before building
(the right order); not shipped.

---

## 9. The 2× entry fails too — even though 2× is common and the selector works.

**Hypothesis (user's, and the most reasonable one yet):** forget the 10×; aim for
sustained ≥2×, which is common. Predict which teams intend to let the coin run, enter
at graduation, exit at 2× before the team decides.

**What's true in it:** sustained 2× happens on **42.9%** of coins. Structure at T+0
predicts it at ROC 0.628 (top decile hits 57.5%, a 1.4× lift, folds stable ±0.015).
Team *intent* is even faintly visible: "team will let it run to 2× before selling"
scores ROC 0.668 (1.9× lift), "to 1.5×" ROC 0.646 (2.2× lift).

**Why it still loses money — honest fills, 3% costs, every variant:**

| top-20% gate, TP 2× | mean | TP hit |
|---|---|---|
| stop −50%, hold 1h | 0.890× | 23% |
| no stop, hold 1h | 0.795× | 26% |
| no stop, hold 4h | 0.735× | 28% |
| no stop, hold **12h** | 0.730× | 29% |

Best cell across all gates/TPs: 0.901×, 95% CI [0.800, 1.010], **96.5% probability the
true edge ≤ break-even**. Break-even needs a ~41% hit; the ceiling is 29%. The gap
between the 57.5% *label* hit and the 29% *executed* hit is path and execution: entry
slippage in a fast open, the 2× must be reachable from YOUR entry with 3 confirming
prints inside the hold, and the losers bleed to 0.23×.

**The mechanism, from the revealed-target data (n=1,801):** the median team's revealed
target is **1.07×** — 69% dump below 1.2×, only 8.6% let it run to 2× before their
first sell. There is no room between entry costs and the team's exit because for two
thirds of teams the plan IS the instant exit. Most 2× moves (43% any vs 8.6% pre-exit)
happen *through* the team's selling, crowd-driven — magnitude remains unpredictable
(see #1).

This is the **fifth** independent falsification of a long-side entry (10×, early
attention, dip-buy, sell-structure, 2×). The long side is closed. The intent heads are
NOT shipped — ROC 0.63–0.67 with negative economics is research, not product.

---

## 10. Short-memory / recency-weighted training: no benefit YET (data too shallow).

Raced expanding-window (current) vs sliding windows (7/14d) vs exponential-decay
sample weights (half-life 3/7/14d) on identical out-of-time folds:

| scheme | rug ROC | team_exit10 ROC |
|---|---|---|
| expanding (current) | 0.860 | 0.733 |
| best decay variant | 0.864 | 0.736 |

Differences are ±0.004 — noise. The labeled v2 dataset spans only ~10 days; there is
no "long ago" to forget. **Not a permanent negative**: re-run this race when the
dataset spans 60+ days (the weekly retrain keeps a log; the drift monitor watches
decay). Until the race shows a real gap, recency weighting is complexity without
benefit. What "learns with time" actually means today: weekly automated retrain
(each one re-derives the alert threshold) + entity-level memory (funder/wallet
reputations), which is already long-memory and now clean.

## 11. (Positive, but not tradeable) Team behavior PERSISTS across coins.

"If a funder's team HELD (no exit ≤1h) on coin k, what happens on coin k+1?"

| | next team holds | next coin survives 1h |
|---|---|---|
| prior team HELD (n=109 funder pairs) | **14.7%** | 18.3% |
| prior team DUMPED (n=1,092) | 8.7% | 11.9% |
| wallet level (n=12,680 pairs) | **15.4% vs 8.6%** (z≈7.6) | ~flat |

Holding teams are ~1.7–1.8× more likely to hold again — real, and wallet-level highly
significant. But the absolute rate is the story: **even proven holders dump their next
coin 85% of the time.** Keep the memory (free — funder_reputation + team_members
already store it), surface it as an annotation ("this team held its last coin — rare"),
but it is NOT a buy signal and (like prior-tempo, #8) almost certainly adds nothing as
a model feature on top of funder reputation. Do not build more than the annotation.

---

## 12. (Drift, not a negative) Classic pump.fun accelerated — survival fell to ~6%.

Measured 2026-08-02 on verified-classic dense coins (n=334): 60-min survival is now
~4-6% (full-tape-only 5.9%), down from the 15.7% of the old MIXED population, and the
median coin collapses at **5.8 min vs 10.5 min** historically. The later half of the
timeline survives just 1.2% (partly recency censoring — recent survivors are still
ungradable while recent deaths are already labeled — but the full-tape number confirms
the level is genuinely ~6%).

This is real market drift toward brutality, NOT a labeling regression (collapse stamps
are sane, single-print artifacts already killed). The survive60 base-rate band floor
was re-anchored 0.06 -> 0.02 to reflect the classic population; the upper bound stays
0.30 as the thin-tape fake-survivor guard. The v5 hazard model is the right instrument
for this regime — a faster market makes the EARLY hazard (first 30s-5min) more, not
less, the whole game.

---

## 13. (Drift cont'd) The legacy v4 heads are aging out — v5 is their replacement.

Second re-anchor in a week (2026-08-05). The market acceleration in #12 propagated into
the fixed-4h-checkpoint heads: distribute ROC rose to ~0.97 (team structure is nearly
deterministic of the 4h outcome in a market that dies in minutes), rug ROC fell to ~0.79
and its calibration can no longer beat a constant (91-97% of coins rug — a saturating
base rate leaves no headroom). VERIFIED not a leak: the blocking single-feature canary
passed (worst = team_supply_pct 0.939 < 0.95, and that IS the thesis, not a leaked label).

Meaning: a 4-hour distribution/rug label on a coin dead at 5.8 min is measuring a corpse
— the same failure mode the project already fixed once by moving from 1h checkpoints to
trajectory labels. The v4 heads are now DIAGNOSTICS, not the product; their audit bands
are allowed to track drift while the blocking guards (single-feature canary, data
integrity, replay fidelity) stay strict. The product is the v5 competing-risks hazard
model, which measures the early window continuously — exactly where a faster market puts
all the signal.

---

## 14. "Buy the dip, but condition on WHO buys the recovery" — the signal is real, the trade still loses.

**Hypothesis (owner's, and a genuinely new variable):** #5 falsified dip-buying after a
team dump, but never asked *who buys it back*. If the TEAM re-accumulates that is a
different animal from random retail catching a knife — so gate the dip trade on buyer
identity.

**The descriptive claim is TRUE.** Entry = 5 min after the team's first sell, buyers
categorised inside that window (n=378 coins, robust prices, no look-ahead):

| buyer signal (top vs bottom quartile) | median forward peak | P(reaches 2x) |
|---|---|---|
| **team buys back** | 1.22x vs 1.13x | **26% vs 16%** |
| team share of buy SOL | 1.17x vs 1.13x | 18% vs 16% |
| OTHER teams' wallets buying | 1.19x vs 1.10x | 16% vs 15% |

So team re-accumulation genuinely marks a fatter right tail (~1.6x lift on P(2x)).
Other teams' wallets buying carries NO signal — that part of the hypothesis is dead.

**The trade is still unprofitable, and gating makes the typical outcome WORSE:**

    buy 5min after team's first sell, TP at sustained 2x, 30min cap, 3% costs
      no gate            mean 0.801x   median 0.752x   P(win) 24%
      team rebuy > med   mean 0.753x   median 0.639x   P(win) 23%
      team rebuy top 25% mean 0.766x   median 0.601x   P(win) 25%
      bootstrap CI [0.647, 0.894]   P(true edge <= break-even) = 100%

The paradox is the finding: team rebuy predicts the TAIL but degrades the BODY. Coins
the team buys back are more volatile in both directions — more 2x, and a worse median.
Selecting for them buys lottery tickets at a worse average price.

Sixth independent falsification of a long-side entry (10x, early attention, dip-buy,
sell-structure, 2x, and now buyer-identity-gated dip-buy). The long side stays closed.

**Useful by-product — what "dead" actually means** (confirmed-collapse coins, robust
sustained prices, n=361): 28% never sustainably regain half their opening price; the
median best SUSTAINED price after a confirmed collapse is 0.68x the opening anchor and
p90 is 2.79x. So a collapsed coin usually keeps trading — it just rarely gets back to
where it started. "Dead" is better defined as "never sustainably recovers half" than
"stops trading".

---

## 15. THE STRUCTURAL ANSWER: post-graduation drift is negative and nothing escapes it.

After six falsified entry rules, the right question stopped being "which signal?" and
became "what does the price path actually do?" Measured on dense-tape classic coins,
entry at T+10s (a realistic race lag), robust 3-print prices, n=271-277:

| hold from T+10s | median return |
|---|---|
| 20s  | 1.000 |
| 45s  | 0.999 |
| 60s  | 0.994 |
| 5 min | 0.970 |
| 15 min | **0.676** |
| 30 min | **0.455** |

**The median coin loses half its value within 30 minutes of graduation.** There is no
holding period with positive median return, and P(price > entry) never exceeds 42% at
any horizon. The "graduation pop" is already over before T+10s — i.e. it belongs to the
MEV/bot race, not to anyone acting on data.

TWO GATES TESTED AGAINST IT, BOTH FAIL:
- exiting BEFORE the team (coins whose team exits >120s): 60s median 1.000x — no better
- the v5 model's OWN out-of-time danger score, safest decile: 0.970 / 0.833 / 0.564 at
  5/15/30 min. The best selection the system can make still loses 44% in half an hour.

WHY EVERY LONG ENTRY FAILED, IN ONE SENTENCE: a long position must overcome a ~-55%/30min
median drift using a right tail that is measured-unpredictable (#1, #9). That is
arithmetically hopeless, and it explains #5, #6, #9 and #14 as one phenomenon rather
than four coincidences.

WHAT THIS MAKES THE DATA GOOD FOR — the same fact inverted:
- the negative drift is RELIABLE, which is precisely why exit timing pays (median 88%
  of position preserved by acting on the team-exit alarm)
- avoidance has real value: rug prediction at ROC 0.91 tells you what not to touch
- shorting would monetise the drift directly, but new memecoins have no borrow market,
  so it is not accessible

CONCLUSION: this dataset makes an excellent RISK instrument and a hopeless ENTRY
instrument, and that is a property of the asset class, not a limitation of the model.
Do not test another long-entry variant without first showing the median drift has
changed sign.

---

## #16 — the rug head is dying of base-rate saturation (2026-08-11)

The "will it rug" head measured ROC 0.912 when the population still contained
survivors. On the current anchor-gated classic population it reads **0.636** at a
base rate of **97.1%** (n=581), and the audit band [0.74, 0.96] now fails.

This is NOT the label-anchor bug fixed the same day — that one inflated survival by
counting unobservable events as non-events, and it was corrected before these
numbers were taken. This is the opposite and it is real: **97.1% of anchor-valid
classic graduations now rug.** There are ~17 negatives per 581 coins left to
discriminate, so the question "will this rug?" has almost no information content,
and ROC estimated on that many negatives is noisy besides.

Do not fix this by re-anchoring the band. A band exists to detect exactly this, and
moving it to accommodate the reading would delete the finding. Two honest readings:

- as a SIGNAL the head is finished — "yes" is right 97.1% of the time without a
  model, so no threshold on it can pay for its own complexity;
- as a MEASUREMENT the saturation is itself the product. A market where 97.1% of
  graduations rug is a different market from the one where 89% did, and the drift
  is worth tracking as a regime indicator.

Consistent with #15: the entry side keeps getting worse while the risk side keeps
being reliable. Retire the rug head from scoring before adding anything to it.

---

## #17 — candlestick shape: real reflexivity, no tradable content (2026-08-11)

Hypothesis worth taking seriously: traders act on what they SEE, so the visual
shape of the chart is causal, and reading candles should add information. Tested
properly rather than dismissed — bars built from the stored tape at zero API cost,
features strictly from bars <= t, targets strictly after t, out-of-time split with
coins never spanning train and test. 196 coins, 38,960 bar-observations.

**Finding 1 — there is no chart to read before the dump.** Median 18 trades and
21 seconds elapse before the team's first sell. 41.7% of coins have fewer than 10
trades of history at that moment; only 6.5% have five or more 1-minute bars. Chart
reading cannot anticipate a dump that happens before a chart exists. Only 20 of 309
coins (6.5%) exit later than 5 minutes.

**Finding 2 — chart features DO predict retail behaviour.** Predicting top-quartile
retail buy volume over the next 2 minutes: baseline (price level + elapsed time +
recent return) ROC 0.727, adding chart features 0.758. Coin-bootstrapped delta
+0.030, 95% CI [+0.009, +0.053], P(no effect) 0.2%. The reflexive channel is real.

**Finding 3 — but the content is ACTIVITY, not geometry.** Leave-one-out on the
test ROC attributes the gain to trade count (+0.0122), volatility (+0.0067) and
volume surge (+0.0023). The features a human eye actually reads contribute nothing:
body/range -0.0008, upper wick -0.0003, lower wick +0.0006, green streak +0.0007,
red streak +0.0010 — and two are net NEGATIVE, i.e. the model is better without
them. There is no candlestick-pattern effect here. There is a busy-coin effect,
which the tape already measures directly without drawing a candle.

**Finding 4 — none of it predicts price.** Same features, same discipline, target
"price up over the next 5 minutes": baseline 0.523, with chart features 0.525. A
coin flip, exactly as #1 and #9 found through other channels.

CONCLUSION: this is the attention result again, arriving through a third door. We
can see the crowd, we can now also see the crowd REACTING to the chart, and neither
predicts the price. Do not build a candlestick feature set: its measurable content
is trade count and volatility, which are already features. Do not revisit without
a mechanism that is not "activity" in disguise.

---

## #18 — the pre-warn alert cannot beat its own base rate (2026-08-12)

The pre-warn alert fires when p_team_exit10 clears a threshold "chosen for >=93%
precision", and the audit certified it at 94.2%. Both numbers are real and both
are meaningless, because the base rate of "team exits within 10 min" on the
anchor-gated classic population is **96.5%** (n=312).

An alert with 94.2% precision against a 96.5% base rate is 2.3 points WORSE than
assuming every team exits and never alerting at all. The absolute floor
(PREWARN_PRECISION_MIN) could never have detected this: it measures the alert
against a constant instead of against the strategy of not bothering.

It has also fired **0 times** on verified-classic coins, so nothing was lost in
practice — but it would have looked healthy in the audit while being worthless.

Fixed by gating on LIFT (precision - base rate) rather than absolute precision.
The general lesson, which applies to every alert this system will ever add: on a
saturated outcome, precision is a property of the base rate, not of the model.
Always quote the lift.

The live question is not WHETHER the team exits — it is WHEN, and how long the
liquidation runs (median 323s from the first sell). That is a timing problem and
belongs to the v5 hazard model, which is the only place a real signal was found:
rank correlation 0.219 for exit timing against 0.003-0.049 for every price target.

---

## #19 — following the team's path loses money (2026-08-13)

The most direct test yet of the trading thesis: the team's trades are observable,
so copy them. Simulated on 195 anchor-gated coins / 2,810 team buys, with
execution lag swept, limit fills, fees deducted, and no look-ahead.

**Exit when they exit:** median round trip 0.948x, 32.7% of trips win, compounded
median 0.654x per coin. Only 18.0% of coins finish above 1.0.

**Latency is not the problem.** Sweeping the lag: 0s -> 0.956x, 2s -> 0.951x,
5s -> 0.948x, 30s -> 0.960x. Even physically-impossible zero-latency execution
loses. This retires the idea that a faster feed rescues the strategy — it was
tested BEFORE building the free-RPC pipeline, which is the only reason that work
wasn't wasted.

**No exit rule rescues it** once a deadline and 1.5% fees are applied:
  +20% within  60s  mean 0.993      +50% within 300s  mean 0.975
  +20% within 300s  mean 0.973      +50% within 600s  mean 0.954
  +20% within 600s  mean 0.963      +20% unbounded    mean 1.056
Only the UNBOUNDED rule profits, and that is an artifact: "wait indefinitely for
+20%" means holding through a 90% drawdown until the price happens to trade there
again. It is not a trade anyone takes.

**Nor does entry selection**, including the specific rebuy hypothesis:
  first buy (before any team sell)  mean 0.984 (n=155)
  rebuy (after a team sell)         mean 0.961 (n=2616)
  rebuy >=20% below their own sell  mean 0.944 (n=148)
The most targeted version of the thesis is the WORST of the three.

THE TRAP WORTH REMEMBERING: +20%/600s shows a 55.4% win rate and a median of
1.045 while its MEAN is 0.963. You win more often than not and still lose money,
because the losses are larger than the wins. Any future strategy result quoted as
a win rate or a median is uninterpretable — this asset class is defined by its
left tail. Quote the mean, or quote nothing.

This also explains the earlier 1.56x "lift after a team rebuy" (#cycle research):
that used raw MAX price over the following 10 minutes — the best possible exit.
Made executable at a realistic fill it is 0.948x. The gap between those two
numbers is the entire distance between a backtest and a trade.

CONCLUSION: the team's path is DESCRIPTIVE, not tradable. Consistent with #15 and
#17 — the structure is real and measurable, and it does not convert into an entry.
Do not retest without a mechanism that is not "follow the insider".

---

## #20 — the thesis head was predicting its own label's precondition (2026-08-18)

"Team will distribute, ROC 0.937" was the system's headline positive result and
sat at the top of CLAUDE.md's "what works". Audited as adversarially as the
pre-warning alert in #18, it does not survive.

The label is computed as `team_sold_pct = grad_team_pct - current_team_pct`, and
DISTRIBUTING requires that to exceed 30. So a team holding under 30% of supply
CANNOT receive the label — not unlikely, arithmetically impossible. Measured:

    team supply < 30%   n=231   labelled DISTRIBUTE:  0.4%
    team supply >= 30%  n=291   labelled DISTRIBUTE: 70.8%

team_supply_pct is a model FEATURE. Alone it scores ROC 0.944 against the label.
The model's apparent skill is largely reading off whether the label is reachable.

Restricted to the population where the question is genuinely open — teams holding
>=30%, where distribution is possible either way — the model scores **0.618**.
Real, weak, and not the thesis-confirming number it was quoted as for weeks.

THREE PROCESS FAILURES MADE THIS INVISIBLE, and each is now fixed:

1. The single-feature leak canary only tested `survive60` and `moon10x`. The head
   that leaked was never examined. It now tests every head.
2. The threshold was 0.95, above the 0.944 this would have registered. Now 0.90.
3. A comment in the audit excused team_supply_pct at 0.939 as "the thesis itself".
   That is the exact rationalisation a canary exists to overrule, written into the
   canary. Removed.

Known structural couplings are now listed explicitly in KNOWN_LABEL_COUPLINGS
rather than tolerated by a loose threshold — the list records that scrutiny
happened and the head was retired, and anything NOT on it still blocks.

CONSEQUENCE: `distribute` is retired from the blocking bands, which left every
ROC-band head retired and the deployment gate guarding nothing. Rather than
un-retire a contaminated head to restore a gate, the gate moved to the one result
that has survived adversarial scrutiny — the 30s exit alarm, +29.7% lift, 95% CI
[+15.9%, +43.6%], judged on lift over base rate rather than absolute precision.

THE GENERAL LESSON, which is #18's in a new costume: check whether your label is
ATTAINABLE for every row before believing a model predicts it. A feature that
gates label eligibility will look like a brilliant predictor, and the more
mechanical the gate, the better it looks.

---

## #21 — the exit alarm was scored against a past event (2026-08-18)

Reported one day earlier as the system's first established predictive result, and
made its blocking deployment gate: "30s exit alarm, top-20% lift +29.7%, 95% CI
[+15.9%, +43.6%], P(no effect) 0.00%". It was measuring the wrong quantity.

`landmark_row` sets `b_team_exited` when a team sell occurred STRICTLY BEFORE the
checkpoint; `persist_landmark` stores that as `hazard_predictions.team_exited`.
Verified: of rows at checkpoint 30 carrying team_exited=1, **70 of 70** have
`time_to_team_exit_s < 30`. The column records a PAST event. `p_exit` is model_a's
hazard for the NEXT interval. Scoring one against the other measures detection of
something already visible in the covariates — tv_trades, tv_drawdown and
tv_net_flow_recent all reflect the selling that already happened.

Corrected — at-risk rows only, against the interval the model actually predicts:

                        wrong label      correct
        ROC                   0.749        0.568
        top-20% lift        +29.7%        +2.1%
        95% CI    [+15.9%, +43.6%]  [-14.3%, +19.6%]
        P(no effect)          0.00%        41.1%

There is no established predictive result in this system.

WHY NOTHING CAUGHT IT. model_a does not take b_team_exited as a feature, so this
was never a feature-is-label leak and the single-feature canary could not see it:
no individual feature was suspicious, the TARGET was. Every existing guard checks
features against a label and assumes the label means what it is named.

Three things now carry the fix: the label lives in one place (eval/exit_alarm.py)
so the audit gate and the pre-registered pooling test cannot drift apart; the gate
reports rather than blocks, because a permanently failing gate deadlocks the
weekly retrain; and the pre-registration endpoint was corrected before either arm
approached its required n, recorded in the file so the edit is auditable.

THE GENERAL LESSON, and it is the third variant of the same mistake in three days
(#18 precision vs base rate, #20 label attainability, #21 label semantics): verify
what a label MEANS by recomputing it from raw records before believing any metric
built on it. A column named team_exited is not a definition. This is why the
standing rule says never compute a metric and interpret it in the same turn.

---

## #22 — funder reputation does not convert into a trading edge (2026-08-18)

The most promising version of the follow-the-team thesis, and the only one with a
mechanism: same operator, same playbook. It had real supporting structure —

  * exit timing is a persistent FUNDER trait: split-half Spearman +0.437 (p=0.008)
    across 36 repeat funders, stronger than the wallet-level +0.249
  * ranking funders on their EARLY coins predicts their LATER ones out-of-time:
    slow-exit funders peak 2.68x vs 1.48x for fast, difference +1.26x with 95% CI
    [+0.50, +1.92], P(no advantage) 0.0%
  * repeat funders cover 51% of coins, so it is not a niche

Tested with point-in-time reputation (a funder's class for a coin uses only their
strictly earlier coins), the slow/fast boundary fixed on the training era and
applied unchanged, fills/lag/fees inherited from the shared follow_return
machinery, and bootstrapping BY FUNDER:

    all team buys (control)   n=7699  mean 1.022  CI [0.964, 1.102]
    repeat funders only       n=3504  mean 1.027  CI [0.993, 1.046]
    slow-exit funders         n=3036  mean 1.021  CI [0.990, 1.036]
    fast-exit funders         n= 468  mean 1.067  CI [0.971, 1.253]

Conditioning does nothing (1.027 vs 1.022), and the slow/fast split runs BACKWARDS
— fast-exit funders scored nominally higher, on overlapping intervals.

So a +1.26x peak advantage that is real, persistent and out-of-time does NOT
convert into return. That is the sharpest statement yet of this dataset's shape:
structure is measurable and predictable; the money is not.

TWO METHOD NOTES, both of which nearly produced a false positive:

1. I first compared 1.027 against the 0.948x from #19 and it looked like a clear
   edge. Wrong baseline: 0.948x is the exit-when-they-exit rule, while this uses
   +20%/600s. Recomputed like-for-like the control is 1.022 and the edge vanishes.
   Always regenerate the control with the same machinery; never quote a stored
   number from a different rule.

2. The same +20%/600s measurement read 0.963 in #19 and 1.022 here, on a corpus
   that has since grown and now includes anchor-ungated and recovered coins. A
   figure that moves 6 points on a population redefinition is not a constant, and
   any strategy claim built on it inherits that instability.

---

## #23 — the transfer-in gap is real, but only at size (2026-08-18)

A gmgn holder scan flagged a wallet that RECEIVED 20.4M tokens and had already
sold 21.78% of them. Our membership gate requires buyer-and-holder overlap, so a
wallet that never bought cannot be a team member — a whole class of insider we
could not see. Sized and, unusually for this log, partly CONFIRMED.

FIRST MEASUREMENT WAS WRONG, twice over, and both errors flattered the idea:

1. 48.6% of holders had no purchase record and sold at 55.6% vs 48.9% for buyers.
   But buyer capture COLLAPSED to 0.0% for 2026-08-06..09 (the outage window) —
   387 coins with zero buyers recorded. CORRECTION 2026-08-18: I attributed this to
   Helius. Wrong — _reconstruct_bc is passed the Solana Tracker client; the
   parameter is merely NAMED `helius` and the cap comment says "Helius budget",
   both leftovers from a refactor, and I read them as the dependency. The collapse
   was the Solana Tracker outage. BC reconstruction is healthy today (83.9% of
   websocket coins carry buyers). Identifiers renamed so the next reader is not
   misled the same way. Restricted to coins with healthy capture the gap
   is 32.5% of holders and the sell difference is +2.8pp: nothing.
2. "Do they sell" is the wrong question. An insider sells FAST. On timing, holders
   with no purchase record sell LATER than buyers — median 465s vs 219s, difference
   +247s, 95% CI [+194s, +301s], P(earlier) 0.0%. As a class they are the opposite
   of insiders.

THE SIGNAL IS ENTIRELY IN THE SIZE, and averaging destroys it:

    holder class                  n      median first sell
    bought (reference)         6962                   219s
    no purchase, <1%            385                   197s
    no purchase, 1-3%          2867                   605s
    no purchase, 3-10%          201                   817s
    no purchase, >=10%           93                    29s   <- the team median

29s, 95% CI [27s, 29s], P(slower than buyers) 0.0%. A double-digit share of supply
with no purchase record is a gifted position, and it behaves exactly like the team.

LABEL IMPACT: of 139 coins recording NO team exit, 66 (47%) have such a holder that
did sell — matching the 46% blind spot measured for low-supply teams. This is that
blind spot.

IMPLEMENTED as evidence, not as a gate exception. A gate branch alone left the
wallets below the 0.35 score threshold (only 12% of 255 cleared it), and the
overlap component conflates "bought" with "is a top-5 holder" so an `overlap == 0`
test was nearly inert. Carrying full E_overlap is both the honest encoding — the
same fact by a different route — and the one that lets the score reflect it. The
weights are calibrated so this lands exactly at the member threshold, identical to
a plain buyer-and-holder.

Deliberately narrow: ~0.4 wallets per coin, max team size unchanged at 23. The
last time this gate was loosened it produced 86 "team" wallets per coin at 9.8%
insider precision.

APPLIES FORWARD ONLY. 1,547 stored coins keep evidence written before holding_pct
existed. A retroactive backfill was written and DISCARDED: re-evaluating the gate
on stored evidence would have demoted 4,958 rows carrying the legacy
'fallback_top_holder' shape, which the audit explicitly exempts and whose stored
decision the evidence cannot reproduce. A widening change that removes members is
a bug; the correct monotone version promoted 7 rows, which is not worth
re-running the label chain for.

---

## #24 — the wallet graph is real and predicts nothing (2026-08-19)

The pair-level wallet graph was built because coordination.analyze_coin had been
computing a typed edge list on every coin and discarding it. Persisted, it does
show genuine structure:

  * wallet PAIRS recur across coins — 906 of 5,030 funder pairs (18.0%) appear on
    more than one coin, one on 26; same_slot has a pair spanning 56 coins.
    Persistent operator infrastructure is visible at the pair level.
  * selectivity is strongly scale-dependent. Median share of all possible wallet
    pairs each signal links, in the 10-minute window: funder 0.02%, buy_size 0.6%,
    same_slot 1.1%, lockstep_sell 4.6% (to 11.9%). The edge definitions were tuned
    on bonding-curve tapes and two of them degenerate on the post-graduation crowd
    — lockstep_sell at a 2s window is a restatement of "many wallets sold in this
    period", not a coordination signal.

NONE OF THE SHAPE PREDICTS OUTCOME. Graph features over the coordination window
against peak multiple (n=77-78), raw and after removing what early buy count
already explains:

    feature                raw rho      p     partial rho      p
    n_components            +0.105  0.362        +0.267    0.019
    largest_comp_share      +0.051  0.659        -0.201    0.080
    clustered_share         +0.105  0.363        -0.152    0.188
    sel_density             -0.119  0.303        -0.180    0.117
    max_degree_ratio        +0.255  0.025        +0.191    0.097
    funder_edges            +0.387  0.001        +0.353    0.002

funder_edges looked like the exception — it survived the activity control at
p=0.002, clearing Bonferroni for six tests. It is an artifact of our own data
collection:

    funder_edges vs traced-wallet count   rho = +0.890
    traced-wallet count vs peak           rho = +0.385
    funder_edges vs peak, controlling activity AND coverage
                                          rho = +0.098, p = 0.392

A funder edge can only form between two wallets whose funder we happen to have
cached. Coins where more wallets have been traced show more funder edges AND higher
peaks, because both track how much attention the coin has already received. The
feature was measuring the pipeline, not the market.

THE LESSON, which is new: control for your own COLLECTION COVERAGE, not just for
market activity. #17 established that activity confounds structural claims; this
adds that the completeness of your own data does too, and it is easier to miss
because it looks like a feature rather than a bias. Any feature derived from an
enrichment we perform selectively (funding traces, behavioral vectors, holder
snapshots) inherits the selection of that enrichment.

CONCLUSION: the graph is worth keeping as DESCRIPTION — it answers "who moves with
whom" and the pairs recur — and it is not an entry signal. Consistent with #19 and
#22: structure in this market is measurable, persistent, and does not convert.

---

## #25 — own-order impact was never modelled; it kills the LEVEL and leaves the GAP (2026-08-24)

Every follow-return number in this project filled at the MEDIAN of a print window.
A median print is a MID: it pays no spread and no impact. Since those numbers all sit
within a few points of 1.000 (0.948x in #19, +0.0454 recurring gap, 1.0032 top
quartile), an unmodelled cost of a few points was potentially the whole result.

MEASURED, not assumed (545 coins, ~300k trades, first 30 min). Comparing the median of
the 5 prints BEFORE a trade to the 5 AFTER:

    size       buy impact    sell impact
    0.04 SOL      +0.14%        -0.40%
    0.35 SOL      +0.72%        -1.06%
    0.69 SOL      +1.15%        -1.50%
    1.31 SOL      +2.03%        -2.27%
    2.66 SOL      +2.80%        -3.30%

Power-law fits R^2 = 0.979 / 0.986; impact is SUB-linear and sells cost more than buys
at every size (a one-sided tape). Now in src/analyzer/impact.py, swept by
eval/impact_cost.py. Two measurement traps found on the way, both worth remembering:

  * a mid that STRADDLES the trade cancels own-impact and recovers only the ~1.3%
    spread — the first pass looked flat in size and was measuring the wrong thing.
  * the >=10 SOL bucket reads ~0.00% impact. 70% of it is five coins doing balanced
    high-frequency round-trips. It is not a market fact; the fit is capped at 5 SOL.

THE LEVEL DIES WITH SIZE (653 anchor-gated coins, 5,602 trades, bootstrapped by wallet):

    size    mean      95% CI              P(<=1)
    0.00    0.9973    [0.9814, 1.0125]     64.2%
    0.25    0.9912    [0.9748, 1.0067]     87.0%
    1.00    0.9834    [0.9669, 0.9997]     97.7%
    2.00    0.9756    [0.9590, 0.9920]     99.9%
    5.00    0.9629    [0.9464, 0.9799]    100.0%

At zero size it is already indistinguishable from breakeven; every tradeable size is
losing. There is no position size at which following team buys makes money.

THE GAP DOES NOT MOVE — and this is the part worth keeping:

    size    recurring   one-off      gap                  P(gap<=0)
    0.00      1.0239     0.9846    +0.0394 [+.0104,+.0695]   0.3%
    1.00      1.0099     0.9707    +0.0392 [+.0084,+.0723]   0.8%
    5.00      0.9891     0.9503    +0.0388 [+.0065,+.0733]   1.0%

A cost applied to both arms cancels in the difference, and even the take-profit
non-linearity (a sized order must clear TP *plus its own exit impact* to fill) did not
break it. So the recurring-wallet trait is NOT an artifact of ignoring execution cost —
that question is now closed. It replicates the published +0.0454 at +0.0394 on a 3.3x
larger sample.

CONCLUSION, and it is the same shape as #19/#22/#24: the signal is a real RANKING and
not a trade. Impact is what separates the two — it destroys the level while leaving the
ordering intact, which is precisely why an avoidance score survives and an entry does
not. Use the recurring-wallet trait to decide what NOT to follow. Never size into it.

OPEN, NOT RESOLVED: the size-0 mean here is 0.9973 [0.9814, 1.0125] against #19's 0.963
for the comparable +20%/600s rule, and 0.963 falls below this CI. The anchor gate
accounts for part of it (ungated the figure was 1.0058), and the sample is 653 coins
against #19's 195, but the two have NOT been reconciled. Do not quote either as the
settled figure until they are.

---

## #26 — it is not a game: players do not condition on each other (2026-08-25)
## >>> SUPERSEDED BY #27 (2026-08-25). The nulls below were an artifact of how players
## >>> were classified. Kept in full, unedited, because the error is the lesson.


The research track was resting on one scalar (revealed_target). Fair challenge: one
variable is a statistic, not a game. So the game representation was actually built —
src/analyzer/strategy_panel.py, a per-coin/per-interval/per-player-class action+state
panel on the pre-registered GRID_EDGES, reconciling exactly to the raw tape (0 mismatches
over 287 coins / 474,173 trades) — and the defining property of a game was tested:
do players best-respond to each other?

560 coins, 10,080 coin-intervals, within-coin Spearman aggregated across coins,
bootstrapped BY COIN (cross-coin activity differences cannot enter):

    B1  team sell  <- crowd inflow (prev)    +0.021  [-0.005, +0.043]   P(null) 13.5%
    B2  crowd flow <- team sell   (prev)     -0.035  [-0.069, -0.004]   P(null)  2.5%
    B3  team sell  <- pool depth, time out   +0.211  [+0.187, +0.239]   P(null)  0.0%
    B4  |B1|-|B2| paired by coin             -0.017  [-0.037, -0.002]

B1 IS NULL. The team does not preferentially sell into retail inflow. Worth recording
because Kyle (1985) camouflage is the stated grounding for tv_net_flow_recent in Model A
— the feature may still earn its slot on prediction, but not on this mechanism.

B2 is non-null, NEGATIVE, and negligible. The crowd does respond to team selling — by
withdrawing — at rho = -0.035. A feedback loop exists and is practically nothing.

B3 LOOKED STRONG AND DISSOLVED UNDER A PLACEBO, the #24 lesson landing again:

    team sell            vs depth   +0.211
    team sell / depth    vs depth   +0.197   (capacity-scaled — not a ceiling artifact)
    CROWD sell / depth   vs depth   +0.171   <- PLACEBO, overlapping CIs

An unorganised crowd with no strategy shows nearly the same effect as the team, so this
is a generic property of trading against depth, not a run dynamic. Its sign is backwards
for Diamond-Dybvig regardless: selling is HIGHER when the pool is deeper, which is
liquidity-seeking, not a run.

THE MECHANISM, and it explains all four at once: THERE IS NO TIME FOR INTERACTION.
Median team exit is 48s, and **42.7% of exits land inside the first 30s grid interval** —
before any prior interval exists to have conditioned on. Best-response is undefined by
construction for nearly half the population.

CONCLUSION: this tape is not an interactive game. It is a RACE WITH A PRE-COMMITTED
STRATEGY — the team decided before the coin graduated, which is why nothing conditions
on anything, and which is exactly what TEAM_INTENT.md already said in different words
("the modal team's entire plan is the graduation moment itself").

WHAT THIS MEANS FOR THE TRACK. Game theory's value here is NOT interaction modelling —
there is no measurable interaction to model. It is the COMMITMENT framing: the strategy
is chosen ex ante, so the only estimable object is the parameters of that commitment,
which revealed_target and the v5 hazard model already measure. The one-variable framing
that prompted this work turns out to have been adequate — but now that is measured
rather than assumed, which is the difference between a limitation and an excuse.

Do not build a multi-agent interaction model on this tape without first showing the
median team exit has moved materially later than 48s.

---

## #27 — #26 was wrong: a bad player partition manufactured the null (2026-08-25)

#26 concluded "this tape is not a game" from B1 null / B2 negligible. **That conclusion
was an artifact of the classification, and the owner called it before the measurement
did:** good data can be biased toward null by a bad partition.

#26 used three booleans and swept everything else into a residual "crowd" that was
96.87% of trades. That residual was not the crowd:

    wallets appearing on 5+ coins   6.5% of the bucket ... but 42.8% of ALL TRADES
    max coins for one such wallet   276          (infrastructure, not retail)

Re-partitioned by RECURRENCE — how many OTHER coins a wallet has traded, computed
LEAVE-ONE-OUT so a wallet is never classified using the coin it is measured on (no
cutoff date, no current-state table, nothing that can leak). 560 coins, same panel, same
estimator, only the partition changed:

    class            B1 team<-flow                B2 flow<-team
    transient        +0.092 [+0.046,+0.117]       +0.076 [+0.040,+0.107]
    occasional       +0.067 [+0.044,+0.092]       +0.065 [+0.036,+0.100]
    frequent         +0.044 [+0.012,+0.079]       +0.037 [+0.013,+0.071]
    infrastructure   -0.007 [-0.038,+0.025]       -0.029 [-0.059,-0.001]
    -- #26 pooled     +0.021                       -0.035

RETAIL AND INFRASTRUCTURE RESPOND WITH OPPOSITE SIGNS, both CIs excluding zero, along a
clean monotone gradient. Pooled, they cancel. #26's -0.035 was the average of two real
and opposing effects — textbook attenuation from misclassification, and the reason a
four-class gradient is far stronger evidence than a two-way split (a gradient is hard to
produce by chance).

Under the rule pre-registered BEFORE looking: the magnitude clause (|B2| > 0.08) is NOT
met (transient is +0.076, just under), but the sign-flip clause IS (-0.035 -> +0.076,
CI excluding zero). Recorded precisely rather than reported as whichever clause flatters
the result.

WHAT IS **NOT** ESTABLISHED, and the temptation here is real. B1 ~= B2 within every class
(+0.092 vs +0.076 for transient, heavily overlapping). Directional best-response should
be ASYMMETRIC; near-symmetry is the signature of a COMMON TIME-VARYING DRIVER — a price
move that both attracts retail and triggers team selling — not of players reading each
other. So:

  ESTABLISHED    the partition determines the answer; retail and bots behave oppositely
  NOT ESTABLISHED  that anyone is best-responding to anyone

#26's headline ("not a game") is withdrawn as unsupported. It is NOT replaced with "it
is a game" — that would repeat the same error in the opposite direction. The honest
state is that the interaction question is REOPENED and undecided, and deciding it needs
a design that can separate a common driver from a response (instrumenting on something
that moves one player and not the other).

TWO METHOD LESSONS, both cheap next time:
  * A RESIDUAL CLASS IS NOT A CLASS. "everything else" at 96.87% of trades guaranteed a
    mixture. Any class-conditioned claim must first show the class is homogeneous on the
    dimension that matters.
  * The behavioural CLUSTERING attempted first FAILED its own checks and was discarded
    rather than shipped: silhouette 0.274, and held-out avg_exit_order flat at 7.27-8.09
    across all 8 clusters, i.e. no cluster was insider-like. A strict temporal holdout
    was also infeasible (bc_accumulation coverage is concentrated in a few recent weeks,
    leaving a ~5-day test window). The simple recurrence split is leak-free BY
    CONSTRUCTION and did the job the clustering could not.

---

## #28 — (POSITIVE) the payoff gradient: profit rises with how many coins you trade (2026-08-26)

The first question about this tape that requires predicting NOTHING. Every trade records
the SOL that moved, so a participant's profit is arithmetic on observed flows.
eval/payoff_matrix.py, 637 classic organic coins, realised SOL, wallets whose ENTIRE
cost basis is in the post-graduation tape, bootstrapped by coin.

CONSERVATION GATE PASSES EXACTLY (worst per-coin imbalance 0.000000 SOL): summed across
classes, PnL equals the pool's net flow. Without that the table is arithmetic fiction —
the first version of it failed this gate by 1,645 SOL and had a very persuasive story
attached (see the METHOD FAILURES below).

    class            mean SOL   median  %profit   95% CI of mean      total SOL
    infrastructure    +19.795  +12.284    69.1%   [+13.66, +27.00]      +12,610
    frequent           +4.078   +1.561    56.4%   [ +0.94,  +7.40]       +2,597
    occasional         -1.063   +0.168    53.2%   [ -3.50,  +1.06]         -677
    transient         -11.458   -0.037    47.7%   [-32.99,  +3.18]       -7,299

MONOTONE IN RECURRENCE, and the two top classes have CIs excluding zero. The more coins
a wallet trades, the more it makes.

THIS LOCKS TOGETHER WITH #27. There, infrastructure FADES the team's exit (-0.029) while
retail FOLLOWS it (+0.076). Here, the faders are the ones who profit. Two independent
measurements, same ordering, consistent mechanism: the recurring end of the market is
positioned correctly around the team's exit and the casual end is not.

WHAT IS **NOT** ESTABLISHED: that retail loses. transient's CI includes zero and its
median is -0.037 SOL. The established claim is that the RECURRING END WINS, which is a
weaker and different statement. Quoting "retail loses 11 SOL a coin" would be quoting a
mean whose interval contains zero — the #19 error in a new costume.

THE TEAM'S PAYOFF IS **NOT COMPUTABLE** WITH CURRENT DATA, and this is a collection
finding worth more than the table:
  * only 39.1% of sampled coins have ANY bc_accumulation rows, so on the other 61% a
    curve buyer's cost basis reads ZERO BY ABSENCE. This hits the team hardest — they
    are the group that accumulates on the curve.
  * 71.7% of curve buyers SOLD during the curve, and bc_accumulation records
    bc_sell_count but NOT sell proceeds, so their recovered SOL is unobservable.
  * absence of a bc row is AMBIGUOUS (no curve activity, or no data), so even the
    post-grad-only filter admits team wallets for the wrong reason.
  FIX: record SOL OUT during the bonding curve, not just a sell count. One column
  unlocks the actor the whole project is about.

TWO METHOD FAILURES, both caught by the gate rather than by review, both worth keeping:
  * ERA CONFLATION. Curve spend happened BEFORE migration and never touched the
    post-graduation pool; folding it into that pool's conservation identity made the
    check unsatisfiable by construction (1,645 SOL). Conservation is now tested on
    post-grad flows ALONE and the curve leg applied afterwards.
  * INVISIBLE LOSERS. Wallets that bought the curve and never traded again have no
    post-grad class, so their cost was silently dropped from the table while still
    counted in the check. They now get their own class rather than vanishing — deleting
    a population of losers flatters every remaining class.
  The discarded first table read "team +5.81 mean, everyone else deeply negative": clean,
  quotable, matching every prior about this market. That is exactly why it needed the
  gate rather than a nod.

---

## #29 — the only costly signal we collect measures the wrong thing (2026-08-26)

Signalling theory (Crawford-Sobel, already grounding V5_DESIGN) says cheap talk cannot
separate types and only COSTLY signals can. #7 killed "is it a real project (website/X)"
and that is exactly what the theory predicts: a website costs minutes. The untested
question was whether a COSTLY version separates — and `website_domain_age_days` looked
like one, because a three-year-old domain must have been bought and held before the coin
existed.

IT IS NOT MEASURING THE TEAM'S DOMAIN. It measures whatever host the link points at:

    x.com          313 coins   median "domain age" 33.4 yrs
    tiktok.com     129                             30.1
    instagram.com  113                             22.2
    nasa.gov        17                             28.9

Distribution is bimodal — p10 = 1 DAY, median = 19.6 YEARS — because it mixes "the team
registered a domain" with "the team pasted a social link".

Tested anyway against team revealed target (strategy, not price), 621 classic organic
coins: has_website gap -6.48 [-15.17,+0.88], has_twitter -1.08 [-11.85,+10.78], domain
age +3.94 [-0.42,+11.47]. All null. Registered prediction was "cheap shows nothing,
costly separates" — the cheap half held, the costly half did not, which under that
pre-registration means the mechanism is unsupported. But the honest reading is that the
COSTLY SIGNAL WAS NEVER TESTED, because the variable is not one.

CORRECTED TEST IS SUSPENDED, not answered: excluding platform hosts leaves 59 coins
against a 120 gate. Among those 59 the median self-hosted domain age is 1.01 years with
p90 30.7 — the exact contrast a real test would want, and not enough of it.

FIXED FORWARD: social_capture.py now records `website_self_hosted` and runs WHOIS ONLY
on self-hosted domains (it was spending a network round trip to learn that x.com is old).
Historical rows cannot be repaired — social state is point-in-time.

---

## #30 — conditioning payoffs on "is the coin running" is a SCALE artifact; the extraction RATE is constant (2026-08-26)

#28 found profit rises with how many coins a wallet trades. This asked whether the coin's
own environment moves that gradient — the hypothesis being that a dispersed cap table or
a coin that is visibly running changes the game.

RAW, it looked emphatic. Split on early crowd arrival (median 234 wallets), post-grad-only
payoffs, conservation-clean:

    transient       LOW -11.53   HIGH -60.79   gap -49.25
    infrastructure  LOW  +8.41   HIGH +33.46   gap +25.05

"Popularity is where extraction happens" — clean, intuitive, and WRONG. High-arrival coins
trade 941 SOL median against 366 for low-arrival, 2.6x. Expressed as a share of the coin's
OWN volume the strata are indistinguishable:

    class            LOW arrival                 HIGH arrival
    transient       -0.0068 [-0.0154,+0.0014]   -0.0060 [-0.0094,-0.0025]
    occasional      -0.0035 [-0.0077,+0.0009]   -0.0037 [-0.0060,-0.0014]
    frequent        -0.0005 [-0.0096,+0.0107]   -0.0049 [-0.0095,-0.0002]
    infrastructure  +0.0294 [+0.0127,+0.0488]   +0.0233 [+0.0122,+0.0346]

THE CONDITIONING HYPOTHESIS IS DEAD; a better result replaces it. INFRASTRUCTURE EXTRACTS
A NEAR-CONSTANT ~2.4% OF EVERY COIN'S TRADED VOLUME, CI excluding zero in both strata,
whether or not the coin is running. A rate generalises where a conditional absolute number
does not, and it is the first quantity here that behaves like a market constant.

NOT TESTED, stated so it is not mistaken for tested: the CONCENTRATION split
(top3_holder_pct; raw infrastructure +35.16 dispersed vs +5.96 concentrated) was NOT
re-run under volume normalisation. Given the arrival split dissolved completely, the
prior should be that concentration is the same artifact until someone shows otherwise.
Do not quote the raw concentration numbers.

THE LESSON, third time this session after the #26 partition and the #28 conservation gate:
an absolute-SOL difference between strata is a scale statement until it is normalised.

---

## #31 — (POSITIVE for the status quo) the team label's weak evidence is NOT diluting the exit signal (2026-08-26)

78.7% of team members are admitted on `overlap >= 1.0` — "bought during the curve and
still holds" — which every patient early buyer satisfies, and 32.6% carry no coordination
evidence at all. Worse, CLAUDE.md's "26.7% insider precision" was ground-truthed against
FAST SELLING, the exact quantity time_to_team_exit_s measures, so it cannot detect its own
contamination. This looked like the most serious open problem in the project.

Evidence tiers added (src/analyzer/team_evidence.py), ADDITIVE — is_member untouched,
asserted. 103,430 rows: B_STRONG 69.4%, C_BEHAVIOURAL 24.8%, A_PROVEN 5.9%. Fanout cap
for shared_funder pinned at 25 BEFORE any behavioural look, from the observed maximum team
size of 23, because the funder fanout distribution is p95=2 / p99=9 / max=4,383 and a
percentile cap would have excluded real three-wallet teams.

FIRST READ, AND IT WAS WRONG. Earliest sell by a member of each tier, per coin:

    B_STRONG        35s  [29s,  42s]   n=535 coins
    C_BEHAVIOURAL  150s  [128s, 199s]  n=598 coins

4.3x apart, CIs nowhere near touching. It says the weak tier is dragging the label.

IT IS A GROUP-SIZE ARTIFACT. Those are MINIMA, and the tiers do not have equal membership:
B_STRONG carries a median 11 members per coin against C_BEHAVIOURAL's 5. A minimum over 11
draws is smaller than a minimum over 5 by construction. Comparing INDIVIDUAL wallets with
no minimum taken:

    B_STRONG        260s [257s, 264s]  n=4,375 wallets
    C_BEHAVIOURAL   265s [248s, 280s]  n=1,839 wallets

INDISTINGUISHABLE. Under the rule registered before looking — "if the tiers are
indistinguishable the contamination is harmless for the purpose the label serves" — THE
BEHAVIOURAL CRITERION IS VINDICATED and Part 3 (re-deriving is_team and the whole label
chain) is NOT justified. Do not re-derive.

WHAT THIS DOES AND DOES NOT SAY. It does not say the label correctly identifies teams. It
says structurally-evidenced and behaviourally-admitted members SELL AT THE SAME TIME, which
is what the label is used for. Two readings survive and this test cannot separate them:
the behavioural criterion really is catching team members, or both groups are equally
contaminated. Either way, sharpening the evidence would not move the exit signal.

STILL OPEN, and separate: RECALL. Of 57 provably co-controlled trader-slots — wallets
funded by the SAME TRANSACTION as another trader on the same coin, a positive set with zero
behavioural input — only 17 (29.8%) are labelled team. That is a coverage gap, not a
precision one, and n=57 is too small to act on. A_PROVEN is also too rare to measure at
all: 477 coins but a median of 1 member each, 28 wallets with sell records.

KEPT ANYWAY: the tiers are stored and cost nothing, so any future claim about "the team"
can state which tier it means.

FOURTH CONTROL-DISSOLUTION THIS SESSION, after the #26 partition, the #28 conservation gate
and the #30 volume normalisation. Every one of the four had a clean, quotable, intuitive
story attached before the check. The pattern is now explicit enough to state as a rule:
A DIFFERENCE BETWEEN GROUPS IS AN ARTIFACT UNTIL THE GROUPS ARE SHOWN TO BE COMPARABLE —
in size, in activity, in scale, and in how the statistic was aggregated.
