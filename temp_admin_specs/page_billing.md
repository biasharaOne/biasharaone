# Page Specification: Billing & Subscription Plans

## Objective
Control platform monetization. This allows creation of different subscription tiers and oversight of active/canceled recurring payments.

## Key Modules

### 1. Subscription Tiers (Plans CRUD)
* **API Endpoint**: `/api/v1/billing/system/plans/` (GET, POST, PUT, DELETE)
* **Response Payload (Single Plan)**:
```json
{
  "id": "uuid",
  "name": "Professional Tier",
  "slug": "pro-tier",
  "price_monthly": 49.99,
  "max_products": 500,
  "max_users": 10
}
```

### 2. Active Tenant Subscriptions
* **API Endpoint**: `/api/v1/billing/system/subscriptions/` (GET)
* **Custom Action**: Cancel Subscription
  * **Endpoint**: `/api/v1/billing/system/subscriptions/{id}/cancel/` (POST)

### Data Structure (Active Subscriptions)
```json
[
  {
    "id": "uuid",
    "tenant": {
      "id": "uuid",
      "name": "E-Shop Pro"
    },
    "plan": {
      "name": "Professional Tier"
    },
    "start_date": "2026-01-01",
    "status": "ACTIVE"
  }
]
```

---

## UI/UX Recommendations
* **Tier Cards**: A modern, visual grid displaying created plans (Price, Feature list).
* **Creation Modal**: Clean validation states for setting pricing limitations (e.g., product quotas).
