# Page Specification: System Overview Dashboard

## Objective
The primary landing page for the Superuser. It provides an immediate pulse-check on the health, financial performance, and growth of the entire Biashara platform.

## Key Features
* **Summary KPI Cards**: High-level aggregations.
* **Tenant Performance Leaderboard**: Top performing shops.
* **Growth Charts**: Monthly Recurring Revenue (MRR) and User Signups over time.

---

## 1. Summary KPI Cards
| Metric | Description | Endpoint Source |
| :--- | :--- | :--- |
| **Total Tenants** | Active & inactive shops | `/api/v1/platform-admin/overview/` |
| **Total Users** | Global user count | `/api/v1/platform-admin/overview/` |
| **Total Sales** | Platform-wide sales count | `/api/v1/platform-admin/overview/` |
| **Total Products** | Total catalog items | `/api/v1/platform-admin/overview/` |

### Data Structure (from `/api/v1/platform-admin/overview/`)
```json
{
  "role": "system_admin",
  "metrics": {
    "total_tenants": 12,
    "total_users": 45,
    "total_sales": 1200,
    "total_products": 350
  }
}
```

---

## 2. Advanced Analytics & Performance

### 2.1 Top Performing Tenants
* **Component**: Data Table or Ranked List Card.
* **Endpoint**: `/api/v1/reports/platform/top_tenants/` (GET)
* **Response Payload**:
```json
{
  "success": true,
  "data": [
    {
      "id": "uuid",
      "name": "Nike Official",
      "sales_volume": 15000.00,
      "order_count": 250
    }
  ]
}
```

### 2.2 Global Platform Health (Conceptual)
* **Endpoint**: `/api/v1/reports/platform/` (GET)
* **Usage**: Provides data for performance graphs (sales distribution, revenue timelines).

---

## UI/UX Recommendations
* **Rich Aesthetics**: Use vibrant color schemes for positive metrics (green/emerald for growth) and neutral/dark for structural data.
* **Interactivity**: Allow clicking a Tenant from the "Top Tenants" list to jump directly to the Tenant Management detail view.
