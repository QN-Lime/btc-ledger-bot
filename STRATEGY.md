# BTC Ledger — strategy

Entry: buy-and-hold with a crash guard (variant I).

## What it does

- On the first line for each asset (ETH, SOL, RAY) it buys 33% of total
  holdings, so after the first step it is ~99% invested, 1% in BTC, spread
  evenly across the three assets. It makes 3 trades in a normal run.
- After that it holds, except for two guards:
  - **Trailing stop, 5%**: if an asset's close falls more than 5% below the
    highest close since that position was opened, it sells the whole
    position (pct 100). It does not rebuy that asset afterwards.
  - **Equity drawdown guard, 5%**: if total holdings fall more than 5%
    below their peak, it sells every position it still holds.
- Everything is integer arithmetic on the pBTC price strings; no floats
  touch a price. No model is called, no network, stdlib only.

## Why this, and not trend-following

The practice window (2026-12-01 to 2026-12-04) was a smooth one-way
uptrend: ETH +9.5%, SOL +7.1%, RAY +9.9% against BTC, with step volatility
of only ~0.3–0.5% per 15 minutes — barely above the 0.3% fee per trade.
Every momentum variant tested (8/12/16-step lookbacks, 50–120 bps
thresholds) scored 0.92–0.95 on practice, below buy-and-hold, because
exiting on a dip cost more than it saved and re-entry filled at the next
open, after the move. The house momentum baseline scored 0.62 with 440
trades: pure whipsaw.

The 5% stop is the tightest guard that cost nothing on practice: stops at
2.5–4% fired on ordinary noise and cut the practice score to 0.99–1.02,
while 5% never fired (practice worst drawdown 2.45%), so variant I scores
exactly the same as pure buy-and-hold on practice (1.0544) and only pays
off if the unseen final window (2026-12-11 to 2026-12-14) actually falls.
That is a deliberate trade: this bot bets the final window looks more like
the practice window than like a crash, and only insures against a crash
bigger than 5%.

## Practice results (official practice dataset, exact-integer replay)

| variant | score | final BTC | worst DD | trades |
|---|---|---|---|---|
| I (this bot: BH + 5% stop/guard) | 1.0544 | 1.0809 | 2.45% | 3 |
| D (pure buy-and-hold) | 1.0544 | 1.0809 | 2.45% | 3 |
| H (BH + 4% stop) | 1.0185 | 1.0425 | 2.30% | 4 |
| G (BH + 3% stop) | 0.9879 | 1.0089 | 2.08% | 5 |
| E (12-step momentum) | 0.9485 | 0.9764 | 2.85% | 10 |
| B (16-step momentum) | 0.9449 | 0.9727 | 2.86% | 10 |
| A (8-step momentum) | 0.9397 | 0.9694 | 3.06% | 10 |
| house momentum baseline | 0.6209 | 0.7880 | 21.20% | 440 |

Practice scores do not count toward the places. The final window is a
different 72 hours and could reverse; no practice result guarantees a
final place. 7,332 submissions were already in at last check, for 3 paid
places ($30 / $14 / $6) — the odds are long.
