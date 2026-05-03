# System Admin Navbar Requirements

## Objective
The Top Navigation Bar (Navbar) provides global actions and persistent context for the logged-in superuser. It must be accessible from every page without taking up excessive vertical space.

## Key Components

### 1. Global Search Command Palette
* **Visual**: A search input labeled "Search platform (Ctrl+K)".
* **Functionality**:
  * Triggers a modal/command palette (e.g., Command+K).
  * Allows quick jumping to a Tenant, User, or Plan.
* **Suggested API Endpoint**:
  * **Endpoint**: `/api/v1/platform-admin/search/?query={search_term}` (Requires Implementation)
  * **Alternative**: Use existing endpoints `/api/v1/platform-admin/tenants/?search=` and `/api/v1/platform-admin/users/?search=` in parallel.

### 2. Global Notifications Center
* **Visual**: Bell icon with a dynamic badge indicating unread notifications.
* **Functionality**:
  * Click opens a dropdown/panel showing recent system alerts (e.g., "Tenant 'X' subscription failed", "New support ticket").
* **API Endpoints**:
  * **Fetch Notifications**: `/api/v1/notifications/notifications/`
  * **Mark as Read**: `/api/v1/notifications/notifications/{id}/read/`

### 3. Superuser Profile Dropdown
* **Visual**: User avatar (initials or profile picture) with email.
* **Dropdown Items**:
  * **Profile Settings**: View/Edit personal admin details (`/admin/profile`).
  * **System Diagnostics**: Quick link to health status.
  * **Logout Action**: Clears auth tokens and redirects to login.
* **API Endpoints**:
  * **User Data**: `/api/v1/users/me/`
  * **Logout**: `/api/v1/users/auth/logout/` (POST)

### 4. Breadcrumbs
* **Visual**: Dynamic text path (e.g., `Platform / Tenants / [Tenant Name]`).
* **Functionality**: Helps with deep navigation hierarchy.

---

## Technical Considerations
* **Role Verification**: Ensure the Navbar explicitly checks `is_superuser == true`. If not, redirect immediately to the Tenant Admin interface.
* **Sticky Positioning**: Must use `sticky top-0` and `backdrop-blur` for a modern, high-end aesthetic.
