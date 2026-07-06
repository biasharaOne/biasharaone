# 🛡️ Master Specification: Global User Management Dashboard

This document provides the frontend team with the complete technical overview of the Global User Management ecosystem. It covers every endpoint, security constraint, and data structure implemented to support platform-wide administrative operations.

---

## 🔐 1. Authentication & Access Control
- **Base Endpoint**: `/api/v1/platform-admin/`
- **Authentication**: `JWTCookieAuthentication` (Requires valid session cookies).
- **Global Permission**: All endpoints require the `IsSystemAdmin` capability.
- **Strict Superuser Restriction**: For sensitive destructive or policy actions (e.g., Role Migration), the backend enforces a `is_superuser` check. Even a platform admin will receive a `403 Forbidden` if they aren't the primary owner of the platform.

---

## 📊 2. Dashboard Intelligence & Metrics
**Endpoint**: `GET /users/stats/`

Used to populate the high-level summary cards at the top of the management dashboard.
- **`total_users`**: Total count of all user records in the system.
- **`active_today`**: Users who have logged in within the last 24 hours.
- **`pending_verification`**: Count of users who have not yet verified their email.
- **`staff_count`**: Total number of users with administrative roles (`STAFF`, `ADMIN`).

---

## 📋 3. Global User Listing & Filtering
**Endpoint**: `GET /users/`

A high-performance, paginated list of every user across the entire platform.
- **Optimized Loading**: The backend uses `select_related('tenant')` to ensure nested organization data is returned in a single query.
- **Default Ordering**: Most recently joined users appear first (`-date_joined`).

### Query Parameters:
| Parameter | Type | Description |
| :--- | :--- | :--- |
| `search` | String | Partial match on **Name** or **Email**. |
| `role` | Enum | One of: `OWNER`, `ADMIN`, `STAFF`, `CUSTOMER`. |
| `tenant_id` | UUID | Filter users belonging to a specific organization. |
| `is_active` | Boolean | `true` (Active) or `false` (Deactivated). |

### Data Object Structure:
```json
{
  "id": "dbe565c3-4248-4851-aaab-7c1c29a22772",
  "email": "owner@acme.com",
  "name": "John Doe",
  "role": "OWNER",
  "is_active": true,
  "is_verified": true,
  "must_change_password": false,
  "last_login": "2026-05-06T14:30:00Z",
  "date_joined": "2026-04-01T09:00:00Z",
  "tenant": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "Acme Corporation",
    "subdomain": "acme"
  }
}
```

---

## ⚡ 4. Standard Administrative Actions
These actions are the primary tools for day-to-day user management.

### A. Toggle Account Status
- **Endpoint**: `PATCH /users/{id}/toggle/`
- **Logic**: Inverts the `is_active` flag.
- **Safety**: An admin **cannot** deactivate their own account (returns `400 Bad Request`).

### B. Manual Email Verification
- **Endpoint**: `POST /users/{id}/verify/`
- **Logic**: Forces `is_verified: true` and synchronizes state with the internal `allauth` email tracker. Use this for support cases where users are stuck in the verification loop.

### C. Password Reset Trigger
- **Endpoint**: `POST /users/{id}/reset-password/`
- **Logic**: Triggers the system to send the standard, secure "Password Reset" email to the user.

---

## 🛡️ 5. Advanced Security & Support Handshake

### A. Direct User Impersonation
- **Endpoint**: `POST /users/{id}/impersonate/`
- **Response**: `{ "impersonation_url": "https://.../auth/impersonate?token=MAGIC_TOKEN" }`
- **Usage**: Allows the admin to instantly step into that specific user's environment. The token is one-time use and expires in 15 minutes.

### B. Global Session Revocation (The "Kill-Switch")
- **Endpoint**: `DELETE /users/{id}/sessions/`
- **Logic**: Instantly blacklists **all** active JWT refresh tokens issued to this user across all devices/browsers.
- **Effect**: The user will be kicked out and redirected to login on their next API interaction.

### C. Forced Password Policy
- **Endpoint**: `POST /users/{id}/force-password-change/`
- **Flag**: `must_change_password` (Boolean).
- **Frontend Action**: This flag is returned in the standard User Profile. If `true`, the frontend **MUST** redirect the user to `/auth/password/reset` and block access to the dashboard until the password is changed.

---

## 🔐 6. Restricted Administrative Controls
**Strictly Reserved for Superusers.**

### Role Migration
- **Endpoint**: `PATCH /users/{id}/role/`
- **Payload**: `{ "role": "ADMIN" }`
- **Security**: Returns `403 Forbidden` if called by a non-superuser admin.
- **Audit**: This action is heavily logged in the audit trail.

---

## 📑 7. Reporting & Forensic Intelligence

### A. High-Performance CSV Export
- **Endpoint**: `GET /users/export/`
- **Technology**: **Streaming Response**. 
- **Behavior**: Instead of waiting for a file to build, the server streams rows as they are read.
- **Filtering**: Supports the same query parameters as the List API (`role`, `tenant_id`, `search`, etc.).
- **Header**: `Content-Disposition: attachment; filename="biashara_users_export.csv"`

### B. Audit Log Integration
- **Deep-Link Pattern**: `GET /audit-logs/?user_id={uuid}`
- **Usage**: Navigate to the Audit Log page with this parameter to see every sensitive action taken by or against this specific user.

---

## 🛠️ Developer Implementation Notes
1. **Handling Exports**: For the `GET /users/export/`, do not use a standard `fetch` call if you want the "Save As" dialog. Instead, use a hidden `<a>` tag or `window.location.assign`.
2. **Impersonation Handshake**: After the POST call, redirect the admin to the returned URL. The standard handshake logic we built will handle the cookie exchange.
3. **Session Kill-Switch UX**: After calling the `DELETE /sessions/` endpoint, it is good practice to show a "Security successfully cleared" toast to the admin.
