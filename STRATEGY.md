# STRATEGY.md — Dip Reversion + Equity Brake

## What the bot does

A mean-reversion dip buyer for ETH, SOL and RAY quoted in BTC, on 15-minute
candles. One position per asset at most. It buys a dip, exits fast on the
bounce, and refuses to give back equity — because the score is
final BTC × (1 − worst drawdown), so a shallow drawdown is worth as much as a
high final balance.

## Entry (per asset, independent)

- The asset's close is more than **0.8% below its 12-bar SMA**
  (`close × 12 × 1000 < sum(last 12 closes) × 992`, exact integer math).
- **Regime filter:** the 36-bar EMA is not falling
  (`EMA36 ≥ EMA36_prev × 0.9995`) — never catch a falling knife.
- Size is volatility-scaled from a 40% base of total holdings:
  **ETH 48%, SOL 40%, RAY 32%** (RAY is the most volatile per bar, ETH the
  calmest; measured on the practice window). A buy is only sent when its spend
  fits the BTC balance minus other pending buys, exactly as the engine rejects
  them.
- No new entries in the last 8 steps (an order on the last step never fills).
- Fallback: if no trade has filled by step 200, the dip threshold loosens to
  −0.5%, so the entry still clears the one-trade bar.

## Exit (one position per asset)

- **Take profit** +1.2% from the fill price, **stop loss** −1.5%.
- **Mean reversion complete:** close back at or above the 12-bar SMA → sell 100%.
- **Max hold** 96 bars (24 h) → sell 100%.
- **Equity brake:** if total holdings fall more than 2% below their peak,
  sell every position at once, then block new entries for that asset for
  12 bars. (Never triggered on the practice window — it is tail insurance.)

## Bookkeeping

The bot mirrors the engine's ledger in exact integer pBTC: balance, positions,
pending orders (a buy/sell decided on a line fills at the open of that asset's
next candle, 0.3% fee; an order whose asset has no candle at the next step is
rejected). Total holdings = balance + positions at latest closes; that is what
sizes trades and drives the brake. Warm-up: 38 closes per asset before the
first trade (EMA-36 + 2).

## Determinism

No randomness, no network, no time, no external state. Prices are compared as
integers; the EMA is IEEE float, recomputed identically on every run. Two runs
on the same candles give the same decision on every line.

## Practice-window result (kit grade-local, dev data 1–4 Dec 2026)

Final BTC **1.0114**, worst drawdown **0.62%**, score **1.0051**, 16 trades —
against 0.945–0.978 for EMA-crossover bots of the interim-leader archetype and
0.512 for the house momentum baseline (see ANALYSIS.md for the full table).
