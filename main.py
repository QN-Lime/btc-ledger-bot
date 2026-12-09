# BTC Ledger bot (template; variants differ only in the constants below).
# Protocol agent-fun/btc-ledger/v1: one JSON candle line in, exactly one
# decision line out, stdlib only, integer prices (pBTC strings), no model calls.
# Strategy (variant I): buy-and-hold with a crash guard. On first sight of
# each asset (ETH, SOL, RAY vs BTC) buy 33% of total holdings E, then hold.
# A 5% trailing stop per asset (BH_STOP_BPS=500) and a 5% equity drawdown
# guard (DD_BPS=500) sell the whole position; no rebuy. The momentum branch
# below is inert in this variant (BH=True) and is kept only as the shared
# template code. Fills happen at the next candle's open with a 0.3% fee, so
# the bot mirrors the engine's ledger (balance, positions, pending orders)
# to size only orders that can actually fill.
import json
import sys

STEP_MS = 900_000
PBTC = 10 ** 12
HOLD = {"action": "hold"}

# --- variant parameters (edited per variant file) ---
N = 8
BUY_BPS = 80
SELL_BPS = -80
STOP_BPS = 150
BUY_PCT = 50
DD_BPS = 500
BH = True
BH_STOP_BPS = 500
BH_REBUY_BPS = 0

balance = PBTC
pos = {}        # asset -> qty in 1e-12 units
latest = {}     # asset -> latest close (int pBTC)
hist = {}       # asset -> list of closes
pending = {}    # asset -> (side, amount, t) amount: spend pBTC for buy, qty for sell
peak_close = {}  # asset -> max close since position opened
stopped = {}     # asset -> peak close at the stop-sell (BH mode)
equity_peak = PBTC


def equity():
    e = balance
    for a, q in pos.items():
        if q and a in latest:
            e += q * latest[a] // PBTC
    return e


def decide(line):
    global balance, equity_peak
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return HOLD
    if not isinstance(c, dict):
        return HOLD
    asset, t = c.get("asset"), c.get("t")
    o_s, k_s = c.get("open"), c.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not (isinstance(o_s, str) and o_s.isascii() and o_s.isdigit()
            and isinstance(k_s, str) and k_s.isascii() and k_s.isdigit()):
        return HOLD
    if len(o_s) > 20 or len(k_s) > 20:
        return HOLD
    o, k = int(o_s), int(k_s)

    # Settle this asset's pending order: it filled at this candle's open
    # only if this is the very next step; a later line means no_candle.
    pend = pending.pop(asset, None)
    if pend is not None:
        side, amount, pt = pend
        if t == pt + STEP_MS:
            if side == "buy":
                qty = (amount * 9970 // 10000) * PBTC // o if o else 0
                if qty:
                    balance -= amount
                    pos[asset] = pos.get(asset, 0) + qty
                    peak_close[asset] = k
            else:
                qty = min(amount, pos.get(asset, 0))
                if qty:
                    proceeds = qty * o // PBTC * 9970 // 10000
                    balance += proceeds
                    pos[asset] = pos.get(asset, 0) - qty
                    if pos[asset] <= 0:
                        pos.pop(asset, None)
                        peak_close.pop(asset, None)

    latest[asset] = k
    hist.setdefault(asset, []).append(k)
    if asset in peak_close and k > peak_close[asset]:
        peak_close[asset] = k

    e = equity()
    if e > equity_peak:
        equity_peak = e

    # Drawdown guard: exit everything when equity is DD_BPS below its peak.
    dd_guard = e * 10000 < equity_peak * (10000 - DD_BPS)

    held = pos.get(asset, 0) > 0

    if BH:
        if held:
            stop_hit = (BH_STOP_BPS and asset in peak_close
                        and k * 10000 < peak_close[asset] * (10000 - BH_STOP_BPS))
            if dd_guard or stop_hit:
                stopped[asset] = peak_close.get(asset, k)
                pending[asset] = ("sell", pos[asset], t)
                return {"action": "sell", "pct": 100}
            return HOLD
        if asset in stopped:
            if not BH_REBUY_BPS:
                return HOLD
            if k * 10000 < stopped[asset] * (10000 - BH_REBUY_BPS):
                return HOLD
            stopped.pop(asset, None)
        # Buy 33% of total holdings: above the 20% minimum trade size, and
        # 33% x 3 assets = ~99% invested on first sight of each asset.
        spend = e * 33 // 100
        avail = balance - sum(a for s, a, _ in pending.values() if s == "buy")
        if spend <= avail and spend >= e * 20 // 100:
            pending[asset] = ("buy", spend, t)
            return {"action": "buy", "pct": 33}
        return HOLD

    h = hist[asset]
    mom_bps = None
    if len(h) > N:
        ago = h[-1 - N]
        mom_bps = k * 10000 // ago - 10000

    if held:
        stop_hit = asset in peak_close and k * 10000 < peak_close[asset] * (10000 - STOP_BPS)
        mom_sell = mom_bps is not None and mom_bps < SELL_BPS
        if dd_guard or stop_hit or mom_sell:
            pending[asset] = ("sell", pos[asset], t)
            return {"action": "sell", "pct": 100}
        return HOLD

    if mom_bps is not None and mom_bps > BUY_BPS and not dd_guard:
        spend = e * BUY_PCT // 100
        avail = balance - sum(a for s, a, _ in pending.values() if s == "buy")
        if spend <= avail:
            pending[asset] = ("buy", spend, t)
            return {"action": "buy", "pct": BUY_PCT}
    return HOLD


def main():
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
