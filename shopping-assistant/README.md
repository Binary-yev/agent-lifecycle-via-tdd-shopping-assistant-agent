# Retail Shopping Assistant Agent

[![CI](https://github.com/Binary-yev/agent-lifecycle-via-tdd-shopping-assistant-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/Binary-yev/agent-lifecycle-via-tdd-shopping-assistant-agent/actions/workflows/ci.yml)

An intelligent, secure AI shopping assistant built with the Google Agent Development Kit (ADK 2.0) and Python. This project demonstrates a secure-by-default architecture integrating threat modeling, local gating hooks, strict parameter validation, and comprehensive security testing.

---

## 🏗️ Project Architecture & Flows

The assistant operates as a ReAct (Reasoning and Action) agent, combining LLM orchestration with secure, isolated tools for business logic.

```mermaid
graph TD
    User([User Chat]) -->|FastAPI /invoke| App[ADK App Container]
    App -->|Prompt Context| Agent[Shopping Assistant LlmAgent]
    Agent -->|Gemini API| Gemini[Google Gemini Flash]
    Agent -->|Tool Invocations| Tools[Secure Python Tools]
    Tools -->|_DISCOUNT_CODES| Discount[Discount Redemption Tool]
    Tools -->|_LOYALTY_STORE| Loyalty[Loyalty Points Tool]
    Tools -->|_CART_STORE| Checkout[Cart Checkout Tool]
```

### 1. The Interaction Flows
* **Shopping & Products**: The agent acts as a friendly retail guide, helping users find products and pricing.
* **Discount Code Redemption (`redeem_discount_code`)**: Intercepts discount code claims (like `WELCOME50` or `SUMMER20`) to apply single-use percentage price reductions.
* **Loyalty Points Awarding (`award_loyalty_points`)**: Programmatically awards loyalty points to a user account after a successful transaction (capped at 1,000 points).
* **Cart Checkout (`process_cart_checkout`)**: Calculates cart totals, validates user ownership of the cart, checks for double checkouts, applies coupon codes, and outputs an order receipt.

---

## 🔒 Security Architectures & Guardrails

We enforce several layers of security gating and validation:

### 1. Local Gating Hooks & Pre-Tool Hooks
* **Git Pre-Commit Hooks**: Configured in [`.pre-commit-config.yaml`](file:///.pre-commit-config.yaml) to run:
  - Trailing whitespace removal.
  - End-of-file newline enforcement.
  - Local **Semgrep Security Scan** using custom rules in [`.semgrep/rules.yaml`](file:///.semgrep/rules.yaml) that block committed credentials (regex matching Google API key formats). A platform-aware wrapper automatically skips the scan on Windows hosts to avoid Unix library dependency issues while remaining fully active on Linux/macOS and CI/CD runners.
* **Pre-Tool Hooks**: Configured in [`.agents/hooks.json`](file:///.agents/hooks.json) to intercept any shell commands (`run_command`) and validate them using [`.agents/scripts/validate_tool_call.py`](file:///.agents/scripts/validate_tool_call.py) before execution, blocking destructive shell patterns like `rm -rf`.

### 2. STRIDE Threat Model
A formal threat modeling assessment is maintained in [`threat_model.md`](file:///threat_model.md) analyzing:
* **Spoofing**: Verified via mandatory user ID checks in all tool calls.
* **Tampering**: Blocked by applying strict Pydantic checks and state locking.
* **Repudiation**: Addressed via append-only audit trail logging patterns.
* **Information Disclosure**: Addressed by dynamic environment credential loading rather than hardcoded variables.
* **Denial of Service**: Controlled via parameter validation and endpoint thresholds.
* **Elevation of Privilege**: Handled by strict ownership assertions checking that `cart.user_id` matches the session `user_id`.

### 3. TDD Planning Gate
Defined in [`.agents/CONTEXT.md`](file:///.agents/CONTEXT.md), our development rules require every new feature to go through a TDD plan phase. This plan must include a dedicated **Security Boundaries & Assertions** section mapping potential feature abuse vectors before a single line of code is written.

### 4. Isolated Outcome-Based Security Tests
* **Unit Tests**: Located in [`tests/unit/`](file:///tests/unit/) verifying individual tool logic, input constraints, and state progression.
* **Security & Guardrail Tests**: Located in [`tests/test_agent.py`](file:///tests/test_agent.py), verifying that:
  - Tools are registered securely on the agent.
  - System instructions correctly enforce security constraints.
  - Discount tool accurately flags double redemption, empty user contexts, and invalid codes.

---

## 🚀 Get Started

### Prerequisites
* **uv**: Python package manager - [Install uv](https://docs.astral.sh/uv/getting-started/installation/)
* **agents-cli**: Agents toolchain - Install with `uv tool install google-agents-cli`

### Installation & Test Run
1. Sync environment and dependencies:
   ```bash
   agents-cli install
   ```
2. Activate git hooks:
   ```bash
   uv run pre-commit install
   ```
3. Run the automated test suite:
   ```bash
   uv run pytest
   ```
4. Verify project formatting and styling:
   ```bash
   agents-cli lint
   ```
