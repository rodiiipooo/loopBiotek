import unittest
from growth_turnover import turnover_screen, uniform_quote, monthly_commitments


class TestGrowthTurnover(unittest.TestCase):
    def test_growth_ratio_and_existing_book(self):
        out = turnover_screen(100000, 20000, 2000, 3000, 20000, .05, .8)
        self.assertTrue(out["baseline_feasible"])
        self.assertAlmostEqual(out["total_sale_limit"], 8000)
        self.assertAlmostEqual(out["additional_sale_limit"], 5000)
        self.assertAlmostEqual(out["retained_growth_at_limit"], .10)
        self.assertFalse(out["live_order_authorized"])

    def test_floor_and_grade_cap(self):
        out = turnover_screen(100000, 20000, 2000, 0, 1000, .15, .8)
        self.assertEqual(out["total_sale_limit"], 3000)
        self.assertEqual(out["additional_sale_limit"], 1000)

    def test_fail_closed(self):
        for args in [(100, 5, 0, 0, 10, .1, .8),
                     (100, 20, 0, 15, 10, 0, .8),
                     (100, -1, 0, 0, 10, 0, 0)]:
            out = turnover_screen(*args)
            self.assertFalse(out["baseline_feasible"])
            self.assertEqual(out["additional_sale_limit"], 0)
        with self.assertRaises(ValueError):
            turnover_screen(100, 20, 0, 0, 10, 0, 1)

    def test_initial_lead_and_uniform_rounding(self):
        kwargs = dict(quantity=1000, count=3, lead=30, scale=12, exponent=.7,
                      wait_per_30d=.02, term_discount=.01, frequency_premium=0,
                      inflation=.03, treasury=.04, treasury_weight=.5,
                      financial_floor=36.01, willingness_cap=40)
        a = uniform_quote(gap=7, **kwargs)
        b = uniform_quote(gap=30, **kwargs)
        self.assertEqual(a["delivery_cents"], 1201)
        self.assertEqual(a["total_cents"], 3603)
        self.assertEqual(a["total_cents"], b["total_cents"])
        self.assertEqual(b["delivery_days"], [30, 60, 90])
        self.assertTrue(a["price_screen_pass"])

    def test_quote_reference_and_demand(self):
        base = dict(quantity=5, count=1, lead=0, gap=7, scale=12,
                    exponent=.7, wait_per_30d=0, term_discount=0,
                    frequency_premium=0, reference_quantity=5)
        self.assertEqual(uniform_quote(**base)["total_cents"], 1200)
        self.assertFalse(uniform_quote(**base)["price_screen_pass"])
        self.assertFalse(uniform_quote(**base, financial_floor=12.01,
                                      willingness_cap=12)["price_screen_pass"])

    def test_commitments_include_empty_month_and_exclude_unsigned(self):
        events = [dict(delivery_id="a", due="2026-12-10", net_cents=30000,
                       signed=True, recurring=True),
                  dict(delivery_id="b", due="2027-01-10", net_cents=30000,
                       signed=False, recurring=True),
                  dict(delivery_id="c", due="2027-01-15", net_cents=30000,
                       signed=True, recurring=False)]
        out = monthly_commitments(events, "2026-12-01", 3, 10000, 1)
        self.assertEqual(out["monthly_cents"], {202612:30000, 202701:0, 202702:0})
        self.assertEqual(out["average_cents"], 10000)
        self.assertFalse(out["target_pass"])
        self.assertTrue(monthly_commitments(events, "2026-12-01", 3, 10000, 0)["target_pass"])
        with self.assertRaises(ValueError):
            monthly_commitments(events+events, "2026-12-01", 3, 0, 0)


if __name__ == "__main__":
    unittest.main()
