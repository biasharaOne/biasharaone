# Page Specification: Global User Management

## Objective
A cross-tenant interface for auditing, modifying, or restricting user access across the platform.

## Key Features
* **Global User Audit**: Locate any user by email across all shops.
* **Role Insights**: Identify which users hold `System Admin`, `Tenant Admin`, or standard staff roles.

---

## 1. Global User Directory
* **API Endpoint**: `/api/v1/platform-admin/users/` (GET)
* **Query Parameters**:
  * `?role=admin/staff/superuser` (Filter by permission level)
  * `?is_active=true/false` (Filter active state)
  * `?search={string}` (Search by name or email address)

### Data Structure (Array of objects)
```json
{
  "count": 12,
  "next": "url",
  "previous": null,
  "results": [
    {
      "id": "user-uuid",
      "email": "admin@biashara.com",
      "name": "Jane Doe",
      "role": "admin",
      "is_active": true,
      "date_joined": "2026-04-20T12:00:00Z"
    }
  ]
}
```

---

## UI/UX Recommendations
* **Context Display**: Clearly show the *Tenant Subdomain* associated with the user, so the superuser knows which workspace the user belongs to.
* **Action Warnings**: Highlighting any actions affecting account access with high visual priority (e.g., password reset confirmations, role upgrades).
