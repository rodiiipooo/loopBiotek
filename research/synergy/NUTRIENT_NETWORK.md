# Nutrient network extension (planning only)

Claim: nutrient_evidence.json, nutrient_network.py, test_nutrient_network.py and this document. Existing cascade gates, breeder floors and firm offtake constraints remain unchanged. No Stage 2+ spend authorized.

## Evidence and candidate routes
See nutrient_evidence.json for source-linked preliminary observations from the CDV research discussion. Primary tables must be checked before promoting any value to a production default.

- Mushroom spent substrate + eligible vegetable residues -> BSF: trial 15–20% inclusion, not a universal limit; verify mass basis and substrate species.
- BSF -> quail: 10% and 15% defatted meal treatments; not fresh larvae equivalents. Confirm ingredient legality, digestible amino acids, energy and calcium.
- Mealworm/BSF frass -> substrate crops: measure dry mass, elemental N/P/K and time-specific availability. Raw leachate and direct hydroponic dosing remain disabled.
- Fish solids -> separate mineralization -> plants: measure element-specific recovery, pathogens, salinity and nutrient imbalance.
- Duckweed -> fish: species-specific feed trial required. Manure-derived feed pathways remain disabled pending safety and regulatory review.
- Barley sprouts: track dry matter loss rather than fresh mass multiplication.

## Accounting
Use kg dry matter and kg elemental nutrients per batch. Allocate each batch once across internal use, export, storage and disposal. Unknown coefficients are null, not zero. Never assume residual dry mass is all frass; respiration and other losses must be measured. Nutrient deficits are diagnostic, not independent ingredient purchases. A later constrained formulation must satisfy all nutrients together, maximum inclusion and eligibility.

Illustrative scenario: 100 kg wet feed/day, 76% moisture, 90% VS in DM, 25% VS conversion, 90% larval VS, 70% meal recovery yields 4.2 kg dry meal/day. At 330 days, 1386 kg/year; 25 g feed/bird/day and 10% inclusion corresponds to about 1519 birds before breeder and storage losses, assuming compatible mass basis. These are assumptions, not forecast output.

Cash surplus = exports minus actual external inputs, processing, labor, energy and annualized capital. Avoided purchases are a separate comparison against an independent-production baseline, not additional cash revenue.

## Next integration
Add dated inventories, cohort delays, treatment capacity, nutrient-specific release curves, feed LP, demand limits and coupling to existing quail and dashboard models. Preserve the existing cascade and P10 rules. No claim of complete closure or commercial readiness.

Run: cd research/synergy && python -m unittest test_nutrient_network
