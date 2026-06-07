# 🛡️ Business Rule: Cascade to Free on Plan Deletion

This document explains the automated safety mechanism triggered when a Subscription Plan is deleted from the platform.

---

## 📋 Overview
To prevent tenants from being left without a valid subscription tier, the backend now enforces an **Atomic Migration** policy. When a plan is retired (soft-deleted), all active subscribers are automatically transitioned to the platform's baseline "Free" tier.

## ⚙️ Automated Workflow
1.  **Safety Check**: The plan with `slug="free"` is protected. It cannot be deleted. Any attempt to delete it will only result in its deactivation (`is_active=False`).
2.  **Plan Deactivation**: The deleted plan is immediately marked as `is_active=False` to prevent any new signups or assignments.
3.  **Atomic Migration**:
    *   The system identifies all Tenants/Organizations currently linked to the deleted plan.
    *   Within a single database transaction, their `Subscription` record is updated to point to the **Free Plan**.
    *   If a plan with `slug="free"` doesn't exist, the system creates a default one automatically.
4.  **Forensic Auditing**: A `SYSTEM` audit log is generated, recording the number of migrated tenants for administrative tracking.

---

## 💻 Frontend Integration Impact

### 1. UX Expectations
*   When an admin deletes a plan in the UI, they should be aware that all users on that plan will be **instantly downgraded**. 
*   **Recommendation**: Show a confirmation modal: *"Warning: This plan has {X} active subscribers. Deleting it will immediately migrate all of them to the Free Plan. Proceed?"*

### 2. State Sync
*   After a successful `DELETE` call, the frontend should refresh the **User List** and **Tenant List** views if they were open, as the `plan` field for those entities will have changed to "Free Plan".

### 3. Error Handling
*   No new error codes are introduced, as the migration is handled silently by the backend.

---

## ✅ Verified Logic
*   [x] Protects "Free" plan from hard/soft deletion.
*   [x] Batch updates all `Subscription` foreign keys.
*   [x] Triggers `is_active=False` on the deleted plan.
*   [x] Records forensic audit trail of the migration.
