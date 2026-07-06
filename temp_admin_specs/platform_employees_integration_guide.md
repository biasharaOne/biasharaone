# 📢 Frontend Team: Platform Employee Management (Global Staff)

We have implemented a new feature that allows **System Administrators** to create and manage accounts for **Biashara One Platform Employees**. These users are unique because they are NOT linked to any specific tenant—they operate at the global platform level.

---

## 🚀 1. Endpoint: Create Platform Employee
**URL**: `POST /api/v1/platform-admin/users/employees/`
**Permission**: `System Admin` (Superuser) only.

### Request Payload:
```json
{
  "email": "employee@biashara.io",
  "name": "Jean Dupont",
  "role": "staff" 
}
```
*   **role**: Can be `"staff"` or `"admin"`. Both grant global platform access but with different internal permission levels.

### Successful Response (201 Created):
```json
{
  "id": "uuid-here",
  "email": "employee@biashara.io",
  "name": "Jean Dupont",
  "role": "STAFF",
  "status": "created_and_invited"
}
```

---

## 🛡️ 2. Security & Behavior
- **No Tenant**: These users have `tenant = null`. 
- **Platform Flag**: They have `is_platform_employee = true` on their profile.
- **Invitation Flow**: The backend automatically sends a **Welcome Email** with a secure link. The employee must click this link to set their password and activate their account.
- **Global Visibility**: These users will appear in the main `GET /api/v1/platform-admin/users/` list.

---

## 💡 3. Frontend Implementation Guidelines

### A. Team Management Section
In the **Platform Admin Dashboard**, we recommend adding a dedicated "Platform Team" tab or section within the User Management module to distinguish them from shop owners/customers.

### B. "Global" Badge
When displaying users in the global list, if a user has no tenant (or `is_platform_employee: true`), show a **"Biashara One Team"** or **"Global"** badge instead of a shop name. This helps admins quickly identify internal staff.

### C. Creation UX
When the System Admin clicks "Add Employee":
1.  Open a modal with fields for Email, Name, and Role.
2.  On success, show a toast: *"Success! Invitation email sent to Jean Dupont."*
3.  Refresh the user list.

### D. Blocking & Reset
All existing administrative actions (Block User, Reset Password, Revoke Sessions) work perfectly for platform employees as well.

---

## 🛠️ 4. Technical Integration Details (Crucial)

To resolve the **"Token Error"**, ensure your frontend implementation follows these exact specifications:

### 1. Endpoint Mapping
- **Action**: Use the standard `dj-rest-auth` password confirmation endpoint.
- **Backend URL**: `POST /api/v1/users/auth/password/reset/confirm/`

### 2. Expected Payload Schema
The backend expects a JSON body with the following exact keys:
```json
{
  "uid": "...",        // Base64 encoded UID (sent in the email link)
  "token": "...",      // Security token (sent in the email link)
  "password1": "...",  // The new password
  "password2": "..."   // Password confirmation
}
```
> [!NOTE]
> `dj-rest-auth` uses `password1` and `password2` by default. Do not use `new_password` or `new_password1`.

### 3. URL Pattern vs Body
- **Recommendation**: Send the `uid` and `token` **both** in the URL path (if you use path-based routing) and as primary fields in the JSON body. The backend primarily extracts them from the JSON body during the `POST` request.

### 4. Token Generator Logic
The backend uses the standard **`django.contrib.auth.tokens.default_token_generator`**. This is the same logic used for regular password resets. 

### 5. CSRF & Authentication
- **Authentication**: No `Authorization` header is required (the user is not yet logged in).
- **CSRF**: The endpoint is usually exempt from CSRF in a standard DRF setup, but it is best practice to include the `X-CSRFToken` header if you have it available from a previous `GET` (like `csrf/` endpoint).

---

## ✅ Implementation Checklist
- [ ] Use `POST /api/v1/users/auth/password/reset/confirm/`.
- [ ] Map email link `uid` -> payload `uid`.
- [ ] Map email link `token` -> payload `token`.
- [ ] Ensure field names are exactly `password1` and `password2`.

🚀 *Happy coding! Let us know if you need any adjustments to the payload.*
