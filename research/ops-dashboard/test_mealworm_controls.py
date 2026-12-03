"""Run: python3 research/ops-dashboard/test_mealworm_controls.py"""
import unittest
import mealworm_controls as m

class TestControls(unittest.TestCase):
    def test_measurement(self):
        self.assertEqual(m.biomass_count(1000, [(100,10),(200,20)])["estimated_heads"],10000)
        self.assertEqual(m.grade(19.05),"large")
        self.assertEqual(m.grade(32),"unclassified")
        with self.assertRaises(ValueError): m.biomass_count(5,[(100,10)])
        self.assertAlmostEqual(m.nutrient_per_lot(1000,.1,.65,{"protein":.5})["nutrient_g"]["protein"],17.5)
        self.assertGreater(m.sex_count_moments(1000,.5,.01)[1],m.sex_count_moments(1000,.5)[1])

    def test_prices(self):
        offer=dict(species=m.SPECIES,heads=1000,grade="medium",approved=True,
                   available=True,source="fixture",observed_on="2026-12-03",shipping=0,merchandise=9.49)
        self.assertEqual(m.competitive_ceiling([offer],1000,"medium",0),7.11)
        self.assertIsNone(m.competitive_ceiling([dict(offer,shipping=None)],1000,"medium",0))
        self.assertIsNone(m.competitive_ceiling([offer],1000,"large",0))
        self.assertIsNone(m.competitive_ceiling([dict(offer,species="earthworm")],1000,"medium",0))
        self.assertIsNone(m.competitive_ceiling([offer],1000,"medium",8))
        self.assertEqual(m.mixed_value_bounds(1000,{"small":.01,"large":.02}),
                         {"low":10,"high":20,"estimate":None})
        self.assertAlmostEqual(m.mixed_value_bounds(1000,{"small":.01,"large":.02},
                              {"small":.5,"large":.5})["estimate"],15)
        with self.assertRaises(ValueError): m.mixed_value_bounds(1000,{"small":.01},{"small":.5})
        self.assertLess(m.retention_value(1,1.0619,.95,30,.2,0),0)

    def test_finance(self):
        # Day-zero prepayment replaces, not duplicates, first installment.
        a=m.contract_screen([0,30,60],[1,1,1],[(0,12),(30,2),(60,2)],10,.2,20,5,10)
        self.assertTrue(a["financial_screen_pass"])
        self.assertFalse(a["live_order_authorized"])
        self.assertEqual(a["recovery_day"],30)
        b=m.contract_screen([30,60],[1,1],[(0,12)],10,.2,5,0,10)
        self.assertGreater(b["npv"],0)
        self.assertFalse(b["financial_screen_pass"])
        self.assertFalse(m.contract_screen([0],[1],[(0,1)],2,.2,0,0,None)["financial_screen_pass"])
        self.assertEqual(m.expansion_budget([500,300,400],200,.5),50)

    def test_capacity(self):
        f={(30,"small"):1000,(60,"small"):600}
        e={(30,"small"):500,(60,"small"):500}
        self.assertEqual(m.residual_capacity(f,e,{(30,"small"):100,(60,"small"):100})["max_additional"],1)
        self.assertFalse(m.residual_capacity(f,e,{(60,"large"):10})["feasible"])
        self.assertFalse(m.residual_capacity(f,{(60,"small"):601},{(30,"small"):1})["feasible"])


    def test_bulk_opportunity(self):
        # Forty alternative lots at $7.24 contribution, full-capacity bulk.
        d=m.small_lot_displacement(10000,10000,250,7.24,[(.5,40),(.5,0)])
        self.assertEqual(d["expected_displaced_lots"],20)
        self.assertAlmostEqual(d["opportunity_cost_pv"],144.8)
        # If alternative demand fits residual capacity, no displacement.
        self.assertEqual(m.small_lot_displacement(10000,1000,250,7.24,[(1,10)])["opportunity_cost_pv"],0)
        a=m.bulk_price_screen(41.5,144.8,0,1,41.5,44.99,True,True,.03896,10000)
        self.assertEqual(a["minimum_package_price"],186.30)
        self.assertEqual(a["status"],"split_defer_or_decline")
        self.assertEqual(m.bulk_price_screen(10,5,5,1,12,20,False,True)["status"],"hold_biology")
        self.assertEqual(m.bulk_price_screen(10,5,5,1,12,20,True,False)["status"],"hold_evidence")
        self.assertEqual(m.bulk_price_screen(10,5,5,1,12,20,True,True)["status"],"price_interval_exists")
        self.assertFalse(a["live_order_authorized"])

if __name__=="__main__":
    unittest.main()
