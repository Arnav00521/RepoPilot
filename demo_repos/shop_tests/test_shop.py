"""Tests for the demo shop. Point PYTHONPATH at demo_repos/shop (or shop_buggy) to run them."""

import pytest

from discounts import calculate_bulk_discount
from orders import cancel_order
from payments import calculate_total


def test_ten_items_get_the_bulk_discount():
    assert calculate_bulk_discount(10, 2.0) == 19.0


def test_nine_items_pay_full_price():
    assert calculate_bulk_discount(9, 2.0) == 18.0


def test_tax_is_charged_on_the_discounted_price():
    # 100 with SAVE10 -> 90, plus 18% tax on 90 (16.2) -> 106.2
    total = calculate_total(100, "SAVE10")

    assert total == pytest.approx(106.2)


def test_placed_order_can_be_cancelled():
    order = cancel_order({"status": "placed"})

    assert order["status"] == "cancelled"


def test_shipped_order_cannot_be_cancelled():
    with pytest.raises(ValueError):
        cancel_order({"status": "shipped"})
