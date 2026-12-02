# Resource reconciliation — 2026-12-02

Planning only. Claim this file and evidence/transcript_candidates.json. No change to Stage 1 spend, P10 forward-book gates, or source-of-record workbook.

## Baseline
Uploaded loopBiotek-main.zip contains 108 files. GitHub main tree de5141811a807649b1bff196831a187fcc6b1753 contains 112 blobs. Comparison of Git blob hashes shows the archive files match main; the four additional files are research/synergy/{NUTRIENT_NETWORK.md,nutrient_evidence.json,nutrient_network.py,test_nutrient_network.py}. PR #19 is merged. Do not restore the archive over main.

## Pending integration
All three open PRs reported mergeable=false at inspection. This is not a diagnosis of exact conflicts.
- #15 (cursor/cascade-stochastic-growth-e658): weekly stage-structured graph, seeded survival/recruitment, safe_sell_limit. Reuse as biological simulator candidate; reconcile shared biology/CASCADE.md, biology/README.md and plots documentation. Replace assumed fresh-mass feed transfers with eligible dry-matter/nutrient accounting before operational use. P10 trajectories are not sellable quantities.
- #16 (cursor/quail-peak-cull-fb7e): age-dependent laying and replacement pipeline, 17 male/51 female floor, 1:3 breeder ratio. Reconcile quail_model imports and delivery/decision plots with #15. Keep Indonesian layer observations as alternative strain/management scenario, not override of jumbo meat-quail parameters. Verify cull and replacement mass, feed and cage occupancy.
- #18 (planning/vertical-equipment-export): provisional equipment catalog, annual screening, biomass and lighting helpers. Reuse rather than create duplicate catalog or income optimizer. No vendor quote or yield validation implied. Keep annual screening separate from stochastic firm monthly commitments.

## Integration contracts
| Concern | Existing owner | Extension |
|---|---|---|
| Biological stages | #15 and reference/complete_model.ipynb | Add mealworms, mushrooms, BSFL, crop cohorts |
| Quail | research/quail and #16 | Distinguish table eggs, hatching eggs, meat and replacement inventory |
| Nutrient transfers | reference/waste_network.ipynb and research/synergy/nutrient_network.py | Timed eligible batches, dry matter, elemental recovery, constrained feed formulation |
| Reproduction | research/genetics and circular_buffers.py | Preserve breeder floors and forward reserves |
| Capacity | order_control.capacity_plan, #18 | Map catalog units to cohort slots and shared bottlenecks |
| Upstream supply | order_control.cascade_feed_plan, upstream_scale_factor, scale_cascade | Feed requirements from nutrient formulation, not arbitrary mass shares |
| Income | order_control.firm_monthly_contribution, engine.reverse_income, #18 annual screen | Actual external purchases, demand caps, joint P10 scenarios |
| Economics | reference/loop_params.xlsx, economics/community_capital.py | Reconcile approved parameters; no double counting avoided purchases |
| Environment | climate/thermal-model/community_energy.py and submersion_opt.py | Hourly loads and species environmental response |
| Physical geometry | IFC, site YAML, land YAML | Gross floor area, aisles, utilities, rack capacity |

## Sequence
1. Rebase/reconcile #16 and #15 against main, check shared quail API and documentation; do not merge blindly.
2. Reconcile #18 against main and map catalog IDs to existing capacity planner.
3. Use transcript candidates and academic registry as calibration evidence, not production defaults.
4. Add batch inventory with explicit time, mass basis, source and recipient eligibility; couple to graph and capacity planner.
5. Run conservation, breeder floor, simultaneous feed allocation, correlated shock, market cap, energy outage and income regression tests before operational promotion.

## Baseline checks
On extracted archive: economics unittest discovery 23 passed; climate unittest discovery 21 passed; order_control.py test script completed successfully (unittest discovery found zero tests there). These are archive baseline checks, not tests of the three pending PRs or merged nutrient helpers. External worm model not included. No simulation parameters or binary files changed.

## Unresolved
Exact merge conflicts, branch test results, complete transcript extraction, primary academic tables, vendor prices, feed eligibility and full workbook/report parameter reconciliation remain pending. Do not infer production authorization from this document.
