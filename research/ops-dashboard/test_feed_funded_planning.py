import unittest
from feed_funded_planning import (
    Order, Crop, reference_price, target_price, growth_requirement,
    procurement, corrective_options, feed_demand, crop_schedule, feed_balance,
    minimum_crop_modules, price_floor, evaluate_plan, ration_screen, independence,
    choose_plan, minimum_commitment,
)


class FeedFundedPlanningTests(unittest.TestCase):
    def test_reference_curve(self):
        a,b=reference_price(1000,20,.43),reference_price(2000,20,.43)
        self.assertTrue(a<b<2*a)

    def test_wait_and_frequency(self):
        def p(lead,gap): return target_price(Order(1000,6,lead,gap,"medium"),
                                            20,.43,.02,.005,.06)
        self.assertLess(p(180,30),p(30,30))
        self.assertGreater(p(30,5),p(30,30))

    def test_lower_price_reserve_and_adult_target(self):
        x=growth_requirement(1000,.20,.60,10,20,.2,.5)
        self.assertEqual(x["extra_larvae"],450)
        self.assertGreaterEqual(x["expected_recruits"],200)
        y=growth_requirement(1000,.20,.60,20,20,.2,.5)
        self.assertEqual(y["extra_larvae"],334)

    def test_transit_lots_and_no_increment(self):
        self.assertEqual(procurement(9000,1)["cost"],40)
        self.assertEqual(procurement(9001,1)["cost"],80)
        self.assertEqual(procurement(0,0,mortality=1)["heads"],0)
        self.assertFalse(procurement(1,0)["feasible"])

    def test_delay_increases_purchase(self):
        x=corrective_options(15000,{0:2,7:1,14:0})
        self.assertEqual([r["cost"] for r in x],[40,80,None])

    def test_age_specific_feed(self):
        ration={"adult":{"greens":.001},"larva_w5":{"greens":.002}}
        self.assertAlmostEqual(feed_demand([(1,"adult",100),(1,"larva_w5",100)],ration)[1,"greens"],.3)
        with self.assertRaises(ValueError):
            feed_demand([(0,"unknown",1)],ration)

    def crop(self):
        return Crop("greens",12,42,.15,.8,1,0,3,45,.1,True)

    def test_crop_lead_and_capacity(self):
        c=self.crop()
        x=crop_schedule(c,1,{0:12},50,20,8)
        self.assertTrue(x["feasible"])
        self.assertEqual(x["lots"][0][:2],(42,"greens"))
        self.assertAlmostEqual(x["lots"][0][2],1.44)
        self.assertFalse(crop_schedule(c,1,{0:12,10:1},50,100,0)["feasible"])

    def test_seed_floor(self):
        self.assertFalse(crop_schedule(self.crop(),1,{0:12},50,15,8)["feasible"])

    def test_expiry_and_no_floor_raiding(self):
        x=feed_balance(5,[(0,"greens",2,3)],{(1,"greens"):1.5}, {"greens":1})
        self.assertFalse(x["feasible"])
        self.assertAlmostEqual(x["shortage_kg"],.5)
        self.assertAlmostEqual(x["expired_kg"],1.)

    def test_bridge_and_module_backsolve(self):
        c=self.crop()
        kw=dict(crop=c,sowings_by_module={0:12},horizon=44,opening_seed=50,
                seed_floor=0,demand={(0,"greens"):1,(42,"greens"):2},
                feed_floors={},max_modules=3)
        self.assertIsNone(minimum_crop_modules(other_lots=[],**kw))
        x=minimum_crop_modules(other_lots=[(0,"greens",1,1)],**kw)
        self.assertEqual(x["modules"],2)
        self.assertEqual(x["capex"],90)

    def test_funding_and_opportunity_cost(self):
        x=price_floor([0,30],[.5,.5],[(0,60),(30,10)],.2,.25,
                      opportunity_pv=5)
        self.assertEqual(x["price"],120)
        self.assertIsNone(price_floor([30],[1],[(0,60)],.2,.25))
        self.assertGreater(price_floor([0],[1],[(0,40)],.2,0,
                                       opportunity_pv=10)["price"],50)

    def test_joint_scenario_and_demand_gate(self):
        order=Order(250,2,180,5,"medium")
        s=dict(weight=1.,baseline_feasible=True,breeder_growth_ok=True,
               released={(180,"medium"):250,(185,"medium"):250},
               existing={},feed={"feasible":True},crop_feasible=True,ration_feasible=True,cash_stress_ok=True)
        kw=dict(order=order,scenarios=[s],payment_days=[0],weights=[1],
                costs=[(0,40)],target=60,annual_return=.2,minimum_margin=.25,
                available_cash=0,reserve=0,evidence_approved=True)
        good=evaluate_plan(willingness_cap=70,**kw)
        self.assertTrue(good["planning_pass"])
        self.assertFalse(good["live_order_authorized"])
        self.assertFalse(evaluate_plan(willingness_cap=None,**kw)["planning_pass"])
        s["released"][185,"medium"]=249
        self.assertFalse(evaluate_plan(willingness_cap=70,**kw)["planning_pass"])


    def test_diet_and_independence(self):
        composition={"greens":{"dry_fraction":.1,"nutrients":{"protein":.2}},
                     "bran":{"dry_fraction":.9,"nutrients":{"protein":.15}}}
        x=ration_screen({"greens":1,"bran":1},composition,{"protein":.15},{},
                        {"greens":.2},["greens","bran"])
        self.assertTrue(x["feasible"])
        self.assertFalse(ration_screen({"greens":1},composition,{"protein":.15},{},
                                       {},["greens"])["feasible"])
        self.assertAlmostEqual(independence({"greens":1},{"bran":1},
                                            {"greens":.1,"bran":.9})["internal_dm_fraction"],.1)

    def test_commitment_tiers(self):
        self.assertEqual(minimum_commitment(89,{0:250,30:1500,90:4500}),1500)
        with self.assertRaises(ValueError):
            minimum_commitment(60,{0:100,30:50})

    def test_advance_independent_of_owner_cash(self):
        x=price_floor([0,30],[.5,.5],[(0,60)],.2,.25,available_cash=100)
        self.assertEqual(x["advance"],120)
        self.assertEqual(x["price"],120)

    def test_rank_only_feasible_funded_plans(self):
        a=dict(evaluation={"planning_pass":True,"finance":{"npv":10}},
               incremental_capex=20,opportunity_pv=2)
        b=dict(evaluation={"planning_pass":True,"finance":{"npv":100}},
               incremental_capex=200,opportunity_pv=0)
        self.assertEqual(choose_plan([a,b],50)["economic_npv"],8)


if __name__=="__main__":
    unittest.main()
