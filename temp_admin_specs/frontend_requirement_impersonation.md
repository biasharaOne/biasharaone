# Frontend Implementation Requirement: Secure Impersonation Handshake

To support cross-subdomain impersonation without security policy conflicts (CORS/SameSite), we have implemented a "Magic Token" handshake.

## 1. System Admin Side (Initiation)

When the "Impersonate" button is clicked in the System Admin Dashboard:

- **Endpoint**: `POST /api/v1/platform-admin/tenants/{id}/impersonate/`
- **Response**:
```json
{
  "impersonation_url": "{FRONTEND_URL}/auth/impersonate?token={uuid}",
  "expires_at": "2026-05-03T19:00:00Z",
  "target_user": {
    "email": "owner@tenant.com",
    "tenant_name": "Tenant Name"
  }
}
```
- **Action**: Open the `impersonation_url` in a **new tab**.

---

## 2. Tenant Workspace Side (Handshake)

Create a new page/route at `/[locale]/auth/impersonate` in the main application.

### A. Extract Token
On mount, extract the `token` from the URL search parameters:
`?token=b9310ebf448c4d12ab63467857fdfc45`

### B. Exchange Token
Immediately call the exchange endpoint:
- **Endpoint**: `POST /api/v1/users/auth/impersonate/exchange/` (This endpoint is PUBLIC)
- **Payload**:
```json
{
  "token": "{uuid_from_url}"
}
```

### C. Handle Response
- **Success (200 OK)**:
    - Store the returned `access` and `refresh` tokens in your local storage/cookies.
    - Redirect the user to the Tenant Dashboard (`/dashboard`).
- **Error (400/404)**:
    - Token is expired or invalid.
    - Show an error message: "Impersonation session expired. Please try again from the Admin Panel."

---

## 🔒 Security Constraints

1. **One-Time Use**: The token is invalidated immediately after a successful exchange. Refreshing the handshake page will fail.
2. **Short TTL**: The token expires in **2 minutes** if not exchanged.
3. **Audit Log**: The backend logs the System Admin's ID and the impersonation event for security forensics.

---

## 🚀 Onboarding Bypass (Support Mode)

For a better support experience, the backend now automatically identifies impersonated sessions.

- **Automated Routing**: Even if an owner has not finished their business profile, the backend will return `is_onboarded: true` in both the **Exchange Response** and the **User Details API** (`/auth/user/`) if the session is an impersonation.
- **Frontend Action**: You do not need to add special "if admin" checks in your routing logic. Simply use the `is_onboarded` flag returned by the API as usual. This ensures support staff land directly on the Dashboard to assist clients.

---

## Backend Endpoint Reference
- **Initiation**: `POST /api/v1/platform-admin/tenants/{tenant_id}/impersonate/` (Requires System Admin role)
- **Exchange**: `POST /api/v1/users/auth/impersonate/exchange/` (Public)
