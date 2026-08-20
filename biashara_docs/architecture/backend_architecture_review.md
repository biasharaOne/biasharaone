# Biashara One — Backend Architecture Review & Phased Roadmap

See the full, comprehensive architectural review and technical audit document at [BACKEND_ARCHITECTURE_REVIEW.md](file:///home/bonheur/boutika_platform/biasharaone/BACKEND_ARCHITECTURE_REVIEW.md).

## Key Architecture Highlights
- **Architecture Paradigm**: Modular Monolith with Django 6.0, Django REST Framework, PostgreSQL 16, Redis 7, Celery, and Channels.
- **Multi-Tenancy**: Shared database, shared schema with row-level tenant scoping (`TenantModel`, `TenantManager`, `TenantMiddleware`).
- **Inventory Engine**: Hybrid snapshot (`Stock` with `select_for_update()`) + immutable audit trail (`StockMovement`).
- **POS & Sales**: Atomic transaction boundary (`SaleService.process_sale`) orchestrating sales, multi-currency conversion, line items, stock deduction, and customer debt ledger.
- **Stabilization Roadmap**: Phased plan starting with Phase 0 (Migration & enum stabilization) through Phase 8 (Enterprise & AI forecasting).
