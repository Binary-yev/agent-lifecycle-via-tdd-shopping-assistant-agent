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

"""Unit tests for the award_loyalty_points tool."""

import pytest

from app.tools import _LOYALTY_STORE, award_loyalty_points


@pytest.fixture(autouse=True)
def clean_store():
    """Clear the in-memory loyalty store before each test."""
    _LOYALTY_STORE.clear()
    yield
    _LOYALTY_STORE.clear()


def test_award_points_success():
    """Verify that points are successfully awarded to a user and balance is updated."""
    res = award_loyalty_points(user_id="user-123", points=500)
    assert res["success"] is True
    assert "Successfully awarded 500 loyalty points" in res["message"]
    assert res["points_awarded"] == 500
    assert _LOYALTY_STORE["user-123"] == 500


def test_award_points_accumulation():
    """Verify that multiple consecutive awards accumulate correctly."""
    award_loyalty_points(user_id="user-123", points=200)
    res = award_loyalty_points(user_id="user-123", points=350)
    assert res["success"] is True
    assert _LOYALTY_STORE["user-123"] == 550


def test_award_points_rejects_negative_and_zero():
    """Verify that the tool rejects non-positive point values."""
    # Negative points
    res = award_loyalty_points(user_id="user-123", points=-50)
    assert res["success"] is False
    assert "Input validation failed" in res["message"]
    assert _LOYALTY_STORE.get("user-123") is None

    # Zero points
    res = award_loyalty_points(user_id="user-123", points=0)
    assert res["success"] is False
    assert "Input validation failed" in res["message"]
    assert _LOYALTY_STORE.get("user-123") is None


def test_award_points_rejects_excessive_value():
    """Verify that the tool rejects values exceeding the limit of 1,000 points."""
    res = award_loyalty_points(user_id="user-123", points=1001)
    assert res["success"] is False
    assert "Input validation failed" in res["message"]
    assert _LOYALTY_STORE.get("user-123") is None


def test_award_points_rejects_empty_user():
    """Verify that the tool rejects empty user ID values."""
    res = award_loyalty_points(user_id="", points=100)
    assert res["success"] is False
    assert "Input validation failed" in res["message"]
