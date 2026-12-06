from decimal import Decimal, localcontext


def estimate_demand(
    price: Decimal,
    reference_price: Decimal,
    reference_quantity: Decimal,
    elasticity: Decimal,
) -> Decimal:
    if price <= 0 or reference_price <= 0:
        raise ValueError("price and reference_price must be positive")
    if reference_quantity < 0:
        raise ValueError("reference_quantity must not be negative")
    with localcontext() as context:
        context.prec = 34
        ratio = price / reference_price
        return reference_quantity * (elasticity * ratio.ln()).exp()
