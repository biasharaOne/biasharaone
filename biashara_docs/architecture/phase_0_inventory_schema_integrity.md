# Phase 0: Task 0.3 — Inventory Schema Integrity

## 1. Problem
During the execution of Task 0.2, running tests that create or query `Stock` instances resulted in:
```text
django.db.utils.ProgrammingError: column inventory_stock.low_stock_threshold does not exist
```
The Django model `Stock` defined `low_stock_threshold = models.IntegerField(default=5)`, but the PostgreSQL database table `inventory_stock` was missing the column. Furthermore, `apps/inventory/signals.py` contained a stale reference attempting to read `variant.low_stock_threshold` instead of `instance.low_stock_threshold`.

## 2. Investigation & Root Cause
- **Model State**: In `apps/inventory/models/stock.py`, `low_stock_threshold` was defined with a default value of 5.
- **Migration State**: Migration history in `apps/inventory/migrations/` stopped at `0005_stock_allocated_quantity_allocation.py`.
- **Database State**: Inspection of `information_schema.columns` for table `inventory_stock` confirmed `low_stock_threshold` did not exist.
- **Classification**: **CASE B — Model changed but migration was never created**. When inventory quantity logic was refactored into `Stock`, the field was added in Python but `makemigrations inventory` was omitted.

## 3. Changes Made

1. **Migration Creation & Application**:
   - Created [apps/inventory/migrations/0006_stock_low_stock_threshold.py](file:///home/bonheur/boutika_platform/biasharaone/apps/inventory/migrations/0006_stock_low_stock_threshold.py).
   - Applied migration to PostgreSQL via `manage.py migrate inventory`.

2. **Signal Reference Correction**:
   - Updated [apps/inventory/signals.py](file:///home/bonheur/boutika_platform/biasharaone/apps/inventory/signals.py) to read `instance.low_stock_threshold` in `check_low_stock` signal receiver.

3. **Regression Tests**:
   - Added `test_stock_low_stock_threshold_and_signal` in [apps/inventory/tests/test_inventory_logic.py](file:///home/bonheur/boutika_platform/biasharaone/apps/inventory/tests/test_inventory_logic.py).

## 4. Data Safety
- **Column Properties**: `integer NOT NULL DEFAULT 5`.
- **Existing Rows**: All existing records in `inventory_stock` automatically received the default threshold of `5`. No data loss or table locks occurred.

## 5. Verification & Test Evidence
- **PostgreSQL Direct Inspection**: Querying `information_schema.columns` confirmed `low_stock_threshold` is present as `integer NOT NULL`.
- **Inventory Tests**: 5/5 tests passed (100%).
- **Sales Tests**: 4/4 tests passed (100%).
- **Reports Tests**: 7/7 tests passed (100%).
- **System Checks**: `manage.py check` returned 0 errors.
- **Migration Graph**: `makemigrations --check inventory` returned no unmigrated changes.

## 6. Remaining Issues
- `apps/users` contains an unmigrated choice alteration on `User.role` (`0011_alter_user_role.py`), scheduled for subsequent baseline cleanup.
