# 🚀 Subscription Plans Management: Final Integration Guide

This guide provides the full technical specification for the newly implemented Subscription Plans module. It covers all CRUD operations, advanced filtering, and cross-module relationship management (Tenants & Users).

---

## 📡 1. Core Endpoints (Platform Admin)
**Namespace**: `/api/v1/platform-admin/plans/`

### A. List & Filter Plans
`GET /api/v1/platform-admin/plans/`

*   **Query Parameters**:
    *   `search`: (String) Search by `name` or `slug`.
    *   `is_active`: (Boolean) `true`, `false`, or `all`.
    *   `is_deleted`: (Boolean) 
        *   `false` (Default): Shows only live (non-archived) plans.
        *   `true`: Shows **only** archived plans.
        *   `all`: Shows **everything** (Total View).
*   **Filter Logic Matrix**:
    *   **All Active**: `is_active=true`
    *   **All Inactive**: `is_active=false` (Includes non-deleted inactive plans)
    *   **All Archived**: `is_deleted=true`
    *   **True Total View**: `is_deleted=all&is_active=all`
```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "uuid",
      "name": "Biashara Pro",
      "slug": "pro",
      "price_monthly": "49.99",
      "is_active": true,
      "is_deleted": false,
      "active_subscriptions_count": 24
    }
  ]
}
```

### B. Create Plan
`POST /api/v1/platform-admin/plans/`

*   **Payload Schema**:
```json
{
  "name": "Premium Tier",
  "slug": "premium",
  "description": "Enterprise-grade features",
  "price_monthly": 99.00,
  "price_yearly": 990.00,
  "currency": "USD",
  "is_active": true,
  "is_public": true,
  "trial_days": 30,
  "quotas": {
    "max_users": 50,
    "max_products": 10000
  },
  "features": {
    "pos_enabled": true,
    "custom_domain": true
  }
}
```

### C. Update Plan
`PATCH /api/v1/platform-admin/plans/{id}/`
*   **Business Rule**: If `active_subscriptions_count > 0`, the backend will block any change to the `slug`. All other fields remain editable.

### D. Archive (Soft Delete)
`DELETE /api/v1/platform-admin/plans/{id}/`
*   **Behavior**: Marks plan as `is_deleted: true` and `is_active: false`. It remains in the system for existing subscribers but is hidden from onboarding.

### E. Restore Plan
`POST /api/v1/platform-admin/plans/{id}/restore/`
*   **Behavior**: Reverses an archive action. Sets `is_deleted: false` and `is_active: true`.

---

## 👥 2. Cross-Module: Seeing Users & Tenants
To fulfill the requirement of "seeing users or tenants with that plan," use the following existing endpoints with the new filters:

### Find Tenants on a Plan
`GET /api/v1/platform-admin/tenants/?plan_id={plan_uuid}`
*   Returns all organizations currently subscribed to this specific plan.

### Find Users on a Plan
`GET /api/v1/platform-admin/users/?plan_id={plan_uuid}`
*   Returns all users belonging to organizations on this specific plan.

### Find Audit Logs for a Plan
`GET /api/v1/platform-admin/audit-logs/?plan_id={plan_uuid}`
*   Returns all forensic activity logs for organizations currently on this specific plan.

---

## 💡 Advice for Frontend Integration

1.  **Dynamic Quotas**: The `quotas` and `features` fields are flexible JSON. Use a dynamic key-value pair editor in the Admin UI so you don't have to update code when new quotas are added to the backend.
2.  **Safety First**: Always check `active_subscriptions_count` before allowing a user to edit the `slug`. While the backend enforces this, disabling the field in the UI provides a better UX.
3.  **Archived View**: Use a separate tab or a toggle (e.g., "Show Archived Plans") that sets `is_deleted=true` to allow admins to see and restore retired pricing tiers.
4.  **Forensic Transparency**: All changes made here are logged. You can view the history in the **Audit Logs** module by filtering with `Content Type: subscriptionplan`.

---

## ✅ Implementation Status
| Feature | Status | Endpoint |
| :--- | :--- | :--- |
| **Search** | Done | `GET /plans/?search=...` |
| **Active/Archived Filter** | Done | `GET /plans/?is_deleted=true` |
| **Restore Logic** | Done | `POST /plans/{id}/restore/` |
| **Slug Protection** | Done | Backend enforced during `PATCH` |
| **Subscriber Count** | Done | `active_subscriptions_count` field |
| **Plan-based User List** | Done | `GET /users/?plan_id=...` |
