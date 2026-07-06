# System Admin Sidebar Requirements

## Objective
The sidebar serves as the primary navigational backbone for the System Admin (Superuser) Interface. It must provide immediate, frictionless access to all administrative modules of the Biashara SaaS Platform.

## Design & UX Principles
* **Visual Hierarchy**: Clear separation between primary data views and system configuration.
* **State Persistence**: Collapsible/Expandable states preserved across sessions.
* **Active State**: Clear visual indicator for the currently active page.
* **Micro-interactions**: Subtle hover effects (e.g., background color shift, icon transition).
* **Responsiveness**: Collapses into a "hamburger" menu on mobile/tablet viewports.

---

## Sidebar Structure (Navigation Tree)

### 1. Dashboard (Primary)
* **Label**: Overview
* **Icon**: `LayoutDashboard` or `Gauge`
* **Route**: `/admin/dashboard`
* **Description**: High-level platform health metrics.

### 2. Operations (Section Header)

#### 2.1 Tenant Management
* **Label**: Tenants (Shops)
* **Icon**: `Store` or `Building`
* **Route**: `/admin/tenants`
* **Description**: View, filter, and manage all multi-tenant instances.

#### 2.2 User Management
* **Label**: Global Users
* **Icon**: `Users`
* **Route**: `/admin/users`
* **Description**: Cross-tenant user oversight and permission management.

### 3. Financials (Section Header)

#### 3.1 Plans & Pricing
* **Label**: Subscription Plans
* **Icon**: `CreditCard`
* **Route**: `/admin/billing/plans`
* **Description**: Create and manage SaaS pricing tiers.

#### 3.2 Subscriptions
* **Label**: Active Subscriptions
* **Icon**: `Receipt`
* **Route**: `/admin/billing/subscriptions`
* **Description**: Monitor platform-wide recurring revenue and billing status.

### 4. System & Security (Section Header)

#### 4.1 Platform Health
* **Label**: System Health
* **Icon**: `Activity`
* **Route**: `/admin/system/health`
* **Description**: Server, cache, and database statuses.

#### 4.2 Audit Logs
* **Label**: Security & Logs
* **Icon**: `ShieldCheck` or `History`
* **Route**: `/admin/system/logs`
* **Description**: Tracking superuser actions and failed authentications.

---

## Technical Integration Details

### Active Route Matching
The frontend should determine the active menu item based on the current URL prefix (e.g., if path starts with `/admin/tenants`, the Tenants item is highlighted).

### Badge/Notification Support
The sidebar should support dynamic badges for real-time alerts:
* **Example**: A red badge on "System Health" if a service is down.
* **Example**: A blue badge on "Subscriptions" for new signups today.
