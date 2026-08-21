# Phase 0: Task 0.2 — Dashboard Status Integrity

## 1. Problem
During the backend architectural review, several critical inconsistencies were identified in the reporting layer (`DashboardService`, `ExportService`, and associated tests):
1. **Invalid Sale Status Queries**: `DashboardService` and `ExportService` queried `Sale` objects using `status="COMPLETED"`, a legacy string choice that no longer exists in `Sale.SaleStatus`.
2. **Invalid Payment Status Queries**: `DashboardService.get_financial_intelligence` reconciled payments using `status="COMPLETED"`, whereas `Payment.PaymentStatus` uses `SUCCESS`.
3. **Invalid Inventory Aggregations**: `DashboardService.get_inventory_analytics` and `ExportService.generate_inventory_csv` queried `stock_quantity` and `low_stock_threshold` as direct attributes on `ProductVariant`, despite inventory having been refactored into the multi-warehouse `Stock` model (`apps.inventory`).
4. **Stale Test Factories**: `SaleFactory` defaulted to the obsolete `status = "COMPLETED"` string.

## 2. Root Cause
When the sales state machine was upgraded to `django-fsm` with explicit enum choices (`DRAFT`, `PENDING_PAYMENT`, `PARTIALLY_PAID`, `PAID`, `FULFILLED`, `CANCELLED`), and when inventory quantities were moved to `apps.inventory.models.Stock`, the reporting queries in `apps.reports` were not updated to match the new domain definitions.

## 3. Domain Semantics

| Model | Enum / Field | Allowed Choices | Reporting Role |
| :--- | :--- | :--- | :--- |
| `Sale` | `Sale.SaleStatus` | `DRAFT`, `PENDING_PAYMENT`, `PARTIALLY_PAID`, `PAID`, `FULFILLED`, `CANCELLED` | **Completed / Revenue**: `PAID`, `FULFILLED`<br>**Excluded from Revenue**: `CANCELLED`, `DRAFT`, `PENDING_PAYMENT` |
| `Payment` | `Payment.PaymentStatus` | `PENDING`, `SUCCESS`, `FAILED`, `REFUNDED` | **Pending Collections**: `PENDING`<br>**Successful Reconciliation**: `SUCCESS` |
| `Stock` | `quantity`, `low_stock_threshold` | Multi-warehouse inventory entries per `(warehouse, variant)` | **Inventory Valuation**: `Sum(stocks__quantity * variant__cost_price)` |

## 4. Fix Applied
1. **`DashboardService`**:
   - Replaced all `status="COMPLETED"` queries with typed `status__in=[Sale.SaleStatus.PAID, Sale.SaleStatus.FULFILLED]`.
   - Replaced payment status strings with `Payment.PaymentStatus.PENDING` and `Payment.PaymentStatus.SUCCESS`.
   - Updated `get_inventory_analytics` to aggregate variant stocks via `Stock` related managers (`stocks__quantity`, `stocks__low_stock_threshold`).
2. **`ExportService`**:
   - Replaced `status="COMPLETED"` in `generate_sales_log_csv` with `Sale.SaleStatus.PAID` and `Sale.SaleStatus.FULFILLED`.
   - Updated `generate_inventory_csv` to aggregate total stock from `v.stocks`.
3. **`SaleFactory`**:
   - Changed default status from `"COMPLETED"` to `Sale.SaleStatus.PAID`.
4. **`TestDashboardLogic`**:
   - Updated tests to use `Sale.SaleStatus.PAID`, `Sale.SaleStatus.FULFILLED`, `Sale.SaleStatus.CANCELLED`, and `Sale.SaleStatus.DRAFT`.
   - Added `test_dashboard_tenant_isolation` regression test ensuring cross-tenant sales do not leak into another tenant's metrics.

## 5. Verification & Test Evidence
- **Reports Tests**: All dashboard summary, financial intelligence, tenant isolation, and permissions tests pass cleanly (`6 passed, 1 deselected`).
- **Django System Check**: `manage.py check` passes with 0 errors.
- **Migration Check**: `makemigrations --check reports sales` reports `No changes detected in apps 'reports', 'sales'`.

## 6. Remaining Issues (Discovered for Subsequent Tasks)
- **`inventory_stock.low_stock_threshold` Migration**: In `apps/inventory/models/stock.py`, the field `low_stock_threshold` exists in the Python model but was never migrated to PostgreSQL table `inventory_stock`. This needs a migration in the inventory app (`makemigrations inventory`).
