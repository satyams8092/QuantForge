import argparse
import csv
from datetime import date
from html import escape
from pathlib import Path

from .data import history, load
from .engine import run, hold, crossover, reversion


def write_csv(path, rows, columns):
    with path.open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def report(out, label, results, settings):
    out.mkdir(exist_ok=True, parents=True)
    summaries = []
    lines, rows = '', ''
    ledgers = []
    values = [p['equity'] for _,curve,_ in results.values() for p in curve]
    low, high = min(values), max(values)
    for color,(name,(summary,curve,trades)) in zip(
            ['#34d7b1','#fac465','#9eb3ff'], results.items()):
        summaries.append(dict(strategy=name, **summary))
        write_csv(out/f'{name}_daily.csv', curve, curve[0].keys())
        write_csv(out/f'{name}_trades.csv', trades, 'date side units price fee cash expired'.split())
        points = ' '.join(f'{i*960/(len(curve)-1):.2f},{float(245-230*(p["equity"]-low)/(high-low or 1)):.2f}'
                          for i,p in enumerate(curve))
        lines += f'<polyline points="{points}" stroke="{color}" fill="none" stroke-width="2.5"/>'
        cells = ''.join('<td>'+('—' if v is None else str(v) if isinstance(v,int)
                               else f'{v:,.2f}')+'</td>' for v in summary.values())
        rows += f'<tr><td style="color:{color}">{name}</td>{cells}</tr>'
        print(f"{name:12} equity {summary['final_equity']:,.2f}   return {summary['total_return_pct']:+.2f}%   fills {len(trades)}")
        records = ''.join(
            f"<tr><td>{t['date']}</td><td>{t['side']}</td><td>{t['units']}</td>"
            f"<td>{t['price']:,.4f}</td><td>{t['fee']:,.2f}</td><td>{t['cash']:,.2f}</td><td>{t['expired']}</td></tr>"
            for t in trades)
        last = curve[-1]
        ledgers.append(f"""<details><summary style="color:{color}">{name} · {len(trades)} fills</summary>
        <p>Ending cash {last['cash']:,.2f} · {last['units']} shares worth {last['position']:,.2f}</p>
        <div><table><tr><th>Date</th><th>Side</th><th>Units</th><th>Price</th><th>Fee</th><th>Cash after</th><th>Expired</th></tr>
        {records}</table></div></details>""")
    write_csv(out/'summary.csv', summaries, summaries[0].keys())
    start, end = curve[0]['date'], curve[-1]['date']
    page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
    <title>QuantForge | Backtest</title><style>
    body{{background:#09121f;color:#eff6ff;font:16px system-ui;max-width:1080px;margin:5% auto;padding:20px}}
    p,small,th{{color:#a2b7ce}}b{{color:#34d7b1}}section{{background:#111f30;padding:24px;border-radius:12px}}
    svg{{width:100%;background:repeating-linear-gradient(#253447 0 1px,transparent 1px 25%)}}
    table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}
    td,th{{padding:14px 7px;text-align:right;border-bottom:1px solid #27364b}}
    td:first-child,th:first-child{{text-align:left}}div{{overflow:auto}}details{{padding:14px 0;border-bottom:1px solid #27364b}}summary{{cursor:pointer}}</style>
    <b>◈ QuantForge</b> &nbsp; / &nbsp; Backtest
    <h1>{escape(label)} · {len(curve)} sessions</h1><p>{escape(settings)}</p>
    <section>Portfolio equity &nbsp; <small>Range {low:,.2f} – {high:,.2f}</small>
    <svg viewBox="0 0 960 260">{lines}</svg>{start}<span style="float:right">{end}</span></section>
    <div><table><tr><th>Strategy</th><th>Equity</th><th>Return %</th><th>Drawdown %</th>
    <th>Sharpe</th><th>Fills</th><th>Fees</th><th>Realized</th><th>Unrealized</th></tr>{rows}</table></div>
    <h3>Trade history</h3>{''.join(ledgers)}<p>Simulated next-open fills. Open positions marked at the final close. Amounts in quote currency.
    No dividends or split processing. Sharpe assumes 252 sessions and zero risk-free rate.</p>"""
    (out/'index.html').write_text(page, encoding='utf8')


def main():
    parser = argparse.ArgumentParser(description='Compare daily long-only strategies')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--csv',type=Path)
    source.add_argument('--symbol',default='IBM',type=str.upper)
    parser.add_argument('--refresh',action='store_true')
    parser.add_argument('--start',type=date.fromisoformat)
    parser.add_argument('--end',type=date.fromisoformat)
    parser.add_argument('--capital',default='100000')
    parser.add_argument('--fee-bps',default='5')
    parser.add_argument('--slip-bps',default='2')
    parser.add_argument('--fast',type=int,default=5)
    parser.add_argument('--slow',type=int,default=20)
    parser.add_argument('--strategy',choices=['all','hold','sma','reversion'],default='all')
    parser.add_argument('--execution',choices=['python','cpp'],default='python')
    parser.add_argument('--depth',type=int,help='Synthetic shares available per open (cpp only)')
    parser.add_argument('--out',type=Path)
    args = parser.parse_args()
    try:
        bars = load(args.csv) if args.csv else history(args.symbol,args.refresh)
        bars = [b for b in bars if (not args.start or b.date>=args.start)
                and (not args.end or b.date<=args.end)]
        strategies = {'hold':hold,'sma':crossover(args.fast,args.slow),'reversion':reversion()}
        results = {k:run(bars,s,args.capital,args.fee_bps,args.slip_bps, execution=args.execution, depth=args.depth)
                   for k,s in strategies.items() if args.strategy in ('all',k)}
        label = args.csv.name if args.csv else args.symbol
        settings = (f'Execution {args.execution} · Synthetic depth {args.depth or "unlimited"} · Capital {args.capital} · Fees {args.fee_bps} bps · Slippage {args.slip_bps} bps'
                    f' · SMA {args.fast}/{args.slow} · Reversion 10 sessions / 2%')
        out = args.out or Path('reports')/label/args.strategy
        if not args.out and args.execution == 'cpp':
            out = out / ('cpp-' + str(args.depth or 'full'))
        report(out,label,results,settings)
        print((out/'index.html').resolve())
    except (RuntimeError,OSError,ValueError,ArithmeticError,KeyError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
