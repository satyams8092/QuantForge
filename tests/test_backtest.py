import unittest
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory

from quantforge.data import load, validate
from quantforge.engine import crossover, hold, reversion, run
from quantforge.__main__ import report


def sample(*prices):
    return validate((f'2024-01-{i:02}',p,p,p,p,100) for i,p in enumerate(prices,1))


class BacktestTests(unittest.TestCase):
    def test_next_open_and_mark(self):
        bars = validate([('2024-01-01',5,5,5,5,10),('2024-01-02',10,15,9,13,20)])
        summary, curve, trades = run(bars, hold, 105, 0, 0)
        self.assertEqual(trades[0]['date'], bars[1].date)
        self.assertEqual(trades[0]['price'], 10)
        self.assertEqual(curve[1]['units'], 10)
        self.assertEqual(curve[1]['cash'], 5)
        self.assertEqual(summary['final_equity'], 135)
        self.assertEqual(summary['unrealized'], 30)

    def test_costs_both_sides(self):
        s, curve, trades = run(sample(9,10,12), lambda c,pos: len(c)==1, 100,100,100)
        # 9 at 10.10 plus 0.909 fee. Sell 9 at 11.88 less 1.0692.
        self.assertEqual([t['price'] for t in trades],[D('10.10'), D('11.88')])
        self.assertEqual(s['fees'], D('1.9782'))
        self.assertEqual(s['realized'],D('14.0418'))
        self.assertEqual(s['final_equity'],D('114.0418'))
        self.assertEqual(s['unrealized'],0)
        for row in curve:
            self.assertGreaterEqual(row['cash'],0)
            self.assertEqual(row['equity'],100+row['realized']+row['unrealized'])

    def test_no_future_data(self):
        bars = sample(3,4,6,1,2,9)
        for signal in [hold,crossover(1,2),reversion(2)]:
            full = run(bars,signal)
            self.assertEqual(full[1][:4],run(bars[:4],signal)[1])
        self.assertEqual(run(bars,crossover(1,2))[2][0]['date'],bars[2].date)

    def test_drawdown(self):
        self.assertEqual(run(sample(10,10,20,15),hold,100,0,0)[0]['max_drawdown_pct'],-25)

    def test_unaffordable_and_zero_volume(self):
        self.assertFalse(run(sample(10,20),hold,5)[2])
        bars = validate([('2024-01-01',5,5,5,5,10),('2024-01-02',10,10,10,10,0)])
        self.assertFalse(run(bars,hold)[2])

    def test_signals(self):
        s = reversion(2)
        self.assertTrue(s([100,90],False))
        self.assertTrue(s([100,99],True))
        self.assertFalse(s([99,100],True))
        self.assertFalse(crossover()([2,3],False))

    def test_invalid(self):
        with self.assertRaises(ValueError): crossover(5,5)
        with self.assertRaises(ValueError): run(sample(1,2),hold,fee_bps=-1)
        with self.assertRaises(ValueError): run(sample(1),hold)
        with self.assertRaises(ValueError): validate([('2024-02-01',10,8,7,7,1)])
        with self.assertRaises(ValueError): validate([('2024-02-01',1,1,1,1,1)]*2)

    def test_csv_and_report(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'stock.csv'
            path.write_text('Date,Open,High,Low,Close,Volume\n2024-01-02,4,4,4,4,1\n2024-01-01,2,2,2,2,3\n')
            bars = load(path)
            self.assertEqual(bars[0].close,2)
            report(path.parent,'<stock>',{'sma':run(bars,crossover())},'test')
            self.assertIn('&lt;stock&gt;',path.with_name('index.html').read_text(encoding='utf8'))
            self.assertEqual(len(path.with_name('sma_trades.csv').read_text().splitlines()),1)
