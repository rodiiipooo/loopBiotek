"""Prepaid order commission gate, planning only; no live order or payout authority.

Forecasts must be produced by species-specific, mass-conserving cohort/culture
models. No assumed biological rate, inventory equivalence, or supplier price.
Money is integer USD cents. Sale units are integer SKU-specific quanta.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING
from math import isfinite


def uint(x):
    if type(x) is not int or x < 0:
        raise ValueError("nonnegative integer required")
    return x


@dataclass(frozen=True)
class Order:
    sku: str
    quantity: int
    count: int
    lead: int
    gap: int
    prepaid_cents: int

    def deliveries(self):
        if not self.sku or not all(uint(x) > 0 for x in
                                  (self.quantity, self.count, self.lead, self.gap)):
            raise ValueError("positive order features and SKU required")
        uint(self.prepaid_cents)
        return {(self.lead+i*self.gap, self.sku): self.quantity
                for i in range(self.count)}


@dataclass(frozen=True)
class GrowthTarget:
    """Protected pool; units independent of sale SKU. Daily net rate in bps.

    anchor is the required permanent productive stock at day zero before sales;
    include any promised order-funded additions by their commissioning dates in
    dated_floor. Set anchor above zero. Do not reset it downward after sales.
    """
    anchor: int
    daily_bps: int
    dated_floor: dict

    def floor(self, day):
        uint(day)
        if not uint(self.anchor):
            raise ValueError("positive growth anchor required")
        rate = Decimal(1) + Decimal(uint(self.daily_bps))/10000
        return max(uint(self.dated_floor[day]),
                   int((Decimal(self.anchor)*rate**day).to_integral_value(
                       rounding=ROUND_CEILING)))


def progressive_share_bps(prepaid_cents):
    """Proposed smooth order-size incentive: 10% to 50% of FREE surplus.

    Interpolate between order-value knots; never a rate on gross revenue.
    Policy only; explicit operator approval required to pay.
    """
    x = uint(prepaid_cents)
    knots = [(0,1000),(10000,1500),(25000,2000),(50000,2500),
             (100000,3000),(250000,3500),(500000,4000),(1000000,5000)]
    for (a,r),(b,s) in zip(knots,knots[1:]):
        if x <= b:
            return r+(s-r)*(x-a)//(b-a)
    return knots[-1][1]


def commission_gate(order, existing, targets, scenarios, horizon,
                    recovery_days, retained_cents, retained_bps,
                    refund_reserve_cents, upstream_floor_cents,
                    evidence_approved=False, plan_approved=False, lead_half_days=30):
    """Hard gate across ALL supplied downside paths, not independent quantiles.

    Existing and released are (day, SKU) -> nonoverlapping saleable flows.
    Each scenario supplies:
      stock: day -> protected pool -> POST-delivery viable productive units
      released: dated full-book saleable flows, net of protected retention
      resource_ok: day -> bool (feed/substrate, equipment, labor, quality)
      baseline_ok: bool (pre-existing book feasible, no hidden subsidy)
      incremental_costs: day -> cents (all acquisition/fulfillment/growth costs,
          including supplier pack rounding, fees, taxes owed, replacements)
      cash_floor_ok: day -> bool (existing full-book obligations/reserves intact
          independently of this order; all old funding already allocated)
    Only cleared day-zero new-order receipts fund incremental costs and
    commission; no assumed future receipts, credit or terminal asset sale.
    Cash reserve is ring-fenced through horizon, not deducted twice.
    upstream_floor_cents is the approved no-commission quote floor, including
    return/opportunity and demand checks in upstream plan_approved.
    """
    candidate=order.deliveries()
    if not uint(lead_half_days):
        raise ValueError("positive lead half-days required")
    uint(horizon)
    if not uint(recovery_days):
        raise ValueError("positive post-delivery recovery horizon required")
    for mapping in (existing,candidate):
        for (day,sku),q in mapping.items():
            uint(day); uint(q)
            if not sku:
                raise ValueError("SKU required")
    if horizon < max(d for d,_ in set(existing)|set(candidate))+recovery_days:
        raise ValueError("horizon must cover entire book and recovery")
    p=order.prepaid_cents
    for v in (retained_cents,retained_bps,refund_reserve_cents,upstream_floor_cents):
        uint(v)
    if retained_bps>10000:
        raise ValueError("retention bps outside [0,10000]")
    if not targets or not scenarios:
        raise ValueError("explicit protected pools and scenario paths required")
    days=set(range(horizon+1))
    floors={}
    for name,target in targets.items():
        if not name or set(target.dated_floor)!=days:
            raise ValueError("complete dated reserve trajectory required")
        floors[name]={d:target.floor(d) for d in days}
    book={k:existing.get(k,0)+candidate.get(k,0)
          for k in set(existing)|set(candidate)}
    reasons=[]
    if evidence_approved is not True: reasons.append("evidence not approved")
    if plan_approved is not True: reasons.append("upstream plan not approved")
    if p<upstream_floor_cents: reasons.append("below approved price floor")
    retained=max(retained_cents,(p*retained_bps+9999)//10000)
    caps=[]
    diagnostics=[]
    for i,s in enumerate(scenarios):
        errors=[]
        for field in ("stock","resource_ok","cash_floor_ok","incremental_costs"):
            if set(s[field])!=days:
                raise ValueError("complete daily scenario required: "+field)
        if s["baseline_ok"] is not True:
            errors.append("existing book infeasible")
        for (d,sku),q in s["released"].items():
            uint(d); uint(q)
            if d>horizon or not sku:
                raise ValueError("invalid released flow")
        for key,q in book.items():
            if key not in s["released"] or s["released"][key]<q:
                errors.append(("delivery shortage",key))
        cash=p-refund_reserve_cents
        min_cash=cash
        for d in range(horizon+1):
            if set(s["stock"][d])!=set(targets):
                raise ValueError("missing or unexpected protected pool")
            for name in targets:
                if uint(s["stock"][d][name])<floors[name][d]:
                    errors.append(("growth floor",d,name))
            if s["resource_ok"][d] is not True:
                errors.append(("resource capacity",d))
            if s["cash_floor_ok"][d] is not True:
                errors.append(("existing cash floor",d))
            cash-=uint(s["incremental_costs"][d])
            min_cash=min(min_cash,cash)
        # Refund cash remains reserved even after final delivery; conservative.
        cap=min(min_cash,cash-retained,p-upstream_floor_cents)
        if cap<0:
            errors.append("insufficient order funding")
        caps.append(cap)
        diagnostics.append(dict(scenario=i,errors=errors,headroom_cents=cap))
        if errors: reasons.append(("scenario failed",i))
    eligible=not reasons
    maximum=max(0,min(caps)) if eligible else 0
    share=progressive_share_bps(p)
    base=maximum*share//10000
    proposed=base*order.lead//(order.lead+lead_half_days)
    return dict(planning_pass=eligible,reasons=reasons,
                maximum_commission_cents=maximum,proposed_commission_cents=proposed,
                base_commission_cents=base,lead_half_days=lead_half_days,
                order=order,lead_grid_review_required=True,
                share_of_surplus_bps=share,retained_cash_cents=retained,
                refund_reserve_cents=refund_reserve_cents,scenarios=diagnostics,
                minimum_growth_path=floors,live_order_authorized=False,
                payout_authorized=False)


def price_for_commission(fixed_cost_cents, refund_reserve_cents,
                         retained_cents, retained_bps, commission_cents):
    """Fully prepaid cash-only floor for fixed costs, fixed-dollar commission.

    Does not replace demand, PV, dated biology, or upstream quote-floor checks.
    """
    for x in (fixed_cost_cents,refund_reserve_cents,retained_cents,
              retained_bps,commission_cents): uint(x)
    if retained_bps>=10000:
        raise ValueError("retention bps must be below 10000")
    base=fixed_cost_cents+refund_reserve_cents+commission_cents
    return max(base+retained_cents,
               (base*10000+9999-retained_bps)//(10000-retained_bps))


def lead_commission_grid(rows, allowed_leads):
    """Monotone payout ceiling for a COMPLETE family of interchangeable quotes.

    rows: (Order, commission_gate result) for every configured allowed lead.
    Hold SKU, quantity, delivery count, gap, pricing snapshot, existing book,
    protected growth policy, and downside scenario methodology fixed. Recompute
    all alternatives from the same inventory/cash snapshot; they are mutually
    exclusive, never jointly reserved. Caller must supply the actual lead grid,
    including ineligible rows; no missing or duplicate lead values permitted.

    Economic maxima may be non-monotone (price discounts, bulk lot rounding).
    For feasible rows, the suffix minimum of base commissions is the greatest
    nondecreasing envelope under those bases. Multiply by the increasing
    lead/(lead+half_days) factor and round DOWN. Thus earlier feasible leads
    cannot pay more than later feasible leads, even with lower later prices.
    Ties can occur at zero or due to cents rounding. Ineligible rows pay zero
    and are not offers; they do not constrain feasible alternatives.
    """
    rows=list(rows)
    allowed=list(allowed_leads)
    if not allowed or any(not uint(d) for d in allowed) or len(set(allowed))!=len(allowed):
        raise ValueError("unique positive allowed lead days required")
    if sorted(o.lead for o,_ in rows)!=sorted(allowed):
        raise ValueError("complete lead grid required")
    first=rows[0][0]
    family=(first.sku,first.quantity,first.count,first.gap)
    half=rows[0][1]["lead_half_days"]
    if not uint(half):
        raise ValueError("positive lead half-days required")
    for o,r in rows:
        o.deliveries()
        if (o.sku,o.quantity,o.count,o.gap)!=family:
            raise ValueError("only first delivery lead may vary in quote family")
        if r["order"]!=o or r["lead_half_days"]!=half:
            raise ValueError("mismatched gate result or lead policy")
        base=uint(r["base_commission_cents"])
        cap=uint(r["maximum_commission_cents"])
        local=uint(r["proposed_commission_cents"])
        if base>cap or local!=base*o.lead//(o.lead+half):
            raise ValueError("inconsistent commission gate result")
        if r["planning_pass"] is not True and (base or cap or local):
            raise ValueError("failed quotes cannot earn commission")
    envelope=None
    out={}
    for o,r in sorted(rows,key=lambda row:row[0].lead,reverse=True):
        payout=0
        if r["planning_pass"] is True:
            base=r["base_commission_cents"]
            envelope=base if envelope is None else min(envelope,base)
            payout=envelope*o.lead//(o.lead+half)
        out[o.lead]=dict(r,grid_commission_cents=payout,
                         lead_grid_review_required=False,payout_authorized=False)
    return dict(sorted(out.items()))
