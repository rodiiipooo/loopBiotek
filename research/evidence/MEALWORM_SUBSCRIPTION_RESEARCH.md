# Mealworm subscription backsolver — evidence and reconciliation
Research snapshot: 2026-12-03. Planning only; no purchase, quote, or live order authorization.

## Species identity
The existing cascade_growth/model.py worm chain is cocoon/juvenile/hermaphroditic breeder, calibrated to a 13-week biomass doubling assumption. This is an earthworm model, not Tenebrio molitor. Preserve it. Add a separate mealworms node (egg, age/size-binned larva, pupa, age-binned male/female adult); do not inherit WORM_PER_LB, cocoon rates, sigma, growth or floor. Existing transcript_candidates.json records one 1.8–1.9 kg larvae harvest and 11.63 kg collected frass; not a steady-state rate. Keep species IDs on reservations and benchmarks.

## Source parameters (study observations, not approved farm defaults)
| Parameter | Evidence | Source and caveat |
|---|---|---|
| Eggs/female/day | 5.25 at 27 C; 1.55 at 31 C | https://doi.org/10.1093/jee/toae298 ; https://www.ars.usda.gov/research/publications/publication/?seqNo115=419461 |
| Egg viability | 0.7399 at 27 C; 0.2714 at 31 C | same study, paired treatment values; preserve joint dependence |
| Larval development duration | 142.81 d at 27 C; 161.97 d at 31 C | same study; developmental endpoint is not commercial sale-size date |
| Larval survival | ~0.97 at 25/30 C; ~0.92 at 20 C | https://pmc.ncbi.nlm.nih.gov/articles/PMC9029539/ ; experiment-specific observation window, not weekly survival |
| Adult age and egg yield | eggs/all beetles/day = 9.471 - 0.19 * laying_days - 1.36 * ln(mean_age_days - 10.5) with grid; intercept 7.297 without | https://pmc.ncbi.nlm.nih.gov/articles/PMC9322254/ experiment 1, R2=0.88; only within tested design; do not multiply by female fraction again; no independent combination with USDA fecundity |
| Density and heat | 0.5–8 larvae/cm3 tested; 1–8 cm substrate depth, 60x40 cm crate; internal temperature 25–39 C | https://doi.org/10.3390/su14106234 ; best individual growth at lowest tested density, not necessarily best yield per tray |
| Breeding density | 0.8–1.6 adults/cm2 tested; 1.6 preferred in that industrial comparison | https://pubmed.ncbi.nlm.nih.gov/39551032/ ; not a universal optimum |
| Size-based fattening | ~25 d for large fraction, ~25 or 55 d for smaller fractions depending on feeding; starting lengths 21 and 17.5 mm | https://doi.org/10.3390/app14167051 ; NOT egg-to-harvest duration; study supports weekly batch and rack occupancy scheduling |
| Concentrate FCR | 2.2 kg concentrate/kg live weight | https://doi.org/10.1371/journal.pone.0051145 ; specific commercial system, not total wet-feed ratio |
| Mean individual mass | bran 0.11 g, lucerne 0.10 g, oats 0.09 g | https://doi.org/10.1007/s42690-023-01061-z ; substrate-specific measured endpoints, not fixed count conversion |
| Cost drivers | sales price, labor and substrate | https://research.wur.nl/en/publications/profitability-of-insect-production-for-t-molitor-farms-in-the-net/ ; no transfer of Dutch unit costs to Texas |

No published aggregate monthly population growth distribution, validated farm-specific age-to-sale curve, or joint annual reliability parameter is established by these sources.

## Market evidence
Public listing snapshots, not landed quotes or approved prices:
- Ace SKU 8068686 is Big Red Worms, NOT mealworms: https://www.acehardware.com/departments/outdoor-living/sporting-goods/fishing-gear/8068686 . Do not use for Tenebrio.
- PetSmart regular 50 $2.99, 100 $4.99, Bug Company 500 $13.99: https://www.petsmart.com/reptile/reptile-shop/bearded-dragon/food/reptile-food---live-mealworms-feeder-insects---50-count-regular-size-4033235.html?redirected=true . 75% scenario ceilings rounded down: $2.24, $3.74, $10.49; alternative reference pending operator approval.
- Wholesale Bait https://www.wholesalebait.com/product.php?pid=12 : 1000 $17.99; 5000 $77.50; 10000 $125; 20000 $235, shipping extra/unverified. Fishing-size; confirm age, breeding suitability, transit mortality and landed cost.
- https://www.allanglescreatures.com/products/mealworms : listed 250 $9.47, 500 $11.47, 1000 $16.97, 5000 $49.97, 10000 $94.99; out of stock when inspected. Vendor advertises spirulina/greens/bee pollen gut loading, so algae diet alone is not unique. Not proof of nutrient superiority.
- https://nutricricket.com/products/live-mealworms advertises weekly, fortnightly and monthly options, not observed conversion or retention.
- Local wheat bran listing in Lewisville https://www.johnsonfeedcompany.com/product/bryant-wheat-bran ; price unverified.

## Model contract
Weekly cohort state x[t] = eggs by age, larvae by age/size, pupae by age, adults by age and sex. Dynamics x[t+1] = A[t,scenario]*(x[t]-harvest[t])+arrivals[t+1], with event ordering explicitly defined and harvest limited to eligible larvae. A depends on temperature, density, diet, age, survival and reproduction; births from female adults only when using female-specific fecundity. Apply breeder recruitment and sex floors, internal feed reservations, tray area/volume, peak heat and feed availability. No purchased stock available before arrival; no offspring sale before observed maturity. Model purchase SKUs as integer lots and include shipping. Growth target applies to retained reproductive stock or forecast sustainable output, separately from externally acquired stock and biomass. Track both organic and acquired growth.

For scalar screening only, with pre-harvest multiplier rho[t] and after-growth delivery H[t], N[t] = rho[t]*N[t-1]-H[t]. For constant g and positive rho, cumulative P[t]=product(rho[1:t]), starting acquisition X >= max(0,max_t((max(floor[t],N0*(1+g)^t)+sum_{j<=t}H[j]*P[t]/P[j])/P[t]-N0)). This is an absolute target anchored to pre-purchase N0, not an organic growth guarantee. Use only as lower-fidelity screen; age-structured simulation determines true feasible acquisition. Baseline existing book must independently be feasible or repaired before new orders. No counting the same purchased cohort twice. Sellable ratio = eligible planned harvest / eligible preharvest larvae; also report fraction of total headcount with explicit denominator.

## Uncertainty
Use correlated environmental scenario paths, stage-specific binomial/beta-binomial survival and hatch, overdispersed fecundity, and observed maturation distributions. Calibrate from independent tray cohorts and batch/room-level shocks. Do not equate alpha*surplus or marginal P10 at each date with 90% whole-contract reliability. Require joint probability all deliveries, reserves and capacity constraints hold across all dates; report validation lower confidence bound. Example 12 independent periods at 90% each -> 28.2% joint; dependence may change it. Zero failures in 29 independent holdout paths gives one-sided 95% exact lower bound ~90.2%; simulated confidence is conditional on model correctness. Preserve legacy safe_sell_limit as a separate guard where applicable; do not apply earthworm defaults to mealworms.

## Finance and catalog
For each candidate k, delivery dates, payment dates, n and y: solve least incremental acquisition + equipment + operating cost satisfying full book, with paired baseline vs new-contract scenario. A0 (cleared cash, not receivable) covers initial spend and working capital before next receipts; prepaid installments credited against total, not counted twice. Discount actual expected collections and incremental expenses through payment n; require strict positive net recovery and full contract NPV > 0, and nonnegative cash at every event after reserves. Include default/refund/replacement, variable feed/energy/labor, fixed pack/handling, payment fees, route costs, owner labor and equipment increments. Distinguish cash, revenue on delivery and outstanding obligations. Reject if price floor exceeds same-species/size/quantity comparable retail ceiling, or if expected demand cannot support price. fair_prepaid is candidate benchmark, not authorization.
Optimize integer subscription mix, timing, price, deposit and retention, over rolling horizon with minimum margin, growth and joint reliability; objective expected incremental NPV plus non-double-counted terminal productive value, with recurring revenue growth reported separately. Count new contracts only after joint simulation; report marginal limits as nonadditive. Reoptimize after each sale and observed performance, preserve binding agreements and atomic reservation at checkout. No live authorization in research layer.

## Farm data required before live activation
Independent tray/cohort IDs, age and supplier grade, actual arrival counts/weights, daily tray-core temperature and RH, density and substrate volume, wet/dry feed and algae fraction, eggs per female/day or eggs per adult/day (denominator explicit), hatch counts with denominator, survival and size distributions by age, pupation/adult emergence, sex and adult age-specific reproduction, labor minutes, electricity kWh, packaging, route cost, invoices, quote acceptance and cancellations. Randomize diet trials within matched density/age and use separate replicate trays. Calibrate joint residuals, holdout coverage, and actual sale-grade thresholds. Measure marketable count separately from biomass; no nutrition claim without comparative tests.

## Integration targets
- research/cascade_growth/model.py: distinct mealworm node and dependency mapping; retain earthworms.
- research/ops-dashboard/order_control.py: new contract-wide gate and backsolver, no modification of legacy quail/earthworm gates without tests.
- research/synergy/circular_buffers.py: shared pricing/reserve utilities with explicitly supplied species-specific inputs; fair_prepaid rate vintage noted.
- research/evidence/transcript_candidates.json: preserve observational status; cross-reference this file.
- tests: wrong species rejected, no egg-to-30d availability absent evidence, purchase lead time and integer lots, existing-book baseline failure, late delivery bottleneck, correlated shock, breeder floor, no double-count deposits, negative cash before next payment, nth-payment failure despite annual profit, price-ceiling violation, sequential reservation race, no new order when calibrated inputs absent.
