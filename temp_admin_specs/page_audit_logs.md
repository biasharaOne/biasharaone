# Page Specification: Security & Audit Logs (Refined)

## Objective
Provide a high-fidelity forensic trail of all activities within the Biashara One Platform. This page is the "Source of Truth" for System Administrators to investigate security breaches, data discrepancies, and tenant lifecycle events.

## 1. Audit Strategy: What we track
The platform captures every modification to any object inheriting from `BaseModel`. This includes:

### A. Tenant Lifecycle Events (Critical)
* **CREATE**: New tenant registration.
* **UPDATE**: Changes to subdomain, plan, or active status (Suspension/Activation).
* **DELETE**: Offboarding a tenant.

### B. Security & Access Events
* **LOGINS**: Successful and failed login attempts (requires `allauth` signal integration).
* **PERMISSIONS**: Changes to user roles (Owner -> Admin, etc.).
* **ACCOUNT_LOCKED**: When a user is throttled due to multiple failed attempts.

### C. Financial Integrity
* **PAYMENTS**: Recording, failing, or refunding transactions.
* **INVOICES**: Modifications to billing records.

### D. System Integrity
* **COLLECT_METRICS**: Automated background tasks (System-level logs).
* **CACHE_FLUSH**: Manual or automated cache clear actions.

---

## 2. API Integration: `/api/v1/platform-admin/audit-logs/`

### Query Parameters (Advanced Filtering)
| Parameter | Description | Example |
| :--- | :--- | :--- |
| `action` | Filter by CRUD action | `?action=UPDATE` |
| `category` | High-level grouping | `?category=security,finance,inventory` |
| `tenant_id` | View logs for a specific shop | `?tenant_id=uuid` |
| `user_id` | Trace actions of a specific operator | `?user_id=uuid` |
| `date_from` / `date_to` | Temporal range | `?date_from=2026-01-01` |
| `object_type` | Filter by entity type | `?object_type=product` |

### Response Schema (Refined)
```json
{
  "count": 1250,
  "next": "...",
  "results": [
    {
      "id": "uuid",
      "timestamp": "2026-05-01T14:20:00Z",
      "severity": "CRITICAL",
      "actor": {
        "id": "uuid",
        "email": "admin@biashara.com",
        "ip": "45.12.1.99"
      },
      "target": {
        "type": "tenant",
        "id": "uuid",
        "name": "Acme Store",
        "display_name": "Tenant: Acme Store"
      },
      "action": "UPDATE",
      "change_set": {
        "is_active": [true, false],
        "suspension_reason": [null, "Terms of Service Violation"]
      },
      "context": {
        "user_agent": "Mozilla/5.0...",
        "request_id": "req_123"
      }
    }
  ]
}
```

---

## 3. UI/UX Components

### A. The "Diff" Visualizer
Instead of a raw JSON blob, use a "Before/After" side-by-side comparison.
* **Green** for additions.
* **Red** for removals.
* **Gray** for unchanged context.

### B. "Investigate" Shortcut
Next to each log entry involving a user, add a "View Profile" button to quickly navigate to that user's management page.

### C. Live Security Stream
Optional "Live View" mode that polls for new entries in real-time, useful for monitoring during maintenance windows or migrations.

---

## 4. Sensitive Data Masking (Backend Requirement)
The auditing engine **MUST NOT** store:
* Raw passwords or password hashes.
* API Keys or Private Secret Tokens.
* Credit card numbers (PCI compliance).
* Personal Identity Documents (if any).

*Note: These fields are automatically masked with `[REDACTED]` in the `change_set` before saving to DB.*

---

## 5. Nullability & Defensive Integration (IMPORTANT)
To ensure frontend stability, the API guarantees that `actor` and `target` will **never be null** in the JSON response, even if the underlying data is missing.

### A. Actor Fallbacks
When an action is performed by the system (e.g., automated cleanup, metric collection), the `actor` object returns:
```json
"actor": {
  "id": "system",
  "email": "system@biashara.io",
  "name": "Automated System"
}
```

### B. Target Fallbacks
If the target object has been hard-deleted or the event is platform-wide (e.g., Cache Clear), the `target` object returns:
```json
"target": {
  "type": "system",
  "id": "global",
  "name": "Global Platform",
  "display_name": "Global System Event"
}
```

> [!TIP]
> Frontend developers can safely access `log.actor.email` and `log.target.display_name` without optional chaining, though using it is still recommended as a best practice.

---

## 6. Frontend Implementation Guide (Q&A)

### How do I implement the Date Range?
The backend expects the `date_from` and `date_to` parameters in `YYYY-MM-DD` format.
*   **Parameter Names**: `date_from` and `date_to`.
*   **Inclusivity**: The range is **inclusive**. If you select `2026-05-01` to `2026-05-01`, you will see all logs generated throughout that entire day.
*   **Implementation Example**:
    ```typescript
    const params = new URLSearchParams({
      date_from: "2026-05-01",
      date_to: "2026-05-05",
      page: "1"
    });
    ```

### Is Authorization correctly implemented?
Yes. The endpoint is secured with a strict **System Administrator Only** policy:
1.  **Authentication**: Requires a valid JWT (usually sent via cookies if using `withCredentials: true`).
2.  **Permission**: The backend uses the `IsSystemAdmin` class. It explicitly checks if the `user.is_superuser` flag is true.
3.  **Security**: If a regular Tenant Admin or Staff member attempts to access this URL, they will receive a `403 Forbidden` response.

---

## 7. Troubleshooting & Verification

### Why am I seeing `count: 0`?
If you receive a `200 OK` but `count: 0`, your authorization is correct, but your filters are likely excluding all available data.

**Current Database Snapshot (as of 2026-05-01):**
*   **Legacy Logs**: There are ~60 logs dated **2026-04-27**. 
    *   *To see these, set `date_from=2026-04-01&date_to=2026-04-30`.*
*   **New Logs**: I have just generated a **Test Log** dated **2026-05-01**.
    *   *To see this, set `date_from=2026-05-01&date_to=2026-05-01`.*

### Verify your Request
Ensure your browser is sending the parameters exactly as:
`GET /api/v1/platform-admin/audit-logs/?date_from=2026-05-01&date_to=2026-05-01`



