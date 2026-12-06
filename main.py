#!/usr/bin/env python3
# BTC Ledger bot: mean-reversion dip buyer with an equity brake.
#
# Idea (see STRATEGY.md): on 15-minute candles the three BTC-quoted assets
# mean-revert (lag-1 return autocorrelation is negative for ETH/SOL), while the
# interim leaders all chase EMA trends and bleed drawdown to whipsaws. This bot
# buys dips below the 12-bar SMA when the slow trend is not falling, exits fast
# on the bounce (TP / SMA recovery) or on a small stop, and never lets equity
# fall far from its peak, because score = final BTC x (1 - worst drawdown).
#
# Protocol (agent-fun/btc-ledger/v1): one JSON line in per candle, one JSON
# decision out, stdlib only, fully deterministic (no randomness, no network).
# Prices are exact Python integers in pBTC; EMA is IEEE float, deterministic.
#
# The bot mirrors the engine's ledger exactly (integer pBTC): fills happen at
# the open of the asset's next candle, 0.3% fee, buys rejected when the spend
# exceeds balance minus pending buys, sells capped at the position. That mirror
# is what sizes trades and drives the equity brake.

import json
import sys

STEP_MS = 15 * 60_000            # 900_000
SCALE = 10 ** 12                 # pBTC per BTC; qty is counted in 10^-12 units
START_PBTC = 10 ** 12            # 1 BTC
FEE_NUM = 9970                   # 0.3% fee
FEE_DEN = 10000
N_STEPS = 288                    # window length, final and practice alike

DIP_LOOK = 12                    # SMA window (bars)
DIP_NUM = 992                    # buy when close < SMA x 0.992 (-0.8%)
DIP_NUM_LATE = 995               # fallback if no trade filled by step 200 (-0.5%)
SLOW_K = 36                      # regime EMA length
REGIME_NUM = 9995                # slow EMA must be >= prev x 0.9995 (not falling)
TP_NUM = 1012                    # take profit +1.2% from fill price
SL_NUM = 985                     # stop loss -1.5% from fill price
BRAKE_NUM = 98                   # exit all when equity < peak x 0.98
MAX_HOLD = 96                    # bars (24h) then exit
TAIL = 8                         # no new entries in the last 8 steps
LATE_STEP = 200                  # step after which the dip fallback arms
BRAKE_COOLDOWN = 12              # bars without entries after a brake exit

# Buy size (% of total holdings), volatility-scaled from a 40% base:
# ETH ~0.31%/bar -> 48, SOL ~0.37%/bar -> 40, RAY ~0.46%/bar -> 32.
SIZE_PCT = {"ETH": 48, "SOL": 40, "RAY": 32}
ASSETS = ("ETH", "SOL", "RAY")

HOLD = {"action": "hold"}


def value_pbtc(qty, price):
    """value(q, p) = floor(q x p / 10^12), exactly as the engine defines it."""
    return qty * price // SCALE


class AssetState:
    __slots__ = ("closes", "ema", "ema_prev", "pending", "pos", "entry",
                 "since", "brake_until")

    def __init__(self):
        self.closes = []          # closes seen, integers (pBTC)
        self.ema = None           # slow EMA (float), seeded on first close
        self.ema_prev = None
        self.pending = None       # None or ("buy", spend, t) / ("sell", qty, t)
        self.pos = 0              # qty held, in 10^-12 units
        self.entry = None         # fill price (open) of the position, pBTC
        self.since = None         # line index at which the position filled
        self.brake_until = -1     # line index before which no new entries


class Bot:
    def __init__(self):
        self.balance = START_PBTC
        self.views = {a: AssetState() for a in ASSETS}
        self.latest_close = {}    # asset -> latest close (pBTC)
        self.first_t = None
        self.line_idx = -1        # counts lines answered (any asset)
        self.trades_filled = 0
        self.peak = START_PBTC    # peak of decision-time total holdings

    # -- ledger ---------------------------------------------------------
    def total_holdings(self):
        total = self.balance
        for a in ASSETS:
            q = self.views[a].pos
            if q and a in self.latest_close:
                total += value_pbtc(q, self.latest_close[a])
        return total

    def pending_spend(self):
        spent = 0
        for a in ASSETS:
            p = self.views[a].pending
            if p is not None and p[0] == "buy":
                spent += p[1]
        return spent

    def settle_pending(self, asset, t, open_):
        """A pending order fills at this line's open only when this line is the
        very next step after the decision (t == decided_t + STEP_MS); a later
        line means the asset had no candle at the next step and the order was
        rejected. Mirrors the engine."""
        view = self.views[asset]
        p = view.pending
        if p is None:
            return
        view.pending = None
        if t != p[2] + STEP_MS:
            return  # rejected: no_candle at the next step
        if p[0] == "buy":
            spend = p[1]
            qty = (spend * FEE_NUM // FEE_DEN) * SCALE // open_
            if qty <= 0:
                return  # rejected at the fill: zero quantity
            old = view.pos
            view.pos = old + qty
            self.balance -= spend
            if old == 0 or view.entry is None:
                view.entry = open_
            else:
                view.entry = (view.entry * old + open_ * qty) // (old + qty)
            view.since = self.line_idx
            self.trades_filled += 1
        else:  # sell
            qty = p[1]
            if qty > view.pos:
                qty = view.pos
            if qty <= 0:
                return
            proceeds = value_pbtc(qty, open_) * FEE_NUM // FEE_DEN
            self.balance += proceeds
            view.pos -= qty
            if view.pos == 0:
                view.entry = None
                view.since = None
            self.trades_filled += 1

    # -- decision -------------------------------------------------------
    def decide(self, asset, t, open_, close):
        view = self.views[asset]
        self.settle_pending(asset, t, open_)

        # Record this candle.
        view.closes.append(close)
        self.latest_close[asset] = close
        alpha = 2.0 / (SLOW_K + 1)
        if view.ema is None:
            view.ema = float(close)
            view.ema_prev = float(close)
        else:
            view.ema_prev = view.ema
            view.ema = alpha * close + (1.0 - alpha) * view.ema

        total = self.total_holdings()
        if total > self.peak:
            self.peak = total
        step = 0 if self.first_t is None else (t - self.first_t) // STEP_MS

        closes = view.closes
        held = view.pos > 0

        if held:
            # Equity brake first: protect the (1 - drawdown) multiplier.
            if total * 100 < self.peak * BRAKE_NUM:
                view.brake_until = self.line_idx + BRAKE_COOLDOWN
                return self._sell(view, total, close, t)
            # Take profit / stop loss vs the fill price.
            if close * 1000 >= view.entry * TP_NUM:
                return self._sell(view, total, close, t)
            if close * 1000 <= view.entry * SL_NUM:
                return self._sell(view, total, close, t)
            # Mean reversion complete: back at or above the short SMA.
            if len(closes) >= DIP_LOOK:
                if close * DIP_LOOK >= sum(closes[-DIP_LOOK:]):
                    return self._sell(view, total, close, t)
            # Stale position: do not carry it into the end of the window.
            if view.since is not None and self.line_idx - view.since >= MAX_HOLD:
                return self._sell(view, total, close, t)
            return HOLD

        # Not holding: entries only.
        if step >= N_STEPS - TAIL:
            return HOLD
        if self.line_idx < view.brake_until:
            return HOLD
        if len(closes) < SLOW_K + 2:
            return HOLD
        # Regime filter: slow EMA must not be falling.
        if view.ema * 10000 < view.ema_prev * REGIME_NUM:
            return HOLD
        # Dip: close below the short SMA by the threshold.
        dip_num = DIP_NUM
        if self.trades_filled == 0 and step >= LATE_STEP:
            dip_num = DIP_NUM_LATE  # guarantee at least one filled trade
        sma_sum = sum(closes[-DIP_LOOK:])
        if close * DIP_LOOK * 1000 >= sma_sum * dip_num:
            return HOLD
        # Size from total holdings; the engine rejects a buy whose spend
        # exceeds balance minus other pending buys, so check first.
        pct = SIZE_PCT[asset]
        spend = total * pct // 100
        if spend <= 0 or spend > self.balance - self.pending_spend():
            return HOLD
        view.pending = ("buy", spend, t)
        return {"action": "buy", "pct": pct}

    def _sell(self, view, total, close, t):
        qty = total * SCALE // close
        if qty > view.pos:
            qty = view.pos
        if qty <= 0:
            return HOLD
        view.pending = ("sell", qty, t)
        return {"action": "sell", "pct": 100}

    # -- main loop ------------------------------------------------------
    def run(self):
        src = sys.stdin.buffer
        out = sys.stdout
        while True:
            raw = src.readline()
            if not raw:
                return
            self.line_idx += 1
            line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
            decision = HOLD
            try:
                c = json.loads(line)
            except (ValueError, RecursionError):
                c = None
            if isinstance(c, dict):
                asset = c.get("asset")
                t = c.get("t")
                open_ = c.get("open")
                close = c.get("close")
                if (asset in self.views and type(t) is int
                        and isinstance(open_, str) and open_.isascii()
                        and open_.isdigit() and isinstance(close, str)
                        and close.isascii() and close.isdigit()
                        and len(open_) <= 20 and len(close) <= 20):
                    if self.first_t is None:
                        self.first_t = t
                    decision = self.decide(asset, t, int(open_), int(close))
            out.write(json.dumps(decision, separators=(",", ":")) + "\n")
            out.flush()


def main():
    Bot().run()


main()
