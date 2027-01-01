import unittest
from decimal import Decimal as D

from quantforge.engine import run, hold, crossover, reversion
from quantforge.data import validate
from quantforge.native import NativeBook, BINARY


def bars(prices):
    return validate((f'2025-01-{i:02}',p,p,p,p,5000) for i,p in enumerate(prices,1))


@unittest.skipUnless(BINARY.is_file(), 'Build exchange first')
class NativeTests(unittest.TestCase):
    def test_native_matches_python(self):
        series = bars(['10.1234','11.17','9.90','12','11','8','13','7'])
        for strategy in (hold, crossover(1,2), reversion(2)):
            with self.subTest(strategy=strategy):
                self.assertEqual(run(series,strategy),run(series,strategy,execution='cpp'))

    def test_limited_depth_average_cost(self):
        # Buy 2 at 10 and 2 at 12. Sell 2 at 15 and 2 at 9.
        series = bars([10,10,12,15,9])
        s, daily, trades = run(series,lambda c,_: len(c)<3,100,0,0,execution='cpp',depth=2)
        self.assertEqual([t['expired'] for t in trades],[8,4,2,0])
        self.assertEqual([x['units'] for x in daily],[0,2,4,2,0])
        self.assertEqual(daily[3]['realized'],8)
        self.assertEqual(daily[3]['unrealized'],8)
        self.assertEqual(s['final_equity'],104)
        self.assertEqual(s['realized'],4)

    def test_expiry_does_not_leave_resting_order(self):
        with NativeBook(3) as book:
            self.assertEqual(book.execute(True,10,D('5.125')),(3,D('5.125')))
            self.assertEqual(book.execute(False,1,D('8')),(1,D('8')))

    def test_invalid_depth_and_overflow(self):
        with self.assertRaises(ValueError):
            NativeBook(0)
        with NativeBook() as book:
            with self.assertRaises(ValueError):
                book.execute(True,2**63,D(1))
        with self.assertRaises(ValueError):
            run(bars([1,2]),hold,depth=5)

    def test_reversal_after_partial_buy(self):
        _,daily,trades = run(bars([5,5,6,7]),lambda c,_:len(c)==1,
                             100,0,0,execution='cpp',depth=2)
        self.assertEqual([t['side'] for t in trades],['BUY','SELL'])
        self.assertEqual(daily[-1]['cash'],102)
