# STRIDE Threat Modeling Assessment: Shopping Assistant Agent

This document details the security threat model for the `shopping-assistant` agent project based on the STRIDE methodology.

---

## 🔍 System Boundaries & Architecture
* **Frontend / Client**: Interacts with the FastAPI endpoints (`/invoke`, `/sessions`) exposed by `app/fast_api_app.py`.
* **Agent Engine**: `google-adk` running the `shopping_assistant` agent.
* **LLM Boundary**: Model calls are routed to Google Gemini (`gemini-flash-latest`) via the `google-genai` SDK.
* **Tools Boundary**: Custom function tools (`redeem_discount_code`) implemented in python.
* **Data Storage**: In-memory global dictionary `_DISCOUNT_CODES` tracking codes and their redemption status.

---

## 🛡️ STRIDE Threat Analysis

### 1. Spoofing (Identity Verification)
* **Threat**: A malicious actor can claim to be a different registered user ID to redeem codes on their behalf.
* **Assessment**: The agent asks the user for their `user_id` via natural language chat and passes it directly to `redeem_discount_code`. There is no verification of this identity.
* **Severity**: **HIGH**
* **Mitigation**: Retrieve the user's identity securely from the authenticated session context (e.g. JWT token or session cookies) instead of allowing the user/LLM to provide arbitrary strings.

### 2. Tampering (Data & State Integrity)
* **Threat**: Concurrent users can overwrite or tamper with the redemption state.
* **Assessment**: The state of discount code redemptions is held in a mutable, global in-memory python dictionary (`_DISCOUNT_CODES`). If User A redeems `WELCOME50`, the code is marked `redeemed: True` globally, blocking User B from redeeming it even if they haven't used it yet.
* **Severity**: **HIGH**
* **Mitigation**: Move the discount store to an external database (e.g. PostgreSQL or Cloud SQL) with row-level locks, tracking redemptions on a per-user basis (e.g. a `user_discounts` junction table).

### 3. Repudiation (Audit Trail)
* **Threat**: A user claims they never redeemed a discount, or an administrator cannot audit transactions.
* **Assessment**: Successful redemptions modify the in-memory state but do not write to a persistent, immutable log. Normal server logs (stdout) exist but can be deleted or rotated without secure preservation.
* **Severity**: **MEDIUM**
* **Mitigation**: Implement transaction logging to an append-only database table or a dedicated secure logging sink (like Cloud Logging or BigQuery) recording `timestamp`, `user_id`, `code`, and `discount_pct`.

### 4. Information Disclosure (Sensitive Data Leakage)
* **Threat**: Hardcoded API keys or system internals are exposed to users or code repositories.
* **Assessment**:
  1. `app/agent.py` contains a hardcoded simulated API key (`api_key="AIzaSyD-mock-key-value-12345"`). While mock, committing credentials is a violation of secure coding standards.
  2. If the API client or python code fails, raw exception traces could leak system structures or library versions back to the user via FastAPI error responses.
* **Severity**: **HIGH**
* **Mitigation**:
  * Remove the hardcoded key and rely on `GOOGLE_API_KEY` loaded via environment variables or Secret Manager.
  * Implement clean global exception handlers in `fast_api_app.py` to strip traceback info from HTTP 500 responses.

### 5. Denial of Service (System Exhaustion)
* **Threat**: An attacker floods the API with mock code redemption requests, leading to rate limit exhaustion on the Gemini API or high compute bills.
* **Assessment**: There are no rate limiters configured on the FastAPI app or on the LLM tool invocations.
* **Severity**: **MEDIUM**
* **Mitigation**: Implement rate-limiting middleware (like `slowapi` or Redis rate-limiting) at the FastAPI entry points.

### 6. Elevation of Privilege (Access Control)
* **Threat**: Unauthenticated users directly access sensitive tool actions.
* **Assessment**: The generated FastAPI endpoints (`/invoke`) do not enforce authentication. Anyone with network access can chat with the agent and trigger tool usage.
* **Severity**: **HIGH**
* **Mitigation**: Enforce authentication middleware (OAuth2 / OIDC / API Key auth) on the FastAPI routes before requests reach the agent runner.
