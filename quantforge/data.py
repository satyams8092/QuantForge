"""Daily OHLCV input. Cached downloads are kept out of source control."""
import csv
import json
import os
import re
from dataclasses import dataclass, astuple
from datetime import date
from decimal import Decimal as D, InvalidOperation
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen


@dataclass(frozen=True)
class Bar:
    date: date
    open: D
    high: D
    low: D
    close: D
    volume: int


def validate(rows):
    bars = []
    for i, row in enumerate(rows, 2):
        try:
            day, *prices, volume = row
            o, h, l, c = map(D, prices)
            bar = Bar(date.fromisoformat(day), o, h, l, c, int(volume))
            if not all(p.is_finite() and p > 0 for p in (o,h,l,c)):
                raise ValueError
            if not (l <= min(o,c) <= max(o,c) <= h) or bar.volume < 0:
                raise ValueError
        except (TypeError, ValueError, InvalidOperation) as exc:
            raise ValueError(f'Invalid OHLCV row {i}') from exc
        bars.append(bar)
    bars.sort(key=lambda b: b.date)
    if any(a.date == b.date for a,b in zip(bars, bars[1:])):
        raise ValueError('Duplicate trading date')
    return bars


def load(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        reader.fieldnames = [x.lower().strip() for x in reader.fieldnames or []]
        fields = 'date open high low close volume'.split()
        if not set(fields).issubset(reader.fieldnames):
            raise ValueError('Expected CSV columns: ' + ','.join(fields))
        return validate([r[k] for k in fields] for r in reader)


def history(symbol, refresh=False):
    if not re.fullmatch(r'[A-Z0-9][A-Z0-9.-]{0,30}', symbol):
        raise ValueError('Invalid ticker')
    path = Path('data') / f'{symbol}.csv'
    if path.exists() and not refresh:
        return load(path)
    key = os.getenv('ALPHAVANTAGE_API_KEY') or 'demo'
    if symbol != 'IBM' and key == 'demo':
        raise ValueError('Set ALPHAVANTAGE_API_KEY or supply --csv')
    params = urlencode(dict(function='TIME_SERIES_DAILY', symbol=symbol, apikey=key))
    with urlopen('https://www.alphavantage.co/query?' + params, timeout=20) as f:
        obj = json.load(f)
    series = obj.get('Time Series (Daily)')
    if not series or obj.get('Meta Data', {}).get('2. Symbol') != symbol:
        raise ValueError('No matching series returned. Check ticker, API key or rate limit.')
    fields = ['1. open','2. high','3. low','4. close','5. volume']
    bars = validate([day, *(row[k] for k in fields)] for day,row in series.items())
    path.parent.mkdir(exist_ok=True)
    tmp = path.with_suffix('.tmp')
    with tmp.open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(Bar.__annotations__)
        writer.writerows(map(astuple, bars))
    tmp.replace(path)
    return bars
