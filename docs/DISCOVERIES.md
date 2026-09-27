# What we have actually learned

*Plain-English summary of every major finding, kept deliberately short. The technical
detail lives in `eval/NEGATIVE_RESULTS.md`; this page is the version you can read in
five minutes. Last updated 2026-08-25.*

---

## What this system is

It watches Solana memecoins on pump.fun and, at the moment a coin "graduates" (raises
~85 SOL and moves to a real exchange), works out **who is behind it** — which wallets
are the team, who funded them, who has done this before. It then watches what they do
next.

It does not trade. It produces a read on structure, and an alarm when the team starts
leaving.

---

## What we know

**Almost everyone is playing the same game, and it is short.**

| finding | number |
|---|---|
| coins where the team dumps | **96.9%** |
| median time until the team's first sell | **48 seconds** |
| team exits landing in the first 30 seconds | **42.7%** |
| what the team lets the price reach before selling | median **1.11×** |
| teams that genuinely try to run the coin up | **~1 in 7** |
| median coin's value 30 minutes after graduation | **about half** |

The typical team's entire plan is the graduation moment itself. They are not waiting for
anything, and they are not reacting to anything — nearly half decide before the first
half-minute is out.

**The crowd and the bots are not the same animal, and this one surprised us.**

When the team sells, ordinary one-off buyers *buy more*, and high-frequency wallets that
trade hundreds of coins *sell*. Opposite directions. For a while we had them lumped
together in one bucket, and they cancelled out, which made it look like nobody reacted to
anything at all. They do — in opposite directions.

**A handful of wallets are most of the "crowd".** Wallets that appear on five or more
coins are 6.5% of participants but make **42.8% of all trades**. One wallet has traded
276 different coins. That is infrastructure, not a crowd.

**The people who trade constantly make money. The people who show up once do not.**
Among participants who arrive after graduation, profit rises steadily with how many
different coins a wallet has traded:

| who they are | average per coin | how often they profit |
|---|---|---|
| trades 20+ coins (bots, operators) | **+19.8 SOL** | 69% |
| trades 5–19 coins | **+4.1 SOL** | 56% |
| trades 2–4 coins | −1.1 SOL | 53% |
| shows up for one coin | −11.5 SOL | 48% |

The top two are solid results. The bottom row is *not* — the one-off number swings wildly
between coins, so "retail loses" is a story the data does not yet support. What it does
support is that **the regulars win**.

And it fits the point above about direction: the wallets that sell when the team sells
are the same ones that profit. The wallets that buy into it are not.

**The regulars take a steady cut of everything.** Wallets that trade hundreds of coins
extract about **2.4% of every coin's total trading volume** — and that rate barely moves
whether the coin is quiet or busy, popular or ignored. It behaves like a toll rather than
a bet.

We first thought busy coins were where the damage happened, because the raw losses there
are much bigger. They are — but only because busy coins trade about 2.6× more money. Per
SOL traded, a quiet coin and a hyped one treat you the same. That is worth knowing before
chasing anything that looks like it is running.

**We cannot yet say whether the team makes money.** Not for analytical reasons — we
simply do not record enough. The team buys during the bonding curve, and we only have
that data for 39% of coins; where we do have it, we record how many times a wallet sold
but not how much it got. So the one actor everybody cares about has a half-missing
cost basis. Fixing it means recording one more number during the curve phase.

**We can predict when the team leaves. We cannot predict where the price goes.** This is
the single most important thing on this page. Exit timing has structure. Price does not —
it has failed eight separate ways (see below). Everything the system is good for follows
from that split.

**The exit alarm is the one thing that pays.** When it fires, the price is lower an hour
later **88%** of the time, and acting on it preserves a median **73%** of the position.
That is money *not lost*, which is the only kind this dataset reliably offers.

---

## What we tried that did not work

Each of these cost real time. They are written down so they only cost it once.

- **Predicting the 10× pump.** Eight independent attempts, from launch structure, order
  flow, chart shape, and crowd arrival. All coin-flips. The early tape simply does not
  contain it.
- **Buying the dip after the team sells.** The bounce is real — 39% of coins jump 50%
  within the hour — but every entry rule still loses money. The winners are too small and
  too rare to cover the losers.
- **Copying the team's own trades.** Returns 0.948× per round trip. Even at physically
  impossible zero-latency execution it loses.
- **Trading at any size.** Once you price in what your own order does to a thin pool, the
  break-even position is about **0.25 SOL**. Above that you are structurally losing.
- **Following "smart money".** Wallet quality is a real, persistent trait — good wallets
  stay good — but the effect ranks wallets without ever clearing the cost of trading them.
- **Social media signals.** Crowd arrival on-chain is a better, free, unfakeable measure
  of attention than any follower count, and it does not predict the pump either.
- **"Is it a real project?"** Coins with a website and a Twitter do slightly *worse*, not
  better. Memecoins pump because they are memes.
- **"Does a serious team give itself away?"** Still genuinely open. The test needs a
  signal that costs something to fake — a domain registered long before the coin, say.
  We thought we had one; it turned out to be measuring the age of *x.com* and *tiktok*
  for every coin that linked to a social profile instead of its own site. Now fixed
  going forward, but only 59 coins in the history have a real self-hosted domain, which
  is too few to answer it.

The pattern across all of them: **structure in this market is real, measurable, and
persistent — and it does not convert into a way to make money going long.**

---

## What we are working on now

Who actually wins and loses. Every trade records the SOL that moved, so we can add it up
per participant type and see exactly who pays whom. Nobody has asked that question of
this dataset yet, and unlike price prediction it does not require predicting anything —
it is just arithmetic on what already happened.

---

## The data we collect

| source | what it gives | when | recoverable if missed? |
|---|---|---|---|
| Pump.fun websocket — new coins | every launch, first 60s of buying | live | **yes** — re-derivable from chain |
| Pump.fun websocket — graduations | the migration event, our zero point | live | **yes** |
| Polling backstop | graduations the websocket dropped (~27%) | every few min | **yes**, but only for quieter coins |
| Helius / RPC — holders | who holds what at graduation | at graduation | **NO — gone forever** |
| Helius / RPC — swap tape | every trade after graduation | live + backfill | **yes** |
| Bonding-curve reconstruction | how each wallet built its position pre-launch | at graduation | partly — the window closes |
| Solana Tracker | price, liquidity, market cap | at graduation | **NO** for point-in-time values |
| Social capture | website live, domain age, Telegram size | at graduation | **NO — gone forever** |
| Funder tracing | who paid for the team's wallets | at graduation | **yes** |

**The right-hand column is the one that matters.** Anything marked NO is lost permanently
if the collector is switched off — you cannot go back and ask what a website looked like
last Tuesday. Roughly 98% of stored rows are the re-derivable kind; the irreplaceable
kind is well under 1% of the database and costs almost nothing to keep.

**Collectors RUNNING again from 2026-09-27**, after 34 days paused. That pause cost
roughly **33,200 graduations never seen** (~1,470 of them classic) — for scale, the entire
classic research population is 1,560 coins, so a month of running would have close to
doubled it. The on-chain part could have been re-derived; the holder, social and market
snapshots could not. They are simply gone.

**They are running PARTIALLY DEGRADED** — see `logs/DEGRADED_WINDOW.md`. The Solana
Tracker key expired during the pause, so bonding-curve records, buyer records and
market-state-at-graduation are NOT being collected for coins graduating right now, and
cannot be backfilled later. The swap tape, holders and social capture are unaffected.
The trap to watch: a coin missing bonding-curve data looks like a *thin coin*, not a
broken feed — that exact confusion cost 387 coins once before.

### How much we hold

| | |
|---|---|
| graduations analysed | 9,420 (2,090 classic pump.fun, 6,498 Mayhem) |
| the clean research population | **1,560** classic, organic coins |
| trades recorded | 15.5 million |
| wallets seen | 500,434 |
| database size | ~60 GB |

Classic pump.fun is only ~20 coins a day, which is why most questions here run out of
data before they run out of ideas.

---

## How this page is maintained

**Add to this page only when a finding changes what someone would DO.** Routine
measurements belong in `eval/NEGATIVE_RESULTS.md`, not here.

When something here turns out to be wrong, **strike it through and name what replaced
it** — never delete it. The record of being wrong is worth as much as the finding. The
precedent is #26 → #27: a result published one day and overturned the next, both kept.
