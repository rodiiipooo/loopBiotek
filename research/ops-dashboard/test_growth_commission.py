"""Run: python3 research/ops-dashboard/test_growth_commission.py"""
import unittest
from copy import deepcopy
from growth_commission import (Order, GrowthTarget, commission_gate,
                               price_for_commission, progressive_share_bps, lead_commission_grid)


class GateTests(unittest.TestCase):
    def setUp(self):
        self.order=Order("mealworm:large",100,3,2,2,100000)
        self.existing={(3,"mealworm:large"):20,(7,"mealworm:large"):30}
        self.horizon=9
        self.days=range(self.horizon+1)
        self.targets={"breeders":GrowthTarget(100,100,{d:0 for d in self.days})}
        self.s=dict(stock={d:{"breeders":130} for d in self.days},
                    released={**self.order.deliveries(),**self.existing},
                    resource_ok={d:True for d in self.days},
                    cash_floor_ok={d:True for d in self.days},
                    incremental_costs={d:5000 for d in self.days},
                    baseline_ok=True)

    def run_gate(self, **kwargs):
        args=dict(order=self.order,existing=self.existing,targets=self.targets,
                  scenarios=[self.s],horizon=self.horizon,recovery_days=2,
                  retained_cents=10000,retained_bps=1000,refund_reserve_cents=5000,
                  upstream_floor_cents=65000,evidence_approved=True,plan_approved=True)
        args.update(kwargs)
        return commission_gate(**args)

    def test_binding_cash_or_upstream_floor(self):
        r=self.run_gate()
        self.assertTrue(r["planning_pass"])
        self.assertEqual(r["maximum_commission_cents"],35000)
        self.assertEqual(r["base_commission_cents"],10500)
        self.assertEqual(r["proposed_commission_cents"],656)
        self.assertFalse(r["payout_authorized"])

    def test_growth_breach_after_final_delivery(self):
        self.s["stock"][9]["breeders"]=100
        r=self.run_gate()
        self.assertFalse(r["planning_pass"])
        self.assertEqual(r["maximum_commission_cents"],0)

    def test_joint_existing_and_candidate(self):
        self.existing[(2,"mealworm:large")]=1
        self.assertFalse(self.run_gate()["planning_pass"])

    def test_resource_or_evidence_failure(self):
        self.assertFalse(self.run_gate(evidence_approved=False)["planning_pass"])
        self.s["resource_ok"][4]=False
        self.assertFalse(self.run_gate()["planning_pass"])

    def test_missing_day_fails_closed(self):
        del self.s["stock"][8]
        with self.assertRaises(ValueError):
            self.run_gate()

    def test_worst_case_costs(self):
        stress=deepcopy(self.s)
        stress["incremental_costs"][8]+=20000
        r=self.run_gate(scenarios=[self.s,stress])
        self.assertTrue(r["planning_pass"])
        self.assertEqual(r["maximum_commission_cents"],15000)

    def test_price_floor_and_larger_orders(self):
        self.assertEqual(price_for_commission(70000,5000,10000,1000,15000),100000)
        self.assertGreater(progressive_share_bps(200000),progressive_share_bps(100000))
        self.assertEqual(self.run_gate(upstream_floor_cents=100000)["maximum_commission_cents"],0)

    def test_mushroom_distinct_pools(self):
        order=Order("oyster:fruit:100g",100,3,2,2,100000)
        self.s["released"]=order.deliveries()
        self.s["stock"]={d:{"master_culture":130,"spawn":200} for d in self.days}
        targets={"master_culture":GrowthTarget(100,100,{d:0 for d in self.days}),
                 "spawn":GrowthTarget(150,0,{d:0 for d in self.days})}
        self.assertTrue(self.run_gate(order=order,existing={},targets=targets)["planning_pass"])
        self.s["stock"][5]["master_culture"]=10
        self.assertFalse(self.run_gate(order=order,existing={},targets=targets)["planning_pass"])

    def test_horizon_covers_old_book(self):
        with self.assertRaises(ValueError):
            self.run_gate(recovery_days=3)


    def test_mealworm_quote_adapter(self):
        from feed_funded_planning import Order as MealwormOrder, evaluate_prepaid_commission
        self.s.update(existing=self.existing, weight=1., baseline_feasible=True,
                      breeder_growth_ok=True, feed={"feasible":True},
                      crop_feasible=True, ration_feasible=True, cash_stress_ok=True)
        def quote():
            return evaluate_prepaid_commission(
                MealwormOrder(100,3,2,2,"mealworm:large"), [self.s],
                [(d,50.) for d in self.days], 100000, 1100., 0., .1,
                0., 0., self.targets, 9, 2, 10000, 1000, 5000,
                evidence_approved=True)
        self.assertEqual(quote()["commission"]["maximum_commission_cents"],35000)
        self.s["stock"][9]["breeders"]=100
        self.assertFalse(quote()["commission"]["planning_pass"])
        self.s["incremental_costs"][0]=4999
        with self.assertRaises(ValueError):
            quote()


    def test_lead_grid_decreasing_price_cannot_reverse_payout(self):
        rows=[]
        for lead,price in [(2,100000),(4,80000),(6,70000)]:
            o=Order("mealworm:large",100,3,lead,2,price)
            h=lead+6
            days=range(h+1)
            s=deepcopy(self.s)
            s.update(stock={d:{"breeders":200} for d in days},
                     released=o.deliveries(),
                     resource_ok={d:True for d in days},
                     cash_floor_ok={d:True for d in days},
                     incremental_costs={d:0 for d in days})
            t={"breeders":GrowthTarget(100,100,{d:0 for d in days})}
            r=self.run_gate(order=o,existing={},horizon=h,targets=t,
                            scenarios=[s],upstream_floor_cents=20000)
            self.assertTrue(r["planning_pass"])
            rows.append((o,r))
        out=lead_commission_grid(rows,[2,4,6])
        values=[r["grid_commission_cents"] for r in out.values()]
        self.assertLess(values[0],values[1])
        self.assertLess(values[1],values[2])
        for r in out.values():
            self.assertLessEqual(r["grid_commission_cents"],r["proposed_commission_cents"])
            self.assertFalse(r["payout_authorized"])
        with self.assertRaises(ValueError):
            lead_commission_grid(rows[:2],[2,4,6])

    def test_later_feasible_zero_cap_forces_earlier_zero(self):
        early=self.run_gate()
        o=Order("mealworm:large",100,3,3,2,100000)
        s=deepcopy(self.s)
        s["released"]={**o.deliveries(),**self.existing}
        s["released"][(3,"mealworm:large")]=120
        s["released"][(7,"mealworm:large")]=130
        late=self.run_gate(order=o,scenarios=[s],upstream_floor_cents=100000)
        self.assertTrue(late["planning_pass"])
        out=lead_commission_grid([(self.order,early),(o,late)],[2,3])
        self.assertEqual(out[2]["grid_commission_cents"],0)
        self.assertEqual(out[3]["grid_commission_cents"],0)


if __name__=="__main__":
    unittest.main()
