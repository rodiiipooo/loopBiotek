"""Planning-only dry-matter and nutrient accounting; no cascade spend authorization."""
from math import isfinite

def nonnegative(x):
    if not isfinite(x) or x < 0:
        raise ValueError("expected finite nonnegative value")
    return x

def fraction(x):
    if not 0 <= nonnegative(x) <= 1:
        raise ValueError("expected fraction in [0,1]")
    return x

def bsf_meal(wet_kg, moisture, substrate_vs, conversion_vs, larval_vs, processing_yield):
    """All fractions explicit; conversion is harvested larval VS / input VS."""
    nonnegative(wet_kg)
    for x in (moisture, substrate_vs, conversion_vs, larval_vs, processing_yield):
        fraction(x)
    if larval_vs == 0:
        raise ValueError("larval VS fraction must be positive")
    dm = wet_kg * (1-moisture)
    larvae = dm * substrate_vs * conversion_vs / larval_vs
    if larvae > dm + 1e-9:
        raise ValueError("dry mass exceeds feed input; account for other inputs")
    return {"input_dm_kg": dm, "larval_dm_kg": larvae,
            "meal_dm_kg": larvae * processing_yield,
            "unallocated_dm_kg": max(0, dm-larvae)}

def allocate(dry_kg, composition, routes):
    """One batch, one allocation budget. Composition is kg nutrient/kg DM.
    Routes: name -> (share, eligibility_confirmed, nutrient recovery fractions).
    Unknown or unapproved routes fail closed. Recovery includes availability
    for the specified recipient and time horizon, not a universal coefficient.
    """
    nonnegative(dry_kg)
    for c in composition.values():
        fraction(c)
    if sum(fraction(r[0]) for r in routes.values()) > 1:
        raise ValueError("overallocated batch")
    out = {}
    for name, (share, approved, recovery) in routes.items():
        if share and approved is not True:
            raise ValueError("unapproved route: " + name)
        if set(recovery) != set(composition):
            raise ValueError("missing or unknown nutrient recovery coefficient")
        out[name] = {k: dry_kg * share * c * fraction(recovery[k])
                     for k, c in composition.items()}
    return out

def deficits(demand, transfers):
    """Nutrient deficits, not a complete feed formulation."""
    for row in transfers.values():
        for v in row.values():
            nonnegative(v)
    return {k: max(0, nonnegative(v)-sum(row.get(k, 0) for row in transfers.values()))
            for k, v in demand.items()}

def cash_surplus(export_revenue, external_inputs, processing, labor, energy, annualized_capital):
    """Actual external costs already reflect internal substitutions."""
    return nonnegative(export_revenue)-sum(map(nonnegative, (
        external_inputs, processing, labor, energy, annualized_capital)))
