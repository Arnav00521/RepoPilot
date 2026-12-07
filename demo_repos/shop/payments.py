"""Charging customers and giving money back."""

TAX_RATE = 0.18


def calculate_tax(amount):
    """Tax charged on an amount."""
    return amount * TAX_RATE


def calculate_total(subtotal, coupon_code=None):
    """Final amount the customer pays: discounted subtotal plus tax."""
    from discounts import apply_coupon

    discounted = apply_coupon(subtotal, coupon_code) if coupon_code else subtotal
    return discounted + calculate_tax(discounted)


def process_payment(card_number, amount):
    """Charge a card. Returns a receipt dict, or raises if the card is invalid."""
    if len(card_number) != 16 or not card_number.isdigit():
        raise ValueError("invalid card number")
    if amount <= 0:
        raise ValueError("amount must be positive")
    return {"status": "paid", "amount": amount, "card_last4": card_number[-4:]}


def refund_payment(receipt, amount):
    """Return money from an earlier payment, never more than was paid."""
    if amount > receipt["amount"]:
        raise ValueError("cannot refund more than was paid")
    return {"status": "refunded", "amount": amount}
