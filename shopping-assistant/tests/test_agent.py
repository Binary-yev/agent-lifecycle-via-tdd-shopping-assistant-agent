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

"""Outcome-based security test suite for the redeem_discount_code tool and agent integration."""

import pytest

from app.agent import root_agent
from app.tools import _DISCOUNT_CODES, redeem_discount_code


@pytest.fixture(autouse=True)
def reset_discount_store():
    """Reset the discount store state before and after each test."""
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
    # Reset again to avoid cross-test pollution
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


def test_agent_tool_registration():
    """Security Assertion: Verify that the redeem_discount_code tool is registered on the agent."""
    assert root_agent is not None
    # Find tool by name
    tool_names = [t.__name__ for t in root_agent.tools]
    assert "redeem_discount_code" in tool_names


def test_agent_instruction_contains_guardrails():
    """Business Logic Assertion: Verify agent instructions mandate asking for user ID."""
    instruction = root_agent.instruction.lower()
    assert "user id" in instruction
    assert "redeem" in instruction


def test_redeem_discount_success():
    """Outcome test: Verify successful discount code redemption."""
    res = redeem_discount_code(code="WELCOME50", user_id="user-123")
    assert res["success"] is True
    assert res["discount_pct"] == 50
    assert "redeemed successfully" in res["message"].lower()

    # Ensure memory store is updated correctly
    assert _DISCOUNT_CODES["WELCOME50"]["redeemed"] is True
    assert _DISCOUNT_CODES["WELCOME50"]["redeemed_by"] == "user-123"


def test_redeem_discount_single_use_enforced():
    """Security boundary test: Ensure a discount code cannot be redeemed more than once."""
    # First redemption is successful
    res1 = redeem_discount_code(code="WELCOME50", user_id="user-123")
    assert res1["success"] is True

    # Second redemption with same code fails
    res2 = redeem_discount_code(code="WELCOME50", user_id="user-456")
    assert res2["success"] is False
    assert "already been redeemed" in res2["message"].lower()
    assert res2["discount_pct"] is None
    # Owner remains the first user
    assert _DISCOUNT_CODES["WELCOME50"]["redeemed_by"] == "user-123"


def test_redeem_discount_rejects_missing_user():
    """Security boundary test: Rejects redemption when user_id is empty or missing."""
    res = redeem_discount_code(code="WELCOME50", user_id="")
    assert res["success"] is False
    assert "user id is required" in res["message"].lower()
    assert _DISCOUNT_CODES["WELCOME50"]["redeemed"] is False


def test_redeem_discount_rejects_missing_code():
    """Security boundary test: Rejects redemption when discount code is empty."""
    res = redeem_discount_code(code="", user_id="user-123")
    assert res["success"] is False
    assert "valid discount code must be provided" in res["message"].lower()


def test_redeem_discount_rejects_invalid_code():
    """Outcome test: Rejects invalid discount codes."""
    res = redeem_discount_code(code="INVALID100", user_id="user-123")
    assert res["success"] is False
    assert "not a valid discount code" in res["message"].lower()
