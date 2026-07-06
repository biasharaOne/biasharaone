# Management Page: Tenants (Organizations)

## 1. Page Overview
The Tenants page is the central hub for the System Administrator to manage all organizations on the Biashara platform. It provides a birds-eye view of tenant health, subscription status, and resource usage.

---

## 2. Technical Data Specification

### Endpoint
`GET /api/v1/platform-admin/tenants/` (List & Search)
`POST /api/v1/platform-admin/tenants/` (Onboard New Organization)

| Parameter | Type | Description |
| :--- | :--- | :--- |
| `search` | `string` | Global search across `name`, `subdomain`, and `business_profile.email`. |
| `name` | `string` | Partial search by organization name. |
| `uuid` | `string` | Exact match search by organization ID. |
| `is_active` | `boolean` | Filter by active/inactive status. |
| `plan` | `string` | Filter by subscription plan slug (e.g., `premium`, `basic`). |
| `page` | `integer` | Pagination control. |

### Response Schema (Refined)
```json
{
  "count": 45,
  "next": "...",
  "results": [
    {
      "id": "uuid",
      "name": "Acme Store",
      "subdomain": "acme",
      "is_active": true,
      "base_currency": "USD",
      "current_exchange_rate": "2500.00",
      "storage_used_bytes": 104857600, 
      "subscription": {
        "plan_name": "Premium Plan",
        "status": "ACTIVE",
        "current_period_end": "2026-12-31T23:59:59Z"
      },
      "business_profile": {
        "email": "contact@acme.com",
        "phone": "+243 999 000 111",
        "logo": "https://..."
      },
      "created_at": "2026-01-15T10:00:00Z"
    }
  ]
}
```

---

## 3. Core Actions

### A. Toggle Activation
**Endpoint**: `PATCH /api/v1/platform-admin/tenants/{id}/toggle/`
*   Used to instantly suspend or reactivate an organization without deleting data.

### B. View Business Profile
*   Displays legal information (RCCM, NIF, Address) from the `TenantBusinessProfile`.
*   Essential for verifying the legitimacy of the store.

### C. Resource Monitoring
*   **Storage**: Show a progress bar indicating storage usage against the plan's limit.
*   **Users**: (Optional) Show count of active staff members.

---

## 4. UI/UX Recommendations

### Status Indicators
| Status | UI Component |
| :--- | :--- |
| **Active** | `Badge (Green)` |
| **Suspended** | `Badge (Orange)` - linked to `is_suspended` logic. |

---

## 7. Data Consistency & Stability (IMPORTANT)
To prevent frontend runtime errors (e.g., `TypeError: Cannot read properties of null`), the API guarantees that nested objects like `business_profile` and `subscription` will **never be null** in the JSON response.

### Guaranteed Fallbacks
*   **Business Profile**: If no profile exists for a tenant, the API returns an object with empty strings and `null` for the logo. You can safely access `tenant.business_profile.logo` without optional chaining.
*   **Subscription**: If no subscription is active, a default `null` is returned for the object (standard behavior for optional relationships), but the `business_profile` is always populated.

### Forensic Deep-Linking
The `Audit Logs` link in the action menu should use the `tenant_id` query parameter:
`/platform-admin/audit-logs/?tenant_id={uuid}`
*Verified: The backend fully supports this parameter for lifecycle forensics.*

## 4. Advanced Management Actions

### A. Impersonation (Support Mode)
Allows System Admins to securely access a tenant's dashboard to troubleshoot issues.
*   **Endpoint**: `POST /api/v1/platform-admin/tenants/{id}/impersonate/`
*   **Response**: Returns a temporary JWT token valid for the tenant's admin user.
*   **Security**: Each impersonation event is tracked in the Audit Log as a `SYSTEM` action with the target user's context.

### B. Soft Deletion
Decommissions a tenant without immediately wiping data (safety period).
*   **Endpoint**: `DELETE /api/v1/platform-admin/tenants/{id}/`
*   **Behavior**: Marks `is_deleted = true` and `deleted_at = now()`. The tenant will no longer be able to log in or process payments.
*   **Audit**: Recorded as a `DELETE` action.

### C. Activation Toggle
Used for temporary suspensions (e.g., unpaid bills).
*   **Endpoint**: `PATCH /api/v1/platform-admin/tenants/{id}/toggle/`
*   **UI Hint**: Show a "Suspend" button if active, and "Activate" if inactive.

---

## 5. UI/UX Recommendations

### Status Matrix
| Condition | Badge Color | Label |
| :--- | :--- | :--- |
| `is_active=True` | `Emerald` | Active |
| `is_active=False` | `Slate` | Suspended |
| `is_deleted=True` | `Rose` | Deleted |

### Action Menu
1.  **Impersonate**: (Icon: `ShieldCheck`) - Opens a new tab with the tenant dashboard.
2.  **View Audit Logs**: (Icon: `Activity`) - Deep link to `/platform-admin/audit-logs?tenant_id={id}`.
3.  **Toggle Status**: (Icon: `Power`) - Quick patch to `/toggle/`.
4.  **Delete**: (Icon: `Trash`) - Destructive action with confirmation modal.

---

## 6. Onboarding Workflow (New Organization)
When a System Admin or Staff member creates a new organization for a client:
*   **Endpoint**: `POST /api/v1/platform-admin/tenants/`
*   **Automatic Role**: The person whose email is provided in `admin_email` is automatically assigned the **`OWNER`** role for that tenant.
*   **Account State**: The account is created as `is_active: true`. **A welcome/verification email is automatically sent** to the owner, providing a secure link to verify their address and set their initial password.
*   **Subscription**: A subscription for the selected plan is initialized immediately, allowing access to platform features.

---

## 7. Security & Audit Policy
*   **Permissions**: Strictly enforced via `IsSystemAdmin`. 
*   **Audit Trail**: All lifecycle events (Created, Suspended, Impersonated, Deleted) must appear in the platform-wide audit log for forensic accountability.
