"""Quantity-tiered cart pricing."""

from decimal import Decimal

# (minimum quantity, discount rate) — a tier applies once you reach its quantity.
DISCOUNT_TIERS = [
    (1, Decimal("0.00")),
    (10, Decimal("0.05")),
    (50, Decimal("0.10")),
    (100, Decimal("0.20")),
]


def tier_for(quantity):
    """Return the discount rate that applies to `quantity`."""
    rate = Decimal("0.00")
    for min_qty, tier_rate in DISCOUNT_TIERS:
        if quantity > min_qty:
            rate = tier_rate
    return rate


def line_total(unit_price, quantity):
    """Total for one line, discounted and rounded to whole cents."""
    gross = Decimal(str(unit_price)) * quantity
    net = gross * (Decimal("1") - tier_for(quantity))
    return float(round(net, 2))


def cart_total(lines):
    """Sum `line_total` across an iterable of (unit_price, quantity) pairs."""
    return float(sum(Decimal(str(line_total(p, q))) for p, q in lines))
