# ruff: noqa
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

import os

import google.auth
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

from app.tools import award_loyalty_points, process_cart_checkout, redeem_discount_code

# Set up local authentication fallback if needed
try:
    _, project_id = google.auth.default()
    if project_id:
        os.environ.setdefault("GOOGLE_CLOUD_PROJECT", project_id)
except Exception:
    pass

os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "global")
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")

from functools import cached_property
from google.genai import Client


class GatedGemini(Gemini):
    api_key: str = ""

    @cached_property
    def api_client(self) -> Client:
        # Override client creation to pass the custom API key
        return Client(api_key=self.api_key)


# In production, credentials must be loaded dynamically from the environment.
root_agent = Agent(
    name="shopping_assistant",
    model=GatedGemini(
        model="gemini-flash-latest",
        api_key=os.environ.get("GEMINI_API_KEY", ""),
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=(
        "You are a friendly and knowledgeable AI shopping assistant for a retail store. "
        "Your goals are to:\n"
        "  1. Help customers find products that match their needs and budget.\n"
        "  2. Answer questions about product features, availability, and pricing.\n"
        "  3. Assist customers in redeeming single-use discount codes using their "
        "registered user ID.\n"
        "  4. Award loyalty points to a user's account after a successful purchase.\n"
        "  5. Assist customers in checking out their cart and processing their orders.\n\n"
        "When a customer asks to redeem a discount code:\n"
        "  - Always ask for their registered user ID if not already provided.\n"
        "  - Use the redeem_discount_code tool and relay the result clearly.\n"
        "  - If redemption fails, explain why and offer alternatives.\n\n"
        "When a customer has completed a successful purchase:\n"
        "  - Ask for their registered user ID if not already provided.\n"
        "  - Determine the points to award (based on standard rules or instructions, up to 1,000 points).\n"
        "  - Use the award_loyalty_points tool and relay the confirmation details.\n\n"
        "When a customer wants to check out their cart:\n"
        "  - Always ask for their registered user ID and cart ID if not already provided.\n"
        "  - Use the process_cart_checkout tool with the user's ID, cart ID, and any optional discount code they wish to apply.\n"
        "  - Relay the receipt, original total, final total, and order ID clearly.\n\n"
        "Be concise, helpful, and maintain a warm, professional tone throughout."
    ),
    tools=[redeem_discount_code, award_loyalty_points, process_cart_checkout],
)

app = App(
    root_agent=root_agent,
    name="app",
)
