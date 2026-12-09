# BTC Ledger bot

make.fun competition `u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4`:
trade ETH, SOL and RAY against BTC on 15-minute candles, starting from
1.0 BTC of paper money. Score = final BTC × (1 − worst drawdown).
Free entry, $50 pool (1st $30 / 2nd $14 / 3rd $6), entries close
2026-12-11 12:00 UTC, result due 2027-01-05.

## The bot

`main.py` (Python 3.13, standard library only) buys 33% of total holdings
in each of ETH, SOL and RAY on first sight, then holds, with a 5% trailing
stop per asset and a 5% equity drawdown guard. See `STRATEGY.md` for the
reasoning and the practice results. It answers every input line with
exactly one JSON decision, never crashes on a malformed line (answers
hold), and never calls a model or the network.

## Grade locally

From the unpacked kit directory:

```
node cli/makefun.mjs grade-local --kit . --bot /path/to/this/repo --driver docker
```

(`--driver process` needs a `python3.13` binary; this VM has Python 3.12.3
and no Docker, so local verification here used an exact-integer replay of
the house engine instead — see the prep folder's `sim.py`.)
