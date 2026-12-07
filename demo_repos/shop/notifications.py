"""Messages sent to customers."""


def send_order_confirmation(email, order):
    """Compose the message telling a customer their order was placed."""
    return f"To: {email}\nThanks! Your order of {len(order['items'])} item(s) is confirmed."


def send_shipping_update(email, order, tracking_number):
    """Compose the message telling a customer their parcel is on its way."""
    return f"To: {email}\nYour order has shipped. Tracking number: {tracking_number}"
