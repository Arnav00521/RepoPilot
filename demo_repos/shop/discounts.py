"""Coupons and special offers."""

COUPONS = {"SAVE10": 0.10, "WELCOME20": 0.20}


def validate_coupon_code(code):
    """Check that a coupon code exists and has not been mistyped."""
    return code.strip().upper() in COUPONS


def apply_coupon(subtotal, code):
    """Reduce the subtotal by the percentage the coupon is worth."""
    if not validate_coupon_code(code):
        return subtotal
    rate = COUPONS[code.strip().upper()]
    return subtotal - subtotal * rate


def calculate_bulk_discount(quantity, unit_price):
    """Ten or more of the same product get 5% off that product."""
    total = quantity * unit_price
    if quantity >= 10:
        total = total * 0.95
    return total
