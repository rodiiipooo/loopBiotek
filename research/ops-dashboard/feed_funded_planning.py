"""Planning-only integrated mealworm/feed quote screens; no spend or checkout.

Day zero = quote date. Feed is kg as-fed by explicitly approved ingredient;
seed counts and live larval counts are separate. All cohort forecasts and
scenario weights are supplied by the caller, not fabricated from doubling.
"""
from dataclasses import dataclass
from math import ceil, floor, isfinite
from collections import defaultdict
from mealworm_controls import contract_screen, residual_capacity


def nn(x):
    if not isfinite(x) or x < 0:
        raise ValueError("finite nonnegative input required")
    return x


def integer(x):
    if int(nn(x)) != x:
        raise ValueError("integer required")
    return int(x)


def fraction(x):
    if not 0 <= nn(x) <= 1:
        raise ValueError("fraction outside [0, 1]")
    return x


def positive(x):
    if nn(x) == 0:
        raise ValueError("positive input required")
    return x


@dataclass(frozen=True)
class Order:
    quantity: int
    count: int
    lead: int
    gap: int
    grade: str

    def dates(self):
        if not self.grade or not all(integer(v) > 0 for v in
                                     (self.quantity, self.count, self.lead, self.gap)):
            raise ValueError("positive order inputs and grade required")
        return [self.lead + i * self.gap for i in range(self.count)]


def reference_price(q, scale, exponent):
    """Own next-day package-price hypothesis; no competitor multiplier."""
    positive(q); positive(scale)
    if not 0 < exponent < 1:
        raise ValueError("total increases, unit price declines: 0 < exponent < 1")
    return scale * (q / 1000) ** exponent


def target_price(order, scale, exponent, wait_per_30d, term_discount,
                 frequency_premium, inflation=0., treasury=0., treasury_weight=0.,
                 delivery_cost=0.):
    """Commercial incentive and financial time valuation are distinct.
    Treasury must be annual effective, not raw discount-basis yield.
    All payment at day zero for this reference valuation only.
    """
    dates = order.dates()
    fraction(wait_per_30d); fraction(term_discount); fraction(frequency_premium)
    fraction(treasury_weight); nn(treasury); nn(delivery_cost)
    if not isfinite(inflation) or inflation <= -1:
        raise ValueError("inflation must exceed -1")
    wait = max(0., 1 - wait_per_30d * (order.lead - 1) / 30)
    term = max(0., 1 - term_discount * (order.count - 1))
    freq = 1 + frequency_premium * max(0., min(1., (30-order.gap)/25)) if order.count > 1 else 1
    return sum(reference_price(order.quantity, scale, exponent) *
               ((1+inflation)/(1+treasury_weight*treasury))**(day/365)
               * wait * term * freq for day in dates) + order.count*delivery_cost


def growth_requirement(quantity, adult_ratio, recruitment, target_unit,
                       reference_unit, base_retention=0., slope=0.):
    """Gross productive adult additions / sales, not net organic growth.
    Price-sensitive retention uses a declared target, not a circular final quote.
    """
    integer(quantity); nn(adult_ratio); fraction(recruitment)
    positive(reference_unit); nn(target_unit); nn(base_retention); nn(slope)
    p = max(base_retention, adult_ratio/positive(recruitment),
            base_retention+slope*max(0, 1-target_unit/reference_unit))
    return {"retention_ratio": p, "extra_larvae": ceil(quantity*p),
            "expected_recruits": ceil(quantity*p)*recruitment}


def procurement(shortfall, eligible_yield_per_arrival, mortality=.10,
                pack=10000, pack_price=40., freight=0.):
    """Scalar/first-generation screen using a supplied age/date-specific yield.
    Expected arrival survival, NOT a joint confidence bound.
    A zero yield cannot recover a positive shortage before deadline.
    """
    nn(shortfall); nn(eligible_yield_per_arrival); fraction(mortality)
    positive(integer(pack)); nn(pack_price); nn(freight)
    if not shortfall:
        return dict(feasible=True, heads=0, packs=0, cost=0.)
    if mortality == 1 or eligible_yield_per_arrival == 0:
        return dict(feasible=False, heads=None, packs=None, cost=None)
    heads = ceil(shortfall / (eligible_yield_per_arrival*(1-mortality)))
    packs = ceil(heads/pack)
    return dict(feasible=True, heads=packs*pack, packs=packs,
                cost=packs*pack_price+freight)


def corrective_options(shortfall, yield_by_purchase_day, **supplier):
    """Caller supplies deadline-specific kernels, including shipping and maturity.
    A later purchase may be cheaper only if its revised shortage/yield allows it.
    Here shortage is held fixed to isolate the cost of delay.
    """
    return [dict(day=integer(day), **procurement(shortfall, y, **supplier))
            for day, y in sorted(yield_by_purchase_day.items())]


def feed_demand(cohorts, ration):
    """cohorts: (day, stage_age, live_heads); ration: stage_age -> ingredient -> kg/head/day.
    No inferred ration from final biomass; unknown stage/ingredient fails closed.
    """
    out = defaultdict(float)
    for day, stage_age, heads in cohorts:
        integer(day); nn(heads)
        if stage_age not in ration or not ration[stage_age]:
            raise ValueError("missing age-specific ration")
        for ingredient, rate in ration[stage_age].items():
            if not ingredient:
                raise ValueError("ingredient ID required")
            out[day, ingredient] += heads*nn(rate)
    return dict(out)


@dataclass(frozen=True)
class Crop:
    ingredient: str
    sites_per_module: int
    crop_days: int
    fresh_kg_per_site: float
    recovery: float
    seed_per_site: int
    seed_return_per_site: float
    shelf_days: int
    module_cost: float
    dry_fraction: float
    approved: bool = False

    def validate(self):
        positive(integer(self.sites_per_module)); positive(integer(self.crop_days))
        nn(self.fresh_kg_per_site); fraction(self.recovery)
        positive(integer(self.seed_per_site)); nn(self.seed_return_per_site)
        positive(integer(self.shelf_days)); nn(self.module_cost); fraction(self.dry_fraction)
        if not self.ingredient or not self.approved:
            raise ValueError("crop/ingredient pathway not approved")


def crop_schedule(crop, modules, sowings, horizon, opening_seed, seed_floor,
                  seed_arrivals=None):
    """Explicit nonoverlapping site occupancy and seed conservation.
    sowings = day -> sites. Seed return is independent measured seed harvest
    from the SAME allocation, not inferred from fresh feed weight.
    Set seed return to zero for leafy crops; seed-production sites need own plan.
    """
    crop.validate(); integer(modules); integer(horizon)
    seed = nn(opening_seed); nn(seed_floor)
    seed_arrivals = seed_arrivals or {}
    for day in set(sowings)|set(seed_arrivals):
        if integer(day) > horizon:
            raise ValueError("event outside horizon")
    harvests = defaultdict(float); returns = defaultdict(float)
    occupied = 0; release = defaultdict(int); errors = []; path = []
    if seed < seed_floor:
        errors.append((0, "opening seed floor"))
    for day in range(horizon+1):
        occupied -= release[day]
        seed += nn(seed_arrivals.get(day, 0)) + returns[day]
        sites = integer(sowings.get(day, 0))
        if sites:
            occupied += sites
            seed -= sites*crop.seed_per_site
            ready = day+crop.crop_days
            release[ready] += sites
            harvests[ready] += sites*crop.fresh_kg_per_site*crop.recovery
            returns[ready] += sites*crop.seed_return_per_site
        if occupied > modules*crop.sites_per_module:
            errors.append((day, "site capacity"))
        if seed < seed_floor-1e-9:
            errors.append((day, "seed floor"))
        path.append((day, occupied, seed))
    lots = [(d, crop.ingredient, v, crop.shelf_days)
            for d,v in sorted(harvests.items()) if d <= horizon and v > 0]
    return dict(feasible=not errors, errors=errors, lots=lots, path=path,
                capex=modules*crop.module_cost)


def feed_balance(horizon, lots, demand, floor_by_ingredient):
    """Dated stock ledger, expiry, oldest-expiring-first issue.
    Lots (available_day, ingredient, as_fed_kg, shelf_days). Demand includes
    existing book, breeder and growth reserve cohorts. Floors use same basis.
    Bridge feed is an explicit lot, not assumed to arrive instantaneously.
    """
    integer(horizon)
    receipts = defaultdict(list); stock = defaultdict(list)
    ingredients = set(floor_by_ingredient)
    for k,v in floor_by_ingredient.items():
        nn(v)
    for day, ing, kg, life in lots:
        if integer(day)>horizon or not ing:
            raise ValueError("invalid arrival")
        receipts[day].append((ing, day+positive(integer(life)), nn(kg)))
        ingredients.add(ing)
    for (day, ing), kg in demand.items():
        if integer(day)>horizon or not ing:
            raise ValueError("invalid demand date or ingredient")
        nn(kg); ingredients.add(ing)
    rows=[]; shortage=0.; floor_breach=0.; waste=0.
    for day in range(horizon+1):
        for ing, expires, kg in receipts[day]:
            stock[ing].append([expires, kg])
        for ing in sorted(ingredients):
            expired = sum(q for e,q in stock[ing] if e <= day)
            stock[ing] = sorted([x for x in stock[ing] if x[0]>day])
            need = demand.get((day,ing), 0.)
            room = sum(x[1] for x in stock[ing])
            # Do not raid the protected reserve; report shortage.
            allowed = min(need, max(0.,room-floor_by_ingredient.get(ing,0.)))
            remaining=allowed
            for batch in stock[ing]:
                take=min(batch[1],remaining)
                batch[1]-=take; remaining-=take
            closing=room-allowed
            miss=need-allowed
            breach=max(0.,floor_by_ingredient.get(ing,0.)-closing)
            shortage+=miss; floor_breach+=breach; waste+=expired
            rows.append((day,ing,need,allowed,closing,miss,breach,expired))
    return dict(feasible=shortage<1e-8 and floor_breach<1e-8,
                shortage_kg=shortage, floor_breach_kg_days=floor_breach,
                expired_kg=waste, rows=rows)


def minimum_crop_modules(crop, sowings_by_module, horizon, opening_seed,
                         seed_floor, other_lots, demand, feed_floors,
                         max_modules, seed_arrivals=None):
    """Enumerate integer modules with an explicit caller-provided sowing pattern.
    This is a single-crop capacity screen, not a diet LP or global optimizer.
    Inputs must describe free capacity after baseline reservations.
    """
    for n in range(integer(max_modules)+1):
        schedule=crop_schedule(crop,n,{d:n*k for d,k in sowings_by_module.items()},
                               horizon,opening_seed,seed_floor,seed_arrivals)
        if schedule["feasible"]:
            balance=feed_balance(horizon,other_lots+schedule["lots"],demand,feed_floors)
            if balance["feasible"]:
                return dict(modules=n,capex=schedule["capex"],crop=schedule,feed=balance)
    return None


def price_floor(payment_days, weights, costs, annual_return, minimum_margin,
                advance_min=40., opportunity_pv=0., available_cash=0., reserve=0.):
    """Dated liquidity, PV and margin floors, rounded UP to cents.
    Weights are actual contractual payment shares, sum=1; no default model.
    Available cash must be incremental uncommitted cash, not the same deposit.
    Costs include protected allocations once, not double-counted capex.
    """
    if len(payment_days)!=len(weights) or not weights or abs(sum(weights)-1)>1e-9:
        raise ValueError("payment weights must sum to one")
    if list(payment_days)!=sorted(payment_days):
        raise ValueError("chronological payments required")
    nn(annual_return); nn(advance_min); nn(opportunity_pv)
    nn(available_cash); nn(reserve)
    if fraction(minimum_margin)==1:
        raise ValueError("margin must be below 1")
    events=defaultdict(lambda:[0.,0.])
    for day,w in zip(payment_days,weights):
        events[integer(day)][0]+=fraction(w)
    for day,cost in costs:
        events[integer(day)][1]+=nn(cost)
    advance=events[0][0]
    # Cleared advances, not owner cash, must cover incremental day-zero spend.
    advance_min=max(advance_min,events[0][1])
    if available_cash<reserve or (advance_min>0 and advance==0):
        return None
    pv_factor=sum(w/(1+annual_return)**(day/365) for day,w in zip(payment_days,weights))
    pv_cost=sum(c/(1+annual_return)**(d/365) for d,c in costs)
    total=sum(c for _,c in costs)
    liquidity=0.; cumulative_cost=0.; cumulative_weight=0.
    for d,(w,c) in sorted(events.items()):
        cumulative_cost+=c; cumulative_weight+=w
        needed=max(0.,cumulative_cost+reserve-available_cash)
        if needed>0 and cumulative_weight==0:
            return None
        if cumulative_weight:
            liquidity=max(liquidity,needed/cumulative_weight)
    limits=dict(advance=advance_min/advance if advance else 0.,
                liquidity=liquidity, margin=total/(1-minimum_margin),
                return_floor=(pv_cost+opportunity_pv)/pv_factor)
    # strictly positive economic NPV, even if this is the binding floor
    limits["return_floor"]= (floor(limits["return_floor"]*100+1e-9)+1)/100
    return dict(price=ceil(max(limits.values())*100-1e-9)/100, **limits)


def evaluate_plan(order, scenarios, payment_days, weights, costs, target,
                  willingness_cap, annual_return, minimum_margin,
                  available_cash, reserve, opportunity_pv=0., advance_min=40.,
                  minimum_volume=0, reliability_target=.90, evidence_approved=False):
    """Compare one full-book plan across paired scenario paths.
    Scenarios explicitly include baseline_feasible, breeder_growth_ok,
    capacity mappings (dated *released* grade flows), feed ledger results,
    and probability. Cash stress must be reflected in costs or validated
    separately by caller; probabilities are conditional on input model.
    No purchase or checkout permission, even if planning gates pass.
    """
    order.dates(); integer(minimum_volume); fraction(reliability_target)
    nn(target)
    if willingness_cap is not None:
        nn(willingness_cap)
    if not scenarios or abs(sum(fraction(s["weight"]) for s in scenarios)-1)>1e-9:
        raise ValueError("scenario probabilities must sum to one")
    candidate={(d,order.grade):order.quantity for d in order.dates()}
    outcomes=[]
    for s in scenarios:
        cap=residual_capacity(s["released"],s["existing"],candidate)
        ok=(s["baseline_feasible"] is True and s["breeder_growth_ok"] is True
            and cap["feasible"] and s["feed"]["feasible"] is True
            and s["crop_feasible"] is True and s.get("ration_feasible") is True
            and s["cash_stress_ok"] is True)
        outcomes.append((s["weight"],ok))
    reliability=sum(w for w,ok in outcomes if ok)
    baseline_ok=all(s["baseline_feasible"] is True for s in scenarios if s["weight"]>0)
    pf=price_floor(payment_days,weights,costs,annual_return,minimum_margin,
                   advance_min,opportunity_pv,available_cash,reserve)
    price=None if pf is None else max(pf["price"],ceil(target*100-1e-9)/100)
    finance=None if price is None else contract_screen(payment_days,weights,costs,price,
                 annual_return,available_cash,reserve,willingness_cap,minimum_margin)
    reasons=[]
    if order.quantity*order.count<minimum_volume: reasons.append("minimum volume")
    if not baseline_ok: reasons.append("repair existing book")
    if reliability+1e-9<reliability_target: reasons.append("joint scenario reliability")
    if finance is None or not finance["financial_screen_pass"]: reasons.append("financial or demand gate")
    if not evidence_approved: reasons.append("evidence not approved")
    return dict(planning_pass=not reasons,reasons=reasons,price=price,floor=pf,
                conditional_reliability=reliability,finance=finance,
                live_order_authorized=False,spend_authorized=False)


def ration_screen(ingredient_kg, composition, minimum, maximum, max_dm_share,
                  approved_ingredients):
    """Check an explicit diet, not a formulation optimizer.
    Composition: ingredient -> {"dry_fraction": x, "nutrients": {name:
    kg available nutrient/kg DM}}. Energy can be tracked with its own
    consistent units; nutrient-specific availability must be provided.
    Limits concern absolute nutrient quantities over the ration period.
    Missing composition or eligibility raises, not zero-fills.
    """
    if not set(ingredient_kg).issubset(set(approved_ingredients)):
        raise ValueError("unapproved ingredient")
    nutrients=set(minimum)|set(maximum)
    totals={k:0. for k in nutrients}; dry={}
    for ing,kg in ingredient_kg.items():
        c=composition[ing]
        dry[ing]=nn(kg)*fraction(c["dry_fraction"])
        for k in nutrients:
            totals[k]+=dry[ing]*nn(c["nutrients"][k])
    dm=sum(dry.values())
    errors=[]
    for k,v in minimum.items():
        if totals[k]+1e-9<nn(v): errors.append(("minimum",k))
    for k,v in maximum.items():
        if totals[k]>nn(v)+1e-9: errors.append(("maximum",k))
    for ing,cap in max_dm_share.items():
        fraction(cap)
        if dry.get(ing,0)>cap*dm+1e-9: errors.append(("inclusion",ing))
    return dict(feasible=not errors, errors=errors, dm_kg=dm, nutrient_totals=totals)


def independence(internal_used, external_used, dry_fraction):
    """Actual consumed ingredient flows, not harvested wet weight or stock.
    Report ingredient-specific as-fed ratios AND aggregate DM ratio.
    Feed grown from purchased seed is still dependent on external seed;
    seed, nutrient, water and energy dependence must be reported separately.
    """
    keys=set(internal_used)|set(external_used)
    by_ingredient={}; internal_dm=0.; total_dm=0.
    for k in sorted(keys):
        i=nn(internal_used.get(k,0)); e=nn(external_used.get(k,0))
        dm=fraction(dry_fraction[k])
        by_ingredient[k]=i/(i+e) if i+e else None
        internal_dm+=i*dm; total_dm+=(i+e)*dm
    return dict(by_ingredient=by_ingredient,
                internal_dm_fraction=internal_dm/total_dm if total_dm else None)


def choose_plan(candidates, protected_budget):
    """Rank enumerated, already-evaluated alternatives by economic NPV.
    Each record supplies evaluation, incremental_capex, opportunity_pv,
    and optional independent terminal PV (default zero). Do not add
    projected avoided purchases twice when already reflected in cash flow.
    Alternative plans are mutually exclusive, not additive quotes.
    """
    nn(protected_budget)
    best=None
    for p in candidates:
        ev=p["evaluation"]; capex=nn(p["incremental_capex"])
        if not ev["planning_pass"] or capex>protected_budget:
            continue
        value=ev["finance"]["npv"]-nn(p["opportunity_pv"])+nn(p.get("terminal_pv",0.))
        if best is None or value>best["economic_npv"]:
            best=dict(plan=p,economic_npv=value,spend_authorized=False)
    return best

def minimum_commitment(lead, steps):
    """Monotone lead-day -> minimum total volume, configured by operator.
    Steps are lower lead boundaries; the zero-day tier is mandatory.
    This catalog policy is independent of the cash and capacity checks.
    """
    integer(lead)
    if not steps or 0 not in steps:
        raise ValueError("zero-day commitment tier required")
    prev=0; result=0
    for day,qty in sorted(steps.items()):
        integer(day); integer(qty)
        if qty<prev:
            raise ValueError("commitments must be nondecreasing")
        prev=qty
        if day<=lead:
            result=qty
    return result


def evaluate_prepaid_commission(order, scenarios, costs, prepaid_cents,
                                willingness_cap, annual_return, minimum_margin,
                                available_cash, reserve, targets, horizon,
                                recovery_days, retained_cents, retained_bps,
                                refund_reserve_cents, opportunity_pv=0.,
                                advance_min=40., minimum_volume=0,
                                evidence_approved=False, lead_half_days=30):
    """Compose the mealworm quote screen with the new hard commission gate.

    Only fully prepaid orders; supplied amount must match the approved quote.
    Scenarios supply both evaluate_plan fields and growth_commission fields.
    Every scenario must share the same existing delivery ledger and include
    at least the quoted dated costs (integer cents), with stress costs extra.
    Monetary costs in the legacy quote screen are dollars; new gate uses cents.
    No live quote, order, or commission is authorized here.
    """
    from decimal import Decimal, ROUND_CEILING
    from growth_commission import Order as CommissionOrder, commission_gate, uint

    uint(prepaid_cents)
    if not scenarios:
        raise ValueError("scenario forecasts required")
    costs = list(costs)
    base = defaultdict(Decimal)
    for day, amount in costs:
        base[integer(day)] += Decimal(str(nn(amount)))
    existing = scenarios[0]["existing"]
    for s in scenarios:
        if s["existing"] != existing:
            raise ValueError("existing delivery ledger must be identical across scenarios")
        for day, amount in base.items():
            quoted_cents = int((amount*100).to_integral_value(rounding=ROUND_CEILING))
            if s["incremental_costs"].get(day, -1) < quoted_cents:
                raise ValueError("scenario must fund at least the dated quoted costs")
    quote = evaluate_plan(
        order, scenarios, [0], [1.], costs, prepaid_cents/100,
        willingness_cap, annual_return, minimum_margin, available_cash, reserve,
        opportunity_pv=opportunity_pv, advance_min=advance_min,
        minimum_volume=minimum_volume, reliability_target=1.,
        evidence_approved=evidence_approved)
    upstream_floor = (round(quote["floor"]["price"]*100)
                      if quote["floor"] is not None else prepaid_cents)
    result = commission_gate(
        CommissionOrder(order.grade, order.quantity, order.count,
                        order.lead, order.gap, prepaid_cents),
        existing, targets, scenarios, horizon, recovery_days,
        retained_cents, max(retained_bps, int((Decimal(str(minimum_margin))*10000)
                                               .to_integral_value(rounding=ROUND_CEILING))),
        refund_reserve_cents, upstream_floor,
        evidence_approved=evidence_approved,
        plan_approved=quote["planning_pass"] and
                      quote["price"] is not None and
                      round(quote["price"]*100)==prepaid_cents,
        lead_half_days=lead_half_days)
    return dict(quote=quote, commission=result)
