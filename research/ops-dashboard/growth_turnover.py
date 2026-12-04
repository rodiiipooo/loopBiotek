"""Pure planning screens. No live order, expenditure or evidence approval."""
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_CEILING
from math import isfinite


def _number(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not isfinite(x):
        raise ValueError("finite numeric input required")
    return x


def _nonnegative(x):
    if _number(x) < 0:
        raise ValueError("negative input")
    return x


def _integer(x, minimum=0):
    if isinstance(x, bool) or not isinstance(x, int) or x < minimum:
        raise ValueError("integer input outside domain")
    return x


def turnover_screen(opening, organic_additions, internal, existing_sales,
                    eligible_remaining, minimum_growth, sale_to_retained):
    """All stocks/flows use the same productive units and one period.

    organic_additions is net of biological losses, may be negative, excludes
    purchases. existing_sales is productive removal, not sales dollars.
    eligible_remaining already excludes commitments; use stage ledger first.
    sale_to_retained < 1 implements strict sales-below-retained-growth policy.
    No positive sales room if baseline violates growth or ratio.
    """
    for x in (opening, internal, existing_sales, eligible_remaining, minimum_growth,
              sale_to_retained):
        _nonnegative(x)
    _number(organic_additions)
    if opening <= 0 or sale_to_retained >= 1:
        raise ValueError("positive opening stock and ratio in [0,1) required")
    net = organic_additions - internal
    limit = min(net - minimum_growth * opening,
                net * sale_to_retained / (1 + sale_to_retained))
    baseline_ok = existing_sales <= limit + 1e-9
    remaining = min(eligible_remaining, max(0., limit - existing_sales)) if baseline_ok else 0.
    return dict(baseline_feasible=baseline_ok, total_sale_limit=max(0., limit),
                additional_sale_limit=remaining,
                retained_growth_at_limit=(net-existing_sales-remaining)/opening,
                live_order_authorized=False, spend_authorized=False)


def uniform_quote(quantity, count, lead, gap, scale, exponent, wait_per_30d,
                  term_discount, frequency_premium, inflation=0., treasury=0.,
                  treasury_weight=0., delivery_cost=0., financial_floor=None,
                  willingness_cap=None, reference_quantity=1000):
    """Quote only. All discounts apply once; floor/cap are total contract USD.

    scale is reference package price; reference_quantity=1000 matches
    legacy mealworm reference_price. Set explicitly for other products.
    No automatic acceptance; evidence, stage, capacity and dated cash are
    checked elsewhere. Missing demand or floor fails closed.
    """
    _integer(quantity, 1); _integer(count, 1); _integer(lead); _integer(gap, 1)
    for x in (scale, exponent, wait_per_30d, term_discount, frequency_premium,
              treasury, treasury_weight, delivery_cost, reference_quantity):
        _nonnegative(x)
    if scale <= 0 or reference_quantity <= 0 or not 0 < exponent <= 1 or any(x > 1 for x in
            (wait_per_30d, term_discount, frequency_premium, treasury_weight)):
        raise ValueError("invalid commercial coefficients")
    if _number(inflation) <= -1:
        raise ValueError("inflation must exceed -1")
    for x in (financial_floor, willingness_cap):
        if x is not None:
            _nonnegative(x)
    wait = max(0., 1-wait_per_30d*max(0, lead-1)/30)
    term = max(0., 1-term_discount*(count-1))
    freq = 1+frequency_premium*max(0., min(1., (30-gap)/25)) if count > 1 else 1
    index = ((1+inflation)/(1+treasury_weight*treasury))**(lead/365)
    target = scale * (quantity/reference_quantity)**exponent * index * wait * term * freq + delivery_cost
    _nonnegative(target)
    per = max(Decimal(str(target)), Decimal(str(financial_floor or 0))/count)
    cents = int((per*100).to_integral_value(rounding=ROUND_CEILING))
    total = cents * count
    passed = (financial_floor is not None and willingness_cap is not None
              and total > 0 and Decimal(total)/100 <= Decimal(str(willingness_cap)))
    return dict(delivery_cents=cents, total_cents=total, price_screen_pass=passed,
                delivery_days=[lead+i*gap for i in range(count)],
                live_order_authorized=False, spend_authorized=False)


def monthly_commitments(events, first_month, months, target_cents, month_floor_cents):
    """Signed recurring delivery values, not deposits or recognized revenue.

    events: unique delivery_id, due (ISO date), net_cents (int), signed and
    recurring (bool). Caller supplies current noncancelled schedule, net of
    discounts and taxes. Include zero months. No projected renewals.
    """
    start = date.fromisoformat(first_month)
    if start.day != 1:
        raise ValueError("first_month must be first calendar day")
    _integer(months, 1); _integer(target_cents); _integer(month_floor_cents)
    serial = start.year*12+start.month-1
    buckets = {(serial+i)//12*100+(serial+i)%12+1: 0 for i in range(months)}
    seen = set()
    for e in events:
        key = e["delivery_id"]
        if not isinstance(key, str) or not key or key in seen:
            raise ValueError("missing or duplicate delivery ID")
        seen.add(key)
        d = date.fromisoformat(e["due"])
        amount = _integer(e["net_cents"])
        if not isinstance(e["signed"], bool) or not isinstance(e["recurring"], bool):
            raise ValueError("explicit boolean flags required")
        month = d.year*100+d.month
        if e["signed"] and e["recurring"] and month in buckets:
            buckets[month] += amount
    total = sum(buckets.values())
    return dict(monthly_cents=buckets, total_cents=total, average_cents=total/months,
                target_pass=total >= target_cents*months and min(buckets.values()) >= month_floor_cents,
                financing_authorized=False)
