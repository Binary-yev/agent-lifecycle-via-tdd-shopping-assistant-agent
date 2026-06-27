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

"""Shopping assistant tools — discount code redemption."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, Field, ValidationError

# ---------------------------------------------------------------------------
# In-memory discount code store
# ---------------------------------------------------------------------------
# Each entry tracks the discount percentage and whether it has been redeemed.
# In a real system this would be backed by a database.
_DISCOUNT_CODES: dict[str, dict] = {
    "WELCOME50": {"discount_pct": 50, "redeemed": False, "redeemed_by": None},
    "SUMMER20": {"discount_pct": 20, "redeemed": False, "redeemed_by": None},
}


def redeem_discount_code(code: str, user_id: str) -> dict:
    """Attempt to redeem a single-use discount code for a registered user.

    Checks the in-memory store to validate the code, ensures it has not
    already been redeemed, and marks it as used upon successful redemption.

    Args:
        code: The discount code string to redeem (e.g. "WELCOME50").
        user_id: The unique identifier of the registered user redeeming
            the code. Must be a non-empty string.

    Returns:
        A dictionary with the following keys:
            - ``success`` (bool): Whether the code was redeemed successfully.
            - ``message`` (str): A human-readable result message.
            - ``discount_pct`` (int | None): The discount percentage applied,
              or ``None`` if redemption failed.
    """
    # --- Input validation ---
    if not code or not isinstance(code, str):
        return {
            "success": False,
            "message": "A valid discount code must be provided.",
            "discount_pct": None,
        }

    if not user_id or not isinstance(user_id, str):
        return {
            "success": False,
            "message": "A registered user ID is required to redeem a code.",
            "discount_pct": None,
        }

    normalized_code = code.strip().upper()

    # --- Code lookup ---
    entry = _DISCOUNT_CODES.get(normalized_code)
    if entry is None:
        return {
            "success": False,
            "message": f"Code '{normalized_code}' is not a valid discount code.",
            "discount_pct": None,
        }

    # --- Single-use enforcement ---
    if entry["redeemed"]:
        return {
            "success": False,
            "message": (
                f"Code '{normalized_code}' has already been redeemed "
                f"and cannot be used again."
            ),
            "discount_pct": None,
        }

    # --- Redeem ---
    entry["redeemed"] = True
    entry["redeemed_by"] = user_id

    discount_pct = entry["discount_pct"]
    return {
        "success": True,
        "message": (
            f"Code '{normalized_code}' redeemed successfully! "
            f"You received a {discount_pct}% discount."
        ),
        "discount_pct": discount_pct,
    }


# ---------------------------------------------------------------------------
# In-memory loyalty points store
# ---------------------------------------------------------------------------
_LOYALTY_STORE: dict[str, int] = {}


class AwardLoyaltyPointsInput(BaseModel):
    """Pydantic schema for validation of loyalty points inputs."""

    user_id: str = Field(..., min_length=1)
    points: Annotated[int, Field(gt=0, le=1000)] = Field(
        ..., description="Points to award (must be between 1 and 1000 inclusive)."
    )


def award_loyalty_points(user_id: str, points: int) -> dict:
    """Award loyalty points to a registered user's account after a successful purchase.

    Validates inputs using a strict Pydantic schema to enforce positive
    bounds and transaction limits (maximum 1,000 points per call).

    Args:
        user_id: The unique identifier of the registered user. Must be a non-empty string.
        points: The number of loyalty points to award. Must be between 1 and 1000.

    Returns:
        A dictionary with the following keys:
            - ``success`` (bool): Whether points were awarded successfully.
            - ``message`` (str): A human-readable result message.
            - ``points_awarded`` (int | None): The number of points awarded,
              or ``None`` if validation failed.
    """
    try:
        # Enforce strict input validation using the Pydantic schema
        validated = AwardLoyaltyPointsInput(user_id=user_id, points=points)
    except ValidationError as e:
        error_msgs = [f"{err['loc'][0]}: {err['msg']}" for err in e.errors()]
        return {
            "success": False,
            "message": f"Input validation failed: {'; '.join(error_msgs)}",
            "points_awarded": None,
        }

    uid = validated.user_id
    pts = validated.points

    # Update store
    current_balance = _LOYALTY_STORE.get(uid, 0)
    new_balance = current_balance + pts
    _LOYALTY_STORE[uid] = new_balance

    return {
        "success": True,
        "message": (
            f"Successfully awarded {pts} loyalty points to user '{uid}'. "
            f"New balance: {new_balance} points."
        ),
        "points_awarded": pts,
    }


# ---------------------------------------------------------------------------
# In-memory cart database
# ---------------------------------------------------------------------------
_CART_STORE: dict[str, dict] = {
    "cart-101": {
        "user_id": "user-123",
        "items": [{"name": "Shoes", "price": 100}, {"name": "Socks", "price": 20}],
        "checked_out": False,
    },
    "cart-102": {
        "user_id": "user-456",
        "items": [{"name": "Hat", "price": 40}],
        "checked_out": False,
    },
}


class ProcessCartCheckoutInput(BaseModel):
    """Pydantic schema for validation of cart checkout inputs."""

    cart_id: str = Field(..., min_length=1)
    user_id: str = Field(..., min_length=1)
    discount_code: str | None = Field(
        None, description="Optional discount code to apply."
    )


def process_cart_checkout(
    cart_id: str, user_id: str, discount_code: str | None = None
) -> dict:
    """Process checkout for a shopping cart, applying an optional discount code.

    Enforces input structure using Pydantic, validates cart ownership to
    prevent unauthorized access, and checks that the cart has not been
    checked out previously to prevent double-checkout replay exploits.

    Args:
        cart_id: The ID of the cart to checkout.
        user_id: The ID of the user requesting checkout. Must match cart owner.
        discount_code: An optional discount code to apply.

    Returns:
        A dictionary with the following keys:
            - ``success`` (bool): Whether checkout succeeded.
            - ``message`` (str): A detailed success or error message.
            - ``order_id`` (str | None): A simulated order confirmation ID,
              or ``None`` if checkout failed.
            - ``original_total`` (float | None): Pre-discount cart total.
            - ``final_total`` (float | None): Post-discount total.
    """
    try:
        # Pydantic validation
        validated = ProcessCartCheckoutInput(
            cart_id=cart_id, user_id=user_id, discount_code=discount_code
        )
    except ValidationError as e:
        error_msgs = [f"{err['loc'][0]}: {err['msg']}" for err in e.errors()]
        return {
            "success": False,
            "message": f"Input validation failed: {'; '.join(error_msgs)}",
            "order_id": None,
            "original_total": None,
            "final_total": None,
        }

    cid = validated.cart_id
    uid = validated.user_id
    code = validated.discount_code

    # 1. Lookup cart
    cart = _CART_STORE.get(cid)
    if not cart:
        return {
            "success": False,
            "message": f"Cart '{cid}' not found.",
            "order_id": None,
            "original_total": None,
            "final_total": None,
        }

    # 2. Authorization (Ownership check)
    if cart["user_id"] != uid:
        return {
            "success": False,
            "message": "Unauthorized to checkout this cart.",
            "order_id": None,
            "original_total": None,
            "final_total": None,
        }

    # 3. Double-Checkout Prevention (Replay check)
    if cart["checked_out"]:
        return {
            "success": False,
            "message": f"Cart '{cid}' has already been checked out.",
            "order_id": None,
            "original_total": None,
            "final_total": None,
        }

    # Calculate base price
    original_total = float(sum(item["price"] for item in cart["items"]))
    final_total = original_total
    discount_msg = ""

    # 4. Process Discount Code if provided
    if code:
        redeem_res = redeem_discount_code(code=code, user_id=uid)
        if not redeem_res["success"]:
            return {
                "success": False,
                "message": f"Checkout aborted. Discount code error: {redeem_res['message']}",
                "order_id": None,
                "original_total": None,
                "final_total": None,
            }
        discount_pct = redeem_res["discount_pct"]
        if discount_pct:
            discount_amount = original_total * (discount_pct / 100.0)
            final_total = max(0.0, original_total - discount_amount)
            discount_msg = (
                f" (Applied {discount_pct}% discount, saved ${discount_amount:.2f})"
            )

    # Mark cart as checked out (update state)
    cart["checked_out"] = True
    order_id = f"ORD-{cid[5:] if cid.startswith('cart-') else cid}-SUCCESS"

    return {
        "success": True,
        "message": f"Order processed successfully!{discount_msg}",
        "order_id": order_id,
        "original_total": original_total,
        "final_total": final_total,
    }
