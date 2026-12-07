"""Turning a cart into an order and tracking it."""

import datetime


def create_order(user_id, cart, total):
    """Record a new order for a user."""
    return {"user_id": user_id, "items": list(cart), "total": total, "status": "placed"}


def cancel_order(order):
    """Cancel an order, unless it has already been shipped."""
    if order["status"] == "shipped":
        raise ValueError("shipped orders cannot be cancelled")
    order["status"] = "cancelled"
    return order


def estimate_delivery_date(order_date, express=False):
    """Day the parcel should arrive: 2 days for express, 5 otherwise."""
    days = 2 if express else 5
    return order_date + datetime.timedelta(days=days)
