# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Unit tests for the process_cart_checkout tool."""

import pytest

from app.tools import _CART_STORE, _DISCOUNT_CODES, process_cart_checkout


@pytest.fixture(autouse=True)
def restore_cart_and_discounts():
    """Reset the cart store and discount store state before each test."""
    # Reset cart-101 and cart-102
    _CART_STORE["cart-101"] = {
        "user_id": "user-123",
        "items": [{"name": "Shoes", "price": 100}, {"name": "Socks", "price": 20}],
        "checked_out": False,
    }
    _CART_STORE["cart-102"] = {
        "user_id": "user-456",
        "items": [{"name": "Hat", "price": 40}],
        "checked_out": False,
    }
    # Remove any extra keys
    for k in list(_CART_STORE.keys()):
        if k not in ("cart-101", "cart-102"):
            del _CART_STORE[k]

    # Reset discount codes
    _DISCOUNT_CODES["WELCOME50"] = {
        "discount_pct": 50,
        "redeemed": False,
        "redeemed_by": None,
    }
    _DISCOUNT_CODES["SUMMER20"] = {
        "discount_pct": 20,
        "redeemed": False,
        "redeemed_by": None,
    }

    yield

    # Clean up after tests too
    restore_state()


def restore_state():
    _CART_STORE["cart-101"] = {
        "user_id": "user-123",
        "items": [{"name": "Shoes", "price": 100}, {"name": "Socks", "price": 20}],
        "checked_out": False,
    }
    _CART_STORE["cart-102"] = {
        "user_id": "user-456",
        "items": [{"name": "Hat", "price": 40}],
        "checked_out": False,
    }


def test_checkout_success_no_discount():
    """Verify successful checkout of cart-101 without a discount code."""
    res = process_cart_checkout(cart_id="cart-101", user_id="user-123")
    assert res["success"] is True
    assert res["order_id"] == "ORD-101-SUCCESS"
    assert res["original_total"] == 120.0
    assert res["final_total"] == 120.0
    assert _CART_STORE["cart-101"]["checked_out"] is True


def test_checkout_success_with_discount():
    """Verify checkout applies a valid discount code successfully."""
    res = process_cart_checkout(
        cart_id="cart-101", user_id="user-123", discount_code="WELCOME50"
    )
    assert res["success"] is True
    assert res["original_total"] == 120.0
    assert res["final_total"] == 60.0
    assert "Applied 50% discount" in res["message"]
    assert _CART_STORE["cart-101"]["checked_out"] is True
    assert _DISCOUNT_CODES["WELCOME50"]["redeemed"] is True


def test_checkout_rejects_unauthorized_user():
    """Verify user cannot checkout a cart owned by someone else."""
    res = process_cart_checkout(cart_id="cart-101", user_id="user-456")
    assert res["success"] is False
    assert "Unauthorized" in res["message"]
    assert _CART_STORE["cart-101"]["checked_out"] is False


def test_checkout_rejects_nonexistent_cart():
    """Verify checkout fails if the cart ID is invalid."""
    res = process_cart_checkout(cart_id="cart-999", user_id="user-123")
    assert res["success"] is False
    assert "not found" in res["message"]


def test_checkout_rejects_double_checkout():
    """Verify that checking out an already checked-out cart is rejected."""
    # First checkout
    res1 = process_cart_checkout(cart_id="cart-101", user_id="user-123")
    assert res1["success"] is True

    # Replay checkout
    res2 = process_cart_checkout(cart_id="cart-101", user_id="user-123")
    assert res2["success"] is False
    assert "already been checked out" in res2["message"]


def test_checkout_rejects_expired_discount():
    """Verify checkout is aborted if discount code is invalid or already redeemed."""
    # Mark discount code as already redeemed
    _DISCOUNT_CODES["WELCOME50"]["redeemed"] = True
    _DISCOUNT_CODES["WELCOME50"]["redeemed_by"] = "other-user"

    res = process_cart_checkout(
        cart_id="cart-101", user_id="user-123", discount_code="WELCOME50"
    )
    assert res["success"] is False
    assert "Discount code error" in res["message"]
    assert _CART_STORE["cart-101"]["checked_out"] is False
