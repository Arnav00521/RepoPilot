"""Shopping cart: a cart is a list of items, each a dict with name, price, quantity."""


def add_item(cart, name, price, quantity=1):
    """Put an item in the cart, or increase its quantity if already there."""
    for item in cart:
        if item["name"] == name:
            item["quantity"] += quantity
            return cart
    cart.append({"name": name, "price": price, "quantity": quantity})
    return cart


def remove_item(cart, name):
    """Take an item out of the cart completely."""
    return [item for item in cart if item["name"] != name]


def cart_subtotal(cart):
    """Sum of price times quantity for every item, before discounts and tax."""
    return sum(item["price"] * item["quantity"] for item in cart)
