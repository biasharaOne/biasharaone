# 💳 Subscriptions & Upgrade Workflow: Integration Guide

This guide details the endpoints for managing tenant subscriptions, handling manual payment validations, and processing upgrade requests.

> [!IMPORTANT]
> **Note for Frontend Team**: The "Request Upgrade" flow is now fully supported. If a tenant registers and needs a plan, they can submit an upgrade request via `/api/v1/tenants/subscription/upgrade/`. Alternatively, a System Admin can manually assign any plan directly from the Django Admin or via the `/validate/` endpoint.

---

## 📡 1. Platform Admin Endpoints (System Admin)
**Namespace**: `/api/v1/platform-admin/subscriptions/`

### A. Subscription Dashboard Stats
`GET /api/v1/platform-admin/subscriptions/stats/`
*   **Purpose**: Returns top-level KPIs (MRR, Subscriber counts, Plan distribution).
*   **Response Schema**:
```json
{
  "active_subscribers_total": 1240,
  "pending_upgrade_requests_total": 12,
  "past_due_subscriptions_total": 45,
  "monthly_recurring_revenue": 4200.50,
  "total_revenue_actual": 15000.75,
  "revenue_currency": "USD",
  "plan_distribution": [
    { "plan_id": "...", "plan_name": "Basic", "count": 300 },
    { "plan_id": "...", "plan_name": "Premium", "count": 140 }
  ]
}
```

### B. List All Subscriptions
`GET /api/v1/platform-admin/subscriptions/`
*   **Query Parameters**:
    *   `search`: (String) Search by **Tenant Name** or **Plan Name**.
    *   `status`: (String) `ACTIVE`, `TRIALING`, `PAST_DUE`, `SUSPENDED`.
    *   `plan`: (String) Plan slug (e.g., `pro`).
*   **Key Fields**: `is_blocked`, `current_period_end`.

### C. Manual Validation & Payment
`POST /api/v1/platform-admin/subscriptions/{uuid}/validate/`
*   **Purpose**: Manually activate a plan and record a payment.
*   **Security (Idempotency)**: If the `reference` already exists, the API returns `409 Conflict`.
*   **Payment Stacking**: If the tenant has an active subscription, the new payment **stacks** (extends the expiry date from the existing one).
*   **Response**:
```json
{
  "message": "Subscription validated successfully (Consecutive month added).",
  "new_expiry": "2026-07-10T...",
  "is_stacking": true
}
```

### C. Toggle Administrative Block
`POST /api/v1/platform-admin/subscriptions/{uuid}/toggle-block/`
*   **Purpose**: Suspend or reactivate tenant access.
*   **Response**: `{"is_blocked": true/false}`
*   **Payload**:
```json
{
  "amount": 49.99,
  "method": "BANK_TRANSFER", // BANK_TRANSFER, CASH, MOBILE_MONEY, OTHER
  "days": 30, // Extension period
  "reference": "TXN-12345",
  "notes": "Verified via bank slip"
}
```

### C. Manage Upgrade Requests
`GET /api/v1/platform-admin/subscriptions/requests/`
*   List all pending and historical plan upgrade requests.

`POST /api/v1/platform-admin/subscriptions/requests/{uuid}/action/`
*   **Payload**:
```json
{
  "action": "APPROVE", // or REJECT
  "notes": "Payment received."
}
```

### D. Payment History
`GET /api/v1/platform-admin/subscriptions/{subscription_uuid}/payments/`
*   Returns historical records of all payments made for this subscription.

---

## 🏢 2. Tenant Endpoints (Business Owner)
**Namespace**: `/api/v1/tenants/subscription/`

### A. View Current Plan
`GET /api/v1/tenants/subscription/current/`
*   Returns the tenant's active plan, status, and expiry date.

### B. Submit Upgrade Request
`POST /api/v1/tenants/subscription/upgrade/`
*   **Payload**:
```json
{
  "plan": "plan-uuid-here"
}
```

---

## 💡 Integration Logic
1.  **Blocking**: If a subscription's `is_blocked` field is `true`, the frontend should show a "Account Suspended" overlay for all tenant users.
2.  **Immediate Access**: Upon `APPROVE` action by an admin, the backend immediately updates the tenant's plan. All users of that tenant will see updated quotas (e.g. product limits) on their next request.
3.  **Audit Logs**: Use the `AuditLog` module to view the history of plan changes for any tenant.
