# ProductVariant & Inventory Architecture: Relationships and Static Type Checking

## Overview

In the Biashara multi-tenant platform architecture:
- **`Product`** (`apps/products/models/product.py`) represents the high-level product blueprint (e.g. "Cotton T-Shirt").
- **`ProductVariant`** (`apps/products/models/variant.py`) represents the sellable SKU-level item holding specific pricing, barcode, dimensions, and attributes (e.g. "Red / XL").
- **`Stock`** (`apps/inventory/models/stock.py`) represents real-time multi-warehouse inventory quantities for a given `ProductVariant`.

---

## Domain Models & Relationship Architecture

### 1. `ProductVariant` <-> `Stock` Foreign Key
In `apps/inventory/models/stock.py`, `Stock` defines a foreign key pointing to `ProductVariant`:
```python
class Stock(SoftDeleteModel):
    variant = models.ForeignKey(
        "products.ProductVariant",
        on_delete=models.CASCADE,
        related_name="stocks",
        verbose_name=_("Product Variant"),
    )
    quantity = models.DecimalField(...)
    low_stock_threshold = models.IntegerField(...)
    ...
```

The relationship is **One-to-Many** from `ProductVariant` to `Stock` with `related_name="stocks"`.

### 2. Reverse Relation Injection in Django ORM
At runtime, Django's model registry inspects foreign keys across all installed apps and dynamically creates reverse managers:
- `variant.stocks` is dynamically attached to `ProductVariant` instances as a `RelatedManager[Stock]`.
- Calling `variant.stocks.all()`, `variant.stocks.filter(...)`, or `variant.stocks.aggregate(...)` queries the `inventory_stock` table filtering on `variant_id`.

---

## Static Type Analysis & The Root Cause of Missing Attribute Warnings

### The Problem
Static type analyzers (such as Pyright, Pylance, Pyrefly, and Mypy) evaluate classes statically based on their module AST and definitions:
1. `ProductVariant` is defined in `apps/products/models/variant.py`.
2. `Stock` is defined in another app (`apps/inventory/models/stock.py`).
3. Because the forward foreign key is declared in `Stock`, the static analyzer examining `ProductVariant` has no static record of `variant.stocks`.
4. When serializers (e.g., `ProductVariantSerializer.get_total_stock(self, obj: ProductVariant)`) or signals (`apps/inventory/signals.py`) access `obj.stocks`, the type checker emits:
   > `Object of class ProductVariant has no attribute stocks`

### Architectural Fix
Rather than using `# type: ignore` or ad-hoc workarounds, we use Python's standard `typing.TYPE_CHECKING` block to declare explicit reverse relation manager types on `ProductVariant`:

```python
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import uuid
    from django.db.models.manager import Manager
    from apps.inventory.models.adjustment import StockAdjustmentItem
    from apps.inventory.models.movement import StockMovement
    from apps.inventory.models.stock import Stock
    from apps.products.models.image import ProductImage
    from apps.sales.models.sale_item import SaleItem


class ProductVariant(SoftDeleteModel):
    ...
    if TYPE_CHECKING:
        product_id: uuid.UUID
        stocks: Manager[Stock]
        images: Manager[ProductImage]
        movements: Manager[StockMovement]
        adjustment_items: Manager[StockAdjustmentItem]
        sale_items: Manager[SaleItem]
```

### Benefits
1. **Zero Runtime Overhead**: `TYPE_CHECKING` evaluates to `False` at runtime; no additional memory, execution overhead, or monkey-patching occurs.
2. **Circular Import Protection**: Cross-app models (`Stock`, `ProductImage`, `SaleItem`) are never imported at runtime, completely avoiding circular import issues.
3. **Full IDE & Type Checker Support**: Pyright/Pylance/Mypy can accurately resolve querysets, method signatures, aggregate methods, and field types.
4. **No Schema / Migration Drift**: The database schema and Django ORM relationships remain 100% untouched.

---

## Reverse Relations Reference Table

| Model | Target Model | `related_name` | Type Hint on Source Model |
|---|---|---|---|
| `Product` | `ProductVariant` | `variants` | `variants: Manager[ProductVariant]` |
| `Product` | `ProductImage` | `images` | `images: Manager[ProductImage]` |
| `ProductVariant` | `Stock` | `stocks` | `stocks: Manager[Stock]` |
| `ProductVariant` | `ProductImage` | `images` | `images: Manager[ProductImage]` |
| `ProductVariant` | `StockMovement` | `movements` | `movements: Manager[StockMovement]` |
| `ProductVariant` | `StockAdjustmentItem`| `adjustment_items` | `adjustment_items: Manager[StockAdjustmentItem]` |
| `ProductVariant` | `SaleItem` | `sale_items` | `sale_items: Manager[SaleItem]` |
