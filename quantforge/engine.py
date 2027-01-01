"""Single-instrument, long-only daily simulation."""
from decimal import Decimal as D, ROUND_FLOOR
from statistics import mean, stdev
from math import sqrt


def hold(closes, invested):
    return True


def crossover(fast=5, slow=20):
    if not 0 < fast < slow:
        raise ValueError('Require 0 < fast < slow')

    def signal(closes, invested):
        return len(closes) >= slow and mean(closes[-fast:]) > mean(closes[-slow:])
    return signal


def reversion(window=10, discount=D('0.02')):
    if window < 2 or not 0 < discount < 1:
        raise ValueError('Invalid reversion parameters')

    def signal(closes, invested):
        if len(closes) < window:
            return False
        average = mean(closes[-window:])
        return closes[-1] < average * (1 if invested else 1-discount)
    return signal


def run(bars, signal, capital=100000, fee_bps=5, slip_bps=2, *, execution='python', depth=None):
    if execution == 'cpp':
        from .native import NativeBook
        with NativeBook(depth) as book:
            return _simulate(bars, signal, capital, fee_bps, slip_bps, book)
    if execution != 'python' or depth is not None:
        raise ValueError('Choose python or cpp execution. Depth requires cpp.')
    return _simulate(bars, signal, capital, fee_bps, slip_bps, None)


def _simulate(bars, signal, capital, fee_bps, slip_bps, book):
    if len(bars) < 2 or any(a.date >= b.date for a,b in zip(bars,bars[1:])):
        raise ValueError('Need at least two strictly ordered bars')
    capital, fee, slip = (D(str(v)) for v in (capital,fee_bps,slip_bps))
    if not all(v.is_finite() for v in (capital,fee,slip)) or capital <= 0 or not (
            0 <= fee < 10000 and 0 <= slip < 10000):
        raise ValueError('Invalid capital or costs')
    fee /= 10000
    slip /= 10000
    cash = peak = previous = capital
    basis = realized = fees = D(0)
    units = 0
    target = adding = False
    trades, curve, closes, returns = [], [], [], []
    for bar in bars:
        if bar.volume and (target != bool(units) or (target and adding)):
            price = bar.open * (1 + slip if target else 1 - slip)
            size = int((cash / (price * (1+fee))).to_integral_value(
                rounding=ROUND_FLOOR)) if target else units
            requested = size
            if book and size:
                size, price = book.execute(target, size, price)
            adding = target and size < requested
            gross = price * size
            cost = gross * fee
            if size:
                if target:
                    units += size
                    basis += gross + cost
                    cash -= gross + cost
                else:
                    cash += gross - cost
                    released = basis if units == size else basis * size / units
                    realized += gross - cost - released
                    basis -= released
                    units -= size
                fees += cost
                trades.append(dict(date=bar.date, side='BUY' if target else 'SELL',
                                   units=size, price=price, fee=cost, cash=cash, expired=requested-size))
        value = units * bar.close
        equity = cash + value
        peak = max(peak, equity)
        curve.append(dict(date=bar.date, close=bar.close, cash=cash, units=units,
                          position=value, equity=equity, realized=realized,
                          unrealized=value-basis, drawdown_pct=100*(equity/peak-1)))
        if closes:
            returns.append(float(equity/previous-1))
        previous = equity
        closes.append(bar.close)
        target = signal(tuple(closes), bool(units))
        if type(target) is not bool:
            raise ValueError('Strategy must return True or False')
    volatility = stdev(returns) if len(returns)>1 else 0
    summary = dict(final_equity=equity, total_return_pct=100*(equity/capital-1),
                   max_drawdown_pct=min(x['drawdown_pct'] for x in curve),
                   sharpe=mean(returns)*sqrt(252)/volatility if volatility else None,
                   fills=len(trades), fees=fees, realized=realized, unrealized=value-basis)
    return summary, curve, trades
