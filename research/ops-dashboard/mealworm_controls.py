"""Mealworm measurement and economic screens. Research only; no order authorization."""
from math import isfinite, floor, ceil, sqrt
from decimal import Decimal, ROUND_FLOOR

SPECIES = "Tenebrio molitor"
GRADES_MM = {"mini": (0, 6.35), "small": (6.35, 12.7),
             "medium": (12.7, 19.05), "large": (19.05, 25.4),
             "extra_large": (25.4, 31.75)}

def nn(x):
    if not isfinite(x) or x < 0:
        raise ValueError("expected finite nonnegative value")
    return x

def frac(x):
    if nn(x) > 1:
        raise ValueError("expected fraction in [0,1]")
    return x

def count(x):
    if nn(x) != int(x):
        raise ValueError("expected whole count")
    return int(x)

def grade(length_mm):
    for name, (lo, hi) in GRADES_MM.items():
        if lo <= nn(length_mm) < hi:
            return name
    return "unclassified"

def biomass_count(live_g, samples):
    """Separated live biomass; samples are (count, mass_g) pairs, nonoverlapping.
    Pool individual weights by count, not tray means. No CI from pooled mass alone.
    """
    nn(live_g)
    n = sum(count(k) for k, _ in samples)
    mass = sum(nn(w) for _, w in samples)
    if n <= 0 or mass <= 0 or mass > live_g or any(k <= 0 or w <= 0 for k,w in samples):
        raise ValueError("positive representative subsamples required")
    mean = mass/n
    return {"mean_g": mean, "estimated_heads": live_g/mean, "sample_heads": n}

def nutrient_per_lot(heads, mean_live_g, moisture, nutrients_dm):
    """Nutrient concentrations are g/g dry matter, not % or mg/kg."""
    dm = count(heads)*nn(mean_live_g)*(1-frac(moisture))
    return {"dry_matter_g": dm, "nutrient_g": {k: dm*frac(v) for k,v in nutrients_dm.items()}}

def sex_count_moments(heads, p_female, correlation=0):
    """Beta-binomial moments; correlation is an explicit assumption, not fitted."""
    n, p, r = count(heads), frac(p_female), frac(correlation)
    if r == 1:
        raise ValueError("correlation must be below 1")
    return n*p, sqrt(n*p*(1-p)*(1+(n-1)*r))

def competitive_ceiling(offers, heads, grade_id, own_shipping, discount=.25):
    """Only operator-approved exact matches with verified shipping and availability.
    Offers must be comparable recurring or spot service as approved externally.
    Missing evidence returns None; never substitute a fitted price.
    """
    count(heads)
    nn(own_shipping)
    frac(discount)
    prices = []
    for o in offers:
        if (o.get("species") == SPECIES and o.get("heads") == heads
                and o.get("grade") == grade_id and o.get("approved") is True
                and o.get("available") is True and o.get("source")
                and o.get("observed_on") and o.get("shipping") is not None
                and o.get("merchandise") is not None):
            prices.append(Decimal(str(nn(o["merchandise"])))+Decimal(str(nn(o["shipping"]))))
    if not prices:
        return None
    price = min(prices)*(1-Decimal(str(discount)))-Decimal(str(own_shipping))
    # A negative ceiling means no competitive offer, even at zero merchandise price.
    return float(price.quantize(Decimal(".01"), rounding=ROUND_FLOOR)) if price >= 0 else None

def mixed_value_bounds(heads, unit_prices, fractions=None):
    """Indicative composition value at comparable package quantity, not sale quote."""
    n = count(heads)
    if not unit_prices:
        raise ValueError("grade prices required")
    values = [nn(v) for v in unit_prices.values()]
    out = {"low": n*min(values), "high": n*max(values), "estimate": None}
    if fractions is not None:
        if set(fractions) != set(unit_prices) or abs(sum(map(frac, fractions.values()))-1)>1e-9:
            raise ValueError("complete fractions summing to one required")
        out["estimate"] = n*sum(fractions[k]*v for k,v in unit_prices.items())
    return out

def retention_value(today, later, survival, days, annual_return, extra_cost):
    """Per-larva NPV; extra_cost is present value, no reproductive option included."""
    return nn(later)*frac(survival)/(1+nn(annual_return))**(nn(days)/365)-nn(today)-nn(extra_cost)

def contract_screen(payment_days, payment_weights, cost_events, price, annual_return,
                    available_cash, reserve, ceiling, min_margin=0):
    """One price unit times payment weights; weights are expected collection factors.
    Cost events (days, USD) include incremental acquisition, setup, replacements,
    and operating costs. Dates measured from now. Same-day receipts precede costs;
    caller must not represent uncleared receivables as day-zero cash.
    Cash forecast is expected, not a joint downside liquidity guarantee.
    """
    if len(payment_days)!=len(payment_weights) or not payment_days:
        raise ValueError("matching dated payments required")
    if list(payment_days)!=sorted(payment_days):
        raise ValueError("payments must be in chronological order")
    nn(price); nn(annual_return); nn(available_cash); nn(reserve); frac(min_margin)
    if ceiling is not None: nn(ceiling)
    events={}
    pv_factor=0
    for day, weight in zip(payment_days,payment_weights):
        nn(day); nn(weight)
        pv_factor += weight/(1+annual_return)**(day/365)
        events.setdefault(day,[0,0])[0]+=price*weight
    pv_cost=0
    for day, cost in cost_events:
        nn(day); nn(cost)
        pv_cost += cost/(1+annual_return)**(day/365)
        events.setdefault(day,[0,0])[1]+=cost
    if pv_factor<=0:
        raise ValueError("positive expected collections required")
    net=0; cash=available_cash; minimum=cash; path=[]
    for day,(receipts,cost) in sorted(events.items()):
        net+=(receipts-cost)/(1+annual_return)**(day/365)
        cash+=receipts-cost
        minimum=min(minimum,cash)
        path.append((day,net,cash))
    recovery=next((day for i,(day,v,_) in enumerate(path)
                   if v>0 and all(row[1]>0 for row in path[i:])), None)
    revenue=price*sum(payment_weights)
    total_cost=sum(v[1] for v in events.values())
    margin=(revenue-total_cost)/revenue if revenue>0 else None
    return {"npv": net, "return_price_floor": pv_cost/pv_factor,
            "recovery_day": recovery, "minimum_cash": minimum,
            "margin": margin, "path": path,
            "financial_screen_pass": ceiling is not None and price<=ceiling
            and net>0 and minimum>=reserve and margin is not None and margin>=min_margin,
            "live_order_authorized": False}

def residual_capacity(firm_by_day_grade, existing_by_day_grade, candidate_by_day_grade):
    """Externally validated *joint* remaining-flow forecast, not independent P10s.
    Supply must be non-overlapping dated harvest flows, not standing stock snapshots.
    Includes reserves and all biological constraints upstream.
    """
    for mapping in (firm_by_day_grade,existing_by_day_grade,candidate_by_day_grade):
        for v in mapping.values(): count(v)
    keys=set(existing_by_day_grade)|set(candidate_by_day_grade)
    if not keys.issubset(firm_by_day_grade):
        return {"feasible":False,"reason":"missing dated grade capacity","max_additional":0}
    room={k:firm_by_day_grade[k]-existing_by_day_grade.get(k,0) for k in firm_by_day_grade}
    if any(v<0 for v in room.values()):
        return {"feasible":False,"reason":"existing commitments exceed capacity","max_additional":0}
    positive={k:v for k,v in candidate_by_day_grade.items() if v>0}
    if not positive:
        raise ValueError("positive candidate deliveries required")
    maximum=min(room[k]//v for k,v in positive.items())
    return {"feasible":maximum>=1,"max_additional":maximum,"residual":room}

def expansion_budget(cash_path, reserve, reinvestment):
    """Cash path already includes all existing obligations and planned expenses."""
    if not cash_path: raise ValueError("cash forecast required")
    if any(not isfinite(v) for v in cash_path): raise ValueError("finite cash path required")
    return frac(reinvestment)*max(0,min(cash_path)-nn(reserve))


def small_lot_displacement(capacity, bulk_heads, lot_heads, lot_contribution, demand_scenarios):
    """Expected foregone contribution in a single date/grade bucket.

    capacity is uncommitted harvest after breeding/growth reserves.
    demand_scenarios contains (probability, requested small-lot count).
    Contribution is incremental net PV per fulfilled alternative lot, not gross
    revenue. This proxy excludes future breeding value and replenishment;
    use the paired full-book optimizer when available, not both together.
    """
    cap, bulk, lot = count(capacity), count(bulk_heads), count(lot_heads)
    nn(lot_contribution)
    if not lot or not bulk or bulk > cap:
        raise ValueError("positive lots and biologically feasible bulk required")
    if not demand_scenarios or abs(sum(frac(w) for w, _ in demand_scenarios)-1)>1e-9:
        raise ValueError("demand scenario probabilities must sum to one")
    before = cap//lot
    after = (cap-bulk)//lot
    lost = sum(w*(min(before,count(d))-min(after,count(d)))
               for w,d in demand_scenarios)
    return {"expected_displaced_lots":lost,
            "opportunity_cost_pv":lost*lot_contribution}

def bulk_price_screen(incremental_cost_pv, alternative_value_before,
                      alternative_value_after, payment_pv_factor,
                      financial_price_floor, ceiling, biological_feasible,
                      evidence_approved, reference_unit_price=None, heads=None):
    """Conservative quote floor with opportunity cost, in dollars per package.

    Alternative values are optimized net PV of other feasible sales and
    non-double-counted terminal biological assets, conditional on existing
    commitments, with/without candidate allocation. Exclude candidate receipts
    AND direct incremental candidate costs from alternative_value_after.
    Include these costs exactly once in incremental_cost_pv. Both values must
    use the same scenario weights, horizon, discount rate and demand model.
    Do not add small_lot_displacement to a paired value difference.
    financial_price_floor includes independent margin, liquidity and return
    screens (in the same price units). payment_pv_factor is expected discounted
    collections per dollar of quoted total package price; not gross revenue.
    """
    nn(incremental_cost_pv); nn(financial_price_floor)
    if not all(isfinite(v) for v in (alternative_value_before, alternative_value_after)):
        raise ValueError("finite alternative values required")
    if nn(payment_pv_factor)<=0:
        raise ValueError("positive payment PV factor required")
    if ceiling is not None: nn(ceiling)
    oc=max(0,alternative_value_before-alternative_value_after)
    floor_raw=max(financial_price_floor,(incremental_cost_pv+oc)/payment_pv_factor)
    # Round the required floor UP to the cent (avoid accepting below the floor).
    from decimal import ROUND_CEILING
    floor_usd=float(Decimal(str(floor_raw)).quantize(Decimal(".01"),rounding=ROUND_CEILING))
    status=("hold_biology" if biological_feasible is not True else
            "hold_evidence" if evidence_approved is not True or ceiling is None else
            "split_defer_or_decline" if floor_usd>ceiling else "price_interval_exists")
    max_discount=None
    if reference_unit_price is not None and heads is not None:
        if nn(reference_unit_price)<=0 or count(heads)<=0:
            raise ValueError("positive reference unit price and quantity required")
        max_discount=1-floor_usd/(heads*reference_unit_price)
    return {"opportunity_cost_pv":oc,"minimum_package_price":floor_usd,
            "competitive_ceiling":ceiling,"maximum_discount_vs_reference":max_discount,
            "price_gap":None if ceiling is None else max(0,floor_usd-ceiling),
            "status":status,"live_order_authorized":False}
