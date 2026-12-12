# Phase 0: Task 0.1 — ProductVariant Database & Migration Integrity

## Overview
This document records the resolution of **Task 0.1** in Phase 0 (Backend Stabilization & Baseline).

## Problem & Root Cause
- **Context**: During an earlier architectural refactoring, the inventory quantity logic was moved from `ProductVariant` (`apps.products`) to `Stock` (`apps.inventory`).
- **The Issue**: While Python's `ProductVariant` model had `stock_quantity` and `low_stock_threshold` removed, the PostgreSQL database table `products_productvariant` still contained those columns as created by migration `0001_initial.py`. Because `stock_quantity` was defined as `NOT NULL`, any direct insert (`ProductVariant.objects.create`) failed with:
  ```text
  django.db.utils.IntegrityError: null value in column "stock_quantity" of relation "products_productvariant" violates not-null constraint
  ```
- In addition, test factories (`apps/products/tests/factories.py`) retained obsolete references to `stock_quantity`.

## Remediation Applied

### 1. Corrective Django Migration
Created migration `apps/products/migrations/0008_remove_productvariant_low_stock_threshold_and_more.py`:
```python
from django.db import migrations

class Migration(migrations.Migration):

    dependencies = [
        ('products', '0007_remove_attributevalue_attribute_and_more'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='productvariant',
            name='low_stock_threshold',
        ),
        migrations.RemoveField(
            model_name='productvariant',
            name='stock_quantity',
        ),
    ]
```

### 2. Test Factory Cleanup
Updated `ProductVariantFactory` in `apps/products/tests/factories.py` to remove `stock_quantity`.

### 3. Verification & Validation
- **Database Column Check**: Querying `information_schema.columns` for table `products_productvariant` confirms both `stock_quantity` and `low_stock_threshold` columns have been dropped.
- **Migration Graph**: `python manage.py makemigrations --check products` passes cleanly with `No changes detected in app 'products'`.
- **Creation Test**: Confirmed successful creation of `ProductVariant` instances against PostgreSQL.
- **Test Suite**: 100% pass rate on `apps/products/tests/` (7 tests passed).
