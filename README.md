# BTC Ledger — Dip Reversion + Equity Brake

[![make.fun bounty](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/jawaddevisser-coder/makefun-btc-ledger-20261205/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/jawaddevisser-coder/makefun-btc-ledger-20261205/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

Entry for **BTC Ledger: Trade 14 Assets, Keep the Most BTC**
([bounty](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)) —
a bot that starts with 1 BTC of paper money and trades ETH, SOL and RAY against
BTC on 15-minute candles, scored on final BTC × (1 − worst drawdown).

## The idea

The interim leaders all chase EMA trends — but on 15-minute candles these
BTC-quoted assets *mean-revert* (lag-1 return autocorrelation is negative for
ETH/SOL on the practice data), so trend bots bleed drawdown to whipsaws. This
bot does the opposite: it buys dips below the 12-bar SMA when the slow trend
isn't falling, exits fast on the bounce (take-profit +1.2%, stop-loss −1.5%,
or close back above the SMA), and caps equity drawdown at 2% with an equity
brake. Position sizes are volatility-scaled (ETH 48%, SOL 40%, RAY 32%).

## Files

- `main.py` — the bot (Python 3.13, stdlib only, deterministic, no network).
- `STRATEGY.md` — how the bot decides, in full.
- `ANALYSIS.md` — competitor analysis and practice-window backtests.
- `CHECK.md` — local verification results.
- `LICENSE` — MIT.

## Practice-window result (kit dev data, 1–4 Dec 2026)

| | Final BTC | Worst drawdown | Score | Trades |
|---|---|---|---|---|
| This bot | 1.0114 | 0.62% | **1.0051** | 16 |
| EMA-crossover archetype (leaders) | 1.012–1.020 | 3.3–7.3% | 0.945–0.978 | 11–32 |
| House momentum baseline | 0.716 | 28.4% | 0.512 | 530 |

## Run it

```sh
python3 main.py < candles.ndjson   # one JSON line in, one decision out
```
