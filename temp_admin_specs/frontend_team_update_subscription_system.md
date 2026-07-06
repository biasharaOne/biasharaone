# 📢 Frontend Team: Subscription System Updates (V2)

The Subscription Management backend has been upgraded with advanced analytics, security, and financial logic. Please implement the following changes in the next sprint.

---

## 🚀 1. New: High-Level Analytics Dashboard
**Endpoint**: `GET /api/v1/platform-admin/subscriptions/stats/`
*   **Action**: Use this to populate the top-level KPI cards (Total Active, MRR, Distribution Chart).
*   **Benefit**: Replaces all frontend-side aggregation logic. This is the new "Source of Truth" for KPIs.

## 🔍 2. New: Global Search
**Endpoint**: `GET /api/v1/platform-admin/subscriptions/`
*   **Action**: Add a search bar that sends the `search=` query parameter.
*   **Capability**: You can now search for subscriptions by **Tenant Name** or **Plan Name**.

## 🛡️ 3. Security: Duplicate Transaction Protection
**Endpoint**: `POST /subscriptions/{id}/validate/`
*   **Action**: Handle `409 Conflict` errors.
*   **Logic**: If the user tries to save a payment with a Transaction ID (reference) that already exists, the backend will block it to prevent double-entry. Please show a clear error message: *"This Transaction ID has already been recorded."*

## 💳 4. Logic: Payment Stacking
**Endpoint**: `POST /subscriptions/{id}/validate/`
*   **Logic**: The backend now supports "Consecutive Month" payments. If a tenant is already active, validating a new payment will **stack** the time (adding 30 days to the existing expiry date) instead of starting from today.
*   **UX Note**: You can check the `is_stacking: true` flag in the response to show a success toast like *"Bonus month successfully added!"*

## 🚫 5. Administrative Blocking
**Endpoint**: `POST /subscriptions/{id}/toggle-block/`
*   **Action**: Implement the "Block/Unblock" button in the subscription details.
*   **Effect**: When `is_blocked: true`, the tenant is completely suspended.

---

### 📖 References
Please refer to the updated **[Subscriptions Integration Guide](file:///home/bonheur/biashara_platform/biashara_backend/temp_admin_specs/subscriptions_integration_guide.md)** for full payload examples.
