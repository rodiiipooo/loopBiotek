# Order-funded mealworm and feed capacity — research integration

Status: planning only. This branch is not a storefront, purchase approval, or change to biology/CASCADE.md. Supersedes the fixed competitor-percentage discount **for the new mealworm pricing method only**; historical quotes and other species' methods remain intact. Existing operational gates must not be bypassed.

## Reconciled methods and decisions

| Method | Decision | Source / implementation |
|---|---|---|
| Supplier pack | $40 for 10,000 shipped larvae, 10% transit mortality | Operator planning assumptions, not a landed quote or reliability bound; procurement() rounds whole packs |
| Growth by stage | Preserve separate egg, larva by age/grade, pupa, adult by age/sex | MEALWORM_SUBSCRIPTION_RESEARCH.md; external cohort scenario inputs required |
| Reproductive performance | 27 C study benchmark 5.24–5.25 eggs/female/day, hatch .7399; 29 and 31 C distinct treatments | DOI 10.1093/jee/toae298; experimental treatment means, not interchangeable with adult-day regression |
| Growth contribution | Gross productive adult recruits/sales; conversion from retained larvae, not total headcount growth | growth_requirement(); 20% and 60% recruitment illustrative; net adult growth also requires losses and replacement accounted for |
| Pricing | Retire fixed 75% competitor ceiling in new method; use own next-day grade curve, observed demand cap | reference_price(), target_price(); no automatic acceptance with absent demand approval |
| Forward valuation | Optional inflation and adjustable Treasury link; payment-event discount separately | target_price() accepts annual effective rate, not raw Treasury bill bank-discount yield. Historical fair_prepaid remains legacy |
| Lead commitments | Monotone total volume tiers plus $40 minimum cleared advance | minimum_commitment(), price_floor(); longer wait may require more volume but no invented demand evidence |
| Feed scaling | Preserve upstream cascade floors and ration constraints | ORDER_CONTROL.md, nutrient_network.py; feed_demand(), minimum_crop_modules() extend to dated quantities |
| Seed and propagation | Track seed in count units; seed returned by actual separately allocated harvest | README Modules 5–6; crop_schedule() |
| Plant growth | Generic cascade relative growth coefficients remain illustrative | Crop-specific dated site yields instead of compounding generic 62% weekly greens growth |
| Feed value | Track as-fed ingredients, dry matter and nutrient availability separately | ration_screen(), independence(); no approved substitution from water weight |
| Frass | Allocate each batch once, with quality eligibility and time-specific nutrient recovery | nutrient_network.allocate(); no untreated direct hydroponic dosing, no double counting internal fertilizer and export |
| Cash | Actual dated incremental costs, protected advances, liquidity and strict positive economic NPV | price_floor(), existing mealworm_controls.contract_screen(); compare paired plans; costs and opportunity cost separate |
| Corrective investment | Reforecast deficit and yield by purchase date, then integer packs and cash | corrective_options(); earlier action may save cost; delayed purchase may reduce cost if new evidence lowers the deficit |
| Joint reliability | All deliveries, crop, ration, reserves and cash stress on same scenario path | evaluate_plan(); weights conditional on model, not validation confidence |
| Capital allocation | Rank mutually exclusive feasible alternatives by economic NPV subject to protected capital | choose_plan(); terminal PV optional, default zero; no additional avoided-purchase credit when already in costs |
| Stage gate | Preserve current restriction | biology/CASCADE.md; small upstream feed pilot is proposed exception, not activated here |

## Inputs and unresolved parameters

Use data/observations as typed, dated inputs. Unknown is not zero. Do not feed the legacy earthworm (cocoon/hermaphrodite) parameters into Tenebrio. Arrival is an event; no original larva may simultaneously be allocated to a customer and a breeder. Protect replacement, adult sex/age composition, feed for all retained cohorts and post-contract recruitment time. Minimum breeder growth in recruits/sales is not the same as organic growth over time.

Temperature means are conditional on diet, RH, density, adult age and egg protection. Do not independently multiply paired study parameters across treatments; no multiplication by female share if fecundity already uses all beetles. Use directly observed sale-grade maturation distributions, not egg-to-pupation or intrinsic population doubling. Starter size/age mix is unknown until sampled. Transit 10% is a planning expectation, not a 90th percentile; batch loss and correlated climate failures require calibrated scenario paths. Purchased and owned cohorts consume feed before the sale date, including overpurchase caused by pack rounding.

Fresh-feed trial candidates: lettuce, chard, cabbage, turnip greens, carrots/potatoes as comparison; no nutritional approval inferred. Dry energy feed: mature grain/tuber production and seed reserve, not wet sprout multiplication. Dry protein: duckweed/algae only after species-, stage-, processing- and inclusion-specific trial. Record dry matter, usable nutrients, pH, temperature, density, moisture, survival, egg output, grade and operating cost. Existing studies in MEALWORM_SUBSCRIPTION_RESEARCH.md: 2.2 kg concentrate/kg live gain (commercial, specific feed basis), bran .11 g vs lucerne .10 vs oats .09 g (study endpoints), fresh plant supplementation 40–46% higher mass at week 4 (not proof of nutrient enrichment or adult fecundity). Do not replace 2.2 concentrate with 1.8 dry-matter FCR without matching denominator and moisture basis.

Use matched trays with randomized feed treatment, actual counts/weights, adult-day exposures and separate reproductive and growout outcomes. Crop pilot: measure seed viability, site days, light, temperature, fresh/dry harvested mass, loss, quality, energy and water. Separate seed production from edible leaves: do not claim seed return from a head harvested before flowering. A field cereal crop needs actual land/season, not a hydroponic head count.

## Initial screening example (not farm forecast)

12 growing sites, $45 module, 42 days crop cycle, .15 kg fresh/site, .8 recovery: 1.44 kg harvest/module/cycle, 1.03 kg per 30 days averaged. With a 3-day shelf life, 1.44 kg harvest on day 42 cannot serve day 10 or day 46. Stagger plantings or fund explicit bridge feed. Seed requirement is one per site in this illustration; zero seed return for harvested greens. Separate sowing/seed production plan necessary for independence.

Three customers receiving 1000 larvae every 15 days: 6000 sold per peak 30 days (assuming long enough terms). At 33.6% extra retention, .11 g live endpoint, 1 kg fresh feed/kg gain and 25% illustrative overhead, fresh feed demand equivalent = 1.1022 kg/30 days. Two $45 modules from zero as an averaged capacity screen. Actual daily ration depends on living stage/age stocks, not the delivery count; the dated solver may require different sowings, modules, purchased feed, or changed dates. The allocation of $90 shared setup is once, not $90 per customer. Starter stock, breeder maintenance, unallocated overpurchase and labor are additional. No new feed expenditure authorized by this example.

## Integration contract / how to run

From research/ops-dashboard:
    python -m unittest test_feed_funded_planning test_mealworm_controls

1. Construct Order(quantity, count, lead, gap, grade). Apply minimum_commitment with approved lead tiers.
2. Calculate target_price from grade-specific reference scale/exponent and experimental coefficients. Use growth_requirement for proposed retained larvae. Forecast each paired baseline/new book using existing cohort research; give each independent released grade flow once, not repeated standing stock.
3. Construct age/stage head counts and approved rations; feed_demand yields dated kg as-fed ingredient demand. Include whole baseline and candidate including retention, replacement and stock not sold.
4. Choose eligible Crop plans with measured cycle/yield/recovery, sites, seed balances, shelf days. crop_schedule returns dated lots and seed/site ledger. minimum_crop_modules enumerates integer modules for a prescribed sowing pattern. Pass existing feed and bridge arrivals explicitly, including shelf life. Feed floors are protected; ration_screen separately checks available nutrients and inclusion. Use nutrient_network.allocate/deficits for approved byproduct routes and dated nutrient releases; never treat kg frass as kg available nutrient. Independence uses actual internal and external consumed ingredients and dry fractions; record external seed, nutrients, energy, water separately. Ledger does not infer provenance from mixed lots.
5. Cost events include purchase packs, actual freight, incremental equipment, seed/bridge feed, testing, labor, climate, maintenance, packaging, contingency and replacement costs, and protected growth allocations only once. Existing installed free capacity is not purchased again. Pass day-zero cleared advances as contract weights, not owner cash; advance_min must also include any additional protected procurement scheduled after day zero. Use expansion_budget on full-book cash path for available discretionary expansion. price_floor computes strict PV, cash and margin constraints. Pass an evidence-based maximum willingness to pay if approved; not a fixed fraction of a competitor. Missing cap holds planning approval.
6. evaluate_plan consumes complete scenario paths supplied by caller (baseline_feasible, breeder_growth_ok, released, existing, feed, crop_feasible, ration_feasible, cash_stress_ok and weight). Candidate must satisfy joint reliability and baseline must be feasible in all positive-weight supplied scenarios (conservative policy). choose_plan ranks feasible alternatives, not a checkout transaction. No live_order_authorized or spend_authorized can become true. Existing contract_screen expected-cash result is not downside cash; separate scenario gate required.
7. Reforecast each measurement and sale; use corrective_options with updated shortage and maturity-specific yield kernels. Respect latest safe procurement date, supplier lots, risk, liquidity and equipment; if breeding is too late, evaluate market-ready bridge or freeze new sales. Actual order reservations must be atomic before real checkout.

## Not implemented / next dependencies (do not orphan)

- Full age/sex/stage stochastic Tenebrio simulator, calibrated grade kernels, automated paired baseline/candidate scenario generation and confidence bounds.
- Multi-crop and multi-nutrient LP/MILP with sowing, drying, storage, seed reproduction, minimum feed purchases, frass processing and resource limits. Current single-crop enumeration and ration check are not a full optimizer.
- Full cost and feed ledger provenance integration; rolling corrective trigger optimizing information vs delay, joint supplier mortality distribution, explicit cash default/refund scenarios.
- Multi-vendor next-day curve fit, buyer quote acceptance regression, price-dependent retention using actual final prices without circular pricing, mixed-grade quality, plan-specific demand limits. Prior illustrative medium curve: 20.4104*(Q/1000)^.427507, not a validated next-day delivered curve.
- Joint order catalog maximization across quantities/gaps/counts and multiple simultaneous customers, inventory ownership and transactional reservation. No automatic catalog publication.
- Stage-1 exception: only consider small upstream feed investments if ring-fenced contract cash, existing deliveries and growth floors remain funded and operator explicitly approves; no change to current spend gate. Legal/feed safety and fertilizer requirements pending approval.
