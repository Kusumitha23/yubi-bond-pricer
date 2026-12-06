import unittest
from datetime import date
from decimal import Decimal as D, localcontext
from concurrent.futures import ThreadPoolExecutor
from src.engine import price, elasticity, fraction, schedule

TERM = dict(issue="2025-01-01", maturity="2027-01-01", frequency=1,
            face=100, coupon="0.05", basis="30E/360")
MARKET = {"settlement":"2025-01-01","yield":"0.05"}


class Pricing(unittest.TestCase):
    def test_par(self):
        self.assertAlmostEqual(D(price(TERM,MARKET)["dirty"]),D(100),places=30)

    def test_zero_coupon(self):
        result = price(dict(TERM,coupon=0),dict(MARKET,**{"yield":"0.10"}))
        self.assertAlmostEqual(D(result["dirty"]),D(100)/D("1.21"),places=25)

    def test_accrual(self):
        result = price(TERM,dict(MARKET,settlement="2025-07-01"))
        self.assertEqual(D(result["accrued"]),D("2.5"))
        self.assertAlmostEqual(D(result["clean"])+D(result["accrued"]),D(result["dirty"]),places=24)

    def test_delayed_coupon(self):
        term = dict(TERM,roll="following",holidays=["2026-01-01"])
        result = price(term,dict(MARKET,settlement="2026-01-01"),True)
        self.assertEqual(result["remaining_flows"][0]["payment"],"2026-01-02")
        self.assertEqual(D(result["accrued"]),5)
        self.assertEqual(len(price(term,dict(MARKET,settlement="2026-01-02"),True)["remaining_flows"]),1)

    def test_maturity(self):
        self.assertEqual(D(price(TERM,dict(MARKET,settlement=TERM["maturity"]))["dirty"]),0)

    def test_stub_eom(self):
        dates = schedule(date(2024,1,15),date(2024,8,31),2,True,"following",())
        self.assertEqual(dates[0][:2],(date(2024,1,15),date(2024,2,29)))
        self.assertEqual(dates[-1][2],date(2024,9,2))

    def test_day_counts(self):
        a,b = date(2024,2,28),date(2024,3,1)
        for basis,expected in [("ACT/360",D(2)/360),("ACT/365F",D(2)/365),("30E/360",D(3)/360)]:
            self.assertEqual(fraction(a,b,basis),expected)

    def test_yield_order(self):
        prices = [D(price(TERM,{**MARKET,"yield":str(D(i)/100)})["dirty"]) for i in range(-10,21)]
        self.assertTrue(all(a>b for a,b in zip(prices,prices[1:])))

    def test_invalid(self):
        price(TERM, MARKET)
        with self.assertRaises(ValueError):
            price(dict(TERM,frequency=True), MARKET)
        for value in ("-1","NaN","Infinity"):
            with self.assertRaises(ValueError):
                price(TERM,{**MARKET,"yield":value})

    def test_elasticity(self):
        self.assertEqual(D(elasticity([[100,110],[110,100]])),-1)
        self.assertEqual(D(elasticity([[110,100],[100,110]])),-1)
        with self.assertRaises(ValueError):
            elasticity([[100,1],[100,2]])

    def test_parallel_determinism(self):
        expected = price(TERM,MARKET)
        def quote(precision):
            with localcontext() as ctx:
                ctx.prec = precision
                return price(TERM,MARKET)
        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(list(pool.map(quote,range(5,25))),[expected]*20)
