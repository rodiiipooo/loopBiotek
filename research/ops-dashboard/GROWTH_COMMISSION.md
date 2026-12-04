# Growth-protected sales commissions

Planning only; no spend, live quote or payout authorization. Does not override biology/CASCADE.md. Applies to fully prepaid mealworm and lawful edible mushroom products; retain distinct SKU units and biological pools.

## Quote and commission sequence

1. Load current full delivery book and actual biological inventory. Set permanent productive growth anchors, net growth targets, and dated floors **before** testing the order. Include newly financed permanent capacity when commissioned; do not lower the anchor after sales.
2. Enumerate dated procurement and production plans using bulk supplier packs, lead times, stage-specific survival/production kernels and physical resource limits. Simulate both existing and new obligations on the same path through the last commitment plus a positive recovery period. Require old obligations to be funded independently. Do not count the same stock or released flow twice.
3. Choose a business-approved plan on growth, residual cash, and opportunity cost, not salesperson payout. In each required downside path supply daily post-delivery protected stock, released SKU-specific flows (net of retention), incremental costs and resource/cash gates. Cost includes permanent population/culture additions, procurement, feed/substrate, labor, freight, packaging, equipment, fees, replacements and other incremental requirements. Do not double count ring-fenced cash. Future speculative orders and sales are not funding.
4. Compute the no-commission upstream economic/demand floor. Use the actual prepaid grid price. A quote below that floor fails. At the floor, commission is zero. If any required path fails, no commission is available; do not accept the order as modeled.
5. For each scenario, let P be cleared order revenue, K the sum of incremental dated costs, R refund/contingency reserve, M the greater of the absolute retained-cash target or percentage of P, and F the approved economic floor. Max commission is max(0, min over required scenarios of P-K-R-M, P-F, and minimum dated free cash)). All reserves and costs must be funded before payout. A conservative commission share increases smoothly from 10% to 50% of that free surplus as P increases; this policy is provisional. Not a gross sales rate. This base amount is then reduced by the first-delivery lead-time policy and the complete-grid monotonic cap below.
6. Recompute against the latest full-book reservations before acceptance, and again before releasing a commission. Use an atomic reservation transaction in a future production integration; this module does not reserve stock or cash. Never release more than remaining approved commission and revalidated free funds. No speculative future byproduct revenues count.

## Species-specific requirements

| Pool | Mealworms | Edible mushrooms |
| --- | --- | --- |
| Growth anchor | viable reproductive adults or stage-specific productive cohorts | viable clean master culture bank, strain-specific |
| Additional protected pools | recruitment pipeline, eggs/pupae, feed reserve | spawn bank, culture working stock, inoculation pipeline |
| Sale flow | eligible larvae by grade and delivery day | separately identified culture volume, spawn mass or fruit mass by species and date |
| Resource gate | bins, temperature, feed, capacity, labor | clean workspace, sterilization, substrate, incubation/fruiting slots, contamination/quality |
| Recovery horizon | at least the validated maturation/replacement lag | at least the validated culture/production recovery lag |

Use integer sale/stock quanta with documented units. Do not assume that fruit mass is convertible to viable master-culture stock. Dated growth floors must reflect age structure, minimum viable reserve and order-funded productive additions; daily-bps exponential floor is an explicit minimum, not a production forecast.

## API and pricing grid

Use `growth_commission.commission_gate` for each fully prepaid grid cell (SKU, delivery quantity, count, first lead, gap, actual price), with forecasts and policy supplied independently. For mealworms use `feed_funded_planning.evaluate_prepaid_commission` to compose the new screen with the existing approved quote floor and scenario checks; it demands 100% pass across the supplied downside scenarios. The generic mushroom gate requires an externally approved species-specific quote/production plan; no mushroom calibration is supplied.

Store per-cell required costs, retained growth floor, reserves, maximum commission, proposed commission, effective gross commission rate, and limiting scenario/diagnostics. Reprice or restrict cells which cannot fund the plan. To test a desired fixed-dollar commission, `price_for_commission` backsolves a cash-only prepaid floor; also check economic floor plus commission, demand ceiling and biology. Never raise a price above approved willingness-to-pay automatically.

Illustration only: $1,000 prepaid; $500 costs; $50 reserve; $100 retained cash; $650 approved no-commission floor. Maximum $350; base 30% of surplus = $105. With a 30-day lead and a 30-day half-value parameter, the local proposed payout is $52.50 before the monotone grid cap. An additional $200 stress cost reduces the economic cap to $150, base to $45 and local payout to $22.50. One missed growth or delivery floor makes commission zero even when revenue looks profitable.

Current limitations: the latest numerical retail grids and calibrated production forecasts are not included in the verified default-branch sources. No actual per-cell commission is approved. The required downside scenarios, growth rates, costs, retention targets, recovery horizons, and payout share policy require operator validation. Existing non-prepaid and legacy earthworm/quail workflows are unchanged.

Run `python3 research/ops-dashboard/test_growth_commission.py`.


## Lead-time preference (same SKU, quantity, delivery count and gap)

Salespeople must not earn more for an earlier initial delivery. Customer prices can decline with lead, so a simple multiplier alone does not guarantee monotone dollar payouts. Keep the actual economic ceiling unchanged and apply policy only to payouts.

Let B(L) be the growth-protected maximum times the progressive order-value share, rounded down to cents. Let H be a positive configurable half-value lead in days (provisional default 30). Local payout ceiling = floor(B(L)*L/(L+H)). This is not a final grid payout. Use `lead_commission_grid(rows, allowed_leads)` for every alternative in the configured lead family from the same inventory, existing book, quote snapshot, and policy. For eligible lead L, the grid payout is:

    floor(min(B(t) for eligible t >= L) * L/(L+H))

This suffix-minimum envelope keeps the payout nondecreasing with lead even when longer contracts have lower prices or lower affordable commission. It never raises a payout over the standalone safe ceiling. An eligible later zero ceiling forces earlier eligible payouts to zero. Ineligible cells are not sale offers; they pay zero and do not constrain other eligible cells. Ties can result from zero capacity or cent rounding. Do not independently quote the standalone local payout as a final commission; the result has lead_grid_review_required=True. Grid results remain planning-only and do not authorize payments. Re-evaluate the whole family whenever price, available stock, costs or the order book changes. Previously promised commissions must be reserved under their original contract terms rather than silently repriced.

The parameter H controls salesperson incentives, not biological growth. Calibrate it against observed production constraints and customer conversion; it is not an empirically fitted value. Examples with a constant $100 base and H=30: 7d $18.91; 14d $31.81; 30d $50; 60d $66.66; 90d $75; 180d $85.71, before any further envelope reduction. Neither the lead factor nor grid envelope changes the customer price.
