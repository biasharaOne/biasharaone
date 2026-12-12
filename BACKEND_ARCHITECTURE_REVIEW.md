# Biashara One — Comprehensive Backend Architecture Review, Technical Audit & Phased Development Roadmap

> **Author**: Senior Backend Engineer, Software Architect & Technical Product Lead  
> **Date**: August 2026  
> **Target Version**: Biashara One Core v1.0 -> v2.0  
> **Repository**: `biasharaone` / `boutika_platform`

---

## Table of Contents
1. [Executive Summary](#1-executive-summary)
2. [Business Context & Product Vision](#2-business-context--product-vision)
3. [Current Architecture Overview](#3-current-architecture-overview)
4. [Backend Structure & Module Organization](#4-backend-structure--module-organization)
5. [Domain Model Assessment & Entity Deep-Dive](#5-domain-model-assessment--entity-deep-dive)
6. [Database Schema & Migration Integrity Assessment](#6-database-schema--migration-integrity-assessment)
7. [API Design, Contract & Serializer Assessment](#7-api-design-contract--serializer-assessment)
8. [Authentication, Multi-Tenancy & Authorization Audit](#8-authentication-multi-tenancy--authorization-audit)
9. [Inventory & Stock Concurrency Architecture](#9-inventory--stock-concurrency-architecture)
10. [Sales / POS Architecture & Transactional Integrity](#10-sales--pos-architecture--transactional-integrity)
11. [Financial Ledger, Multi-Currency & Payment Processing](#11-financial-ledger-multi-currency--payment-processing)
12. [Offline-First Architecture & Synchronization Engine](#12-offline-first-architecture--synchronization-engine)
13. [Local / Edge Deployment & Hardware Fleet Management](#13-local--edge-deployment--hardware-fleet-management)
14. [Security Audit & Vulnerability Classification](#14-security-audit--vulnerability-classification)
15. [Performance, Database Indexing & N+1 Query Audit](#15-performance-database-indexing--n1-query-audit)
16. [Testing Suite & Quality Assurance Assessment](#16-testing-suite--quality-assurance-assessment)
17. [Code Quality, SOLID Principles & Maintainability](#17-code-quality-solid-principles--maintainability)
18. [Technical Debt Inventory](#18-technical-debt-inventory)
19. [Critical Root Cause Problems (Must-Fix)](#19-critical-root-cause-problems-must-fix)
20. [Target Architecture Specification](#20-target-architecture-specification)
21. [Architectural Decision Records (ADRs)](#21-architectural-decision-records-adrs)
22. [Phased Development Roadmap (Phases 0 to 8)](#22-phased-development-roadmap-phases-0-to-8)
23. [Detailed Work Breakdown Structure (WBS)](#23-detailed-work-breakdown-structure-wbs)
24. [Definition of Done (DoD) for Each Phase](#24-definition-of-done-dod-for-each-phase)
25. [Testing Strategy & Quality Gates](#25-testing-strategy--quality-gates)
26. [Deployment, Infrastructure & Container Strategy](#26-deployment-infrastructure--container-strategy)
27. [Future Scalability Considerations](#27-future-scalability-considerations)
28. [Risk Assessment & Mitigation Matrix](#28-risk-assessment--mitigation-matrix)
29. [Recommended Engineering Priorities](#29-recommended-engineering-priorities)
30. [Final Architectural Recommendations & AI Agent Guardrails](#30-final-architectural-recommendations--ai-agent-guardrails)

---

## 1. Executive Summary

**Biashara One** is an enterprise-grade retail and business management engine tailored for African merchants, beginning with the Democratic Republic of Congo (DRC) and scaling pan-African. Unlike conventional Western SaaS POS applications that assume uninterrupted fiber Internet, credit card ubiquity, and simple single-currency taxation, Biashara One addresses realities on the ground:
- Volatile multi-currency commerce (USD and Congolese Francs - CDF fluctuating daily),
- Intermittent and expensive cellular data connections,
- Mobile money dominant payments (M-Pesa, Airtel Money, Orange Money, AfriMoney),
- Cashier trust dynamics and physical informal trade workflows (credit sales, partial payments, informal returns),
- The demand for local-network operation (POS tablets operating on local Wi-Fi / Raspberry Pi gateways when broadband fails).

### Current State of the Codebase
The backend is built with **Django 6.0**, **Django REST Framework (DRF)**, **PostgreSQL 16**, **Redis 7**, **Celery**, and **Channels (Daphne)** using a modular multi-tenant architecture. 

**Core Architectural Strengths:**
1. **Clear Multi-Tenant Foundation**: Robust base architecture using `TenantModel`, `TenantManager`, and `TenantMiddleware` with thread-local scoping and caching.
2. **UUID Primary Keys & Soft Deletion**: Global adoption of UUIDv4 and `SoftDeleteModel` which is essential for future offline UUID synchronization without primary key collisions.
3. **Double-Entry Style Ledgers**: Implementation of immutable ledgers (`StockMovement`, `DebtRecord`, `Payment`, `AuditLog`) rather than destructive state overwrites.
4. **Strict Concurrency Control**: `InventoryService.update_stock` uses `select_for_update()` inside `transaction.atomic` blocks to prevent overselling race conditions.

**Critical Architectural & Runtime Issues Identified:**
1. **Migration / Schema Desynchronization**: A refactor detached `stock_quantity` from `ProductVariant` in Python, but database migrations never removed the column from PostgreSQL, causing `IntegrityError: null value in column 'stock_quantity'` across tests and admin tools.
2. **Missing Core Store / POS Session Domain**: The platform relies on `Warehouse` to double as a store and lacks explicit `Store`, `CashRegister`, `RegisterSession` (opening/closing cash float), and cashier shift balancing models.
3. **Status Constants Desync**: Core analytical services (`DashboardService`) query invalid statuses (e.g. `status="COMPLETED"` vs `SaleStatus.PAID` / `SaleStatus.FULFILLED`), crashing reporting queries.
4. **Missing Payment Gateway Implementations**: Payment methods are present only as string choices; no provider integrations, webhook processors, or idempotency keys exist.
5. **Undeveloped Synchronization Contract**: While `SyncSession` and `RegisteredDevice` models exist, the actual offline data synchronization protocol (event streams, changelogs, conflict resolution) is unbuilt.

---

## 2. Business Context & Product Vision

### Mission
> *"Biashara One centralise toutes les opérations de votre commerce (vente, stock, facturation, client) en une seule interface intuitive, adaptée à l’Afrique."*

### Primary Target Merchant Profiles
1. **Alimentations & Superettes**: High-frequency sales, multi-item baskets, barcode scanning, fast checkout.
2. **Boutiques & Clothing Stores**: Matrix variants (Size, Color, Brand), seasonal pricing, visual catalogs.
3. **Quincailleries (Hardware Stores)**: Non-integer units (meters, kg, bundles), high-value credit sales, partial customer payments.
4. **Electronics & Appliance Stores**: Serial number tracking, warranties, formal PDF invoice generation.
5. **General Wholesalers & Retailers**: Multi-warehouse storage, store-to-store transfers, supplier purchase orders.

### African Context Operating Realities
- **Currency Bimonetarism**: Every transaction in Kinshasa or Goma involves calculating amounts in USD vs CDF based on daily floating rates. Cashiers often receive payment in mixed currency (e.g. $10 bill + 15,000 CDF).
- **Network Resiliency**: Outages lasting hours or days require POS lanes to continue billing, buffering transactions locally, and performing conflict-free reconciliation once back online.
- **Strict Role Boundaries**: Clear segregation of duties between Owner, Manager, Cashier, and Stockkeeper to curb shrinkage and internal fraud.

---

## 3. Current Architecture Overview

```
                               ┌──────────────────────────────────────────────┐
                               │           Client Layer (Web / POS)           │
                               └──────────────────────┬───────────────────────┘
                                                      │ HTTPS / WSS / JWT
                                                      ▼
                               ┌──────────────────────────────────────────────┐
                               │         Django API Gateway / Daphne          │
                               │  - TenantMiddleware (X-Tenant-ID / Host)    │
                               │  - AuditMiddleware (Contextual telemetry)    │
                               │  - Custom JSON Envelope Renderer            │
                               └──────────────────────┬───────────────────────┘
                                                      │
         ┌────────────────────────┬───────────────────┼───────────────────┬────────────────────────┐
         │                        │                   │                   │                        │
         ▼                        ▼                   ▼                   ▼                        ▼
┌─────────────────┐      ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐      ┌─────────────────┐
│  Identity & RBAC│      │   Tenants App   │ │  Products App   │ │  Inventory App  │      │    Sales App    │
│  - users.User   │      │  - Tenant       │ │  - Product      │ │  - Warehouse    │      │  - Sale         │
│  - access.RBAC  │      │  - Profile      │ │  - Variant      │ │  - Stock        │      │  - SaleItem     │
│  - JWT Auth     │      │  - Subscriptions│ │  - Category     │ │  - Movement     │      │  - SaleService  │
└─────────────────┘      └─────────────────┘ └─────────────────┘ └─────────────────┘      └─────────────────┘
         │                        │                   │                   │                        │
         ▼                        ▼                   ▼                   ▼                        ▼
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                PostgreSQL 16 Data Storage Engine                                 │
│  - Row-Level Multi-Tenancy (TenantModel with tenant_id FK & TenantManager scoped queries)        │
│  - Row-Level Locking (select_for_update) for Stock, Debt, and Sequences                          │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Backend Structure & Module Organization

The codebase is organized under `apps/` with modular vertical domain slicing:

```text
apps/
├── access/          # Fine-grained capability registry and RBAC mixins
├── billing/         # SaaS Subscription plans, quotas, and payment receipts
├── core/            # Base models, middleware, exception handlers, pagination, telemetry
├── customers/       # CRM, customer profiles, debt tracking, credit limits
├── devices/         # Edge hardware, POS tablets, Raspberry Pi registration
├── finance/         # Operating expenses, expense categories, debt ledger
├── inventory/       # Warehouses, real-time stock snapshots, immutable movements, adjustments
├── invoices/        # PDF/Excel invoice generator with HMAC cryptographic signatures
├── notifications/   # Multi-channel alerts (In-App, Email, FCM push tokens)
├── payments/        # Centralized transaction payment ledger and multi-currency engine
├── platform_admin/  # Superuser SaaS governance and tenant lifecycle management
├── products/        # Catalog blueprints, variants (SKUs, barcodes, attributes), categories
├── purchases/       # Supplier management, purchase orders, purchase items
├── reports/         # Business intelligence, inventory analytics, profit/loss calculation
├── sales/           # POS checkout orchestrator, sale items, FSM status transitions
├── sync/            # Offline-first synchronization sessions and sync audit log
├── tenants/         # Core tenant company profiles, exchange rates, base currency
└── users/           # Custom User model, staff management, impersonation tokens
```

---

## 5. Domain Model Assessment & Entity Deep-Dive

### Entity Matrix & Relationship Audit

| Entity | Location | Tenant Scoped | Primary Key | Key Relationships | Assessment & Gaps |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Tenant** | `tenants.Tenant` | Root Entity | UUID | `users`, `products`, `sales` | **Solid**: Holds exchange rate, base currency, storage bytes. Needs explicit timezone and country configuration. |
| **User** | `users.User` | Yes (`tenant_id`) | UUID | `assigned_warehouses` | **Good**: Soft delete clears email/username collisions via unique suffix. Needs explicit PIN for rapid POS cashier login. |
| **Product** | `products.Product` | Yes | UUID | `category`, `variants`, `images` | **Strong**: Acts purely as a catalog blueprint. Prices/stocks properly placed on variants. |
| **ProductVariant** | `products.ProductVariant` | Indirect (via Product) | UUID | `product`, `stocks`, `movements` | **Defect**: PostgreSQL schema still has `stock_quantity` from initial migration, causing insert failures. |
| **Warehouse** | `inventory.Warehouse` | Yes | UUID | `stocks`, `adjustments` | **Architectural Gap**: Used as both warehouse and retail shop. Missing distinct `Store` or store-type flags. |
| **Stock** | `inventory.Stock` | Yes | UUID | `warehouse`, `variant` | **Excellent**: Snapshot of quantity with `CheckConstraint(quantity >= 0)`. |
| **StockMovement**| `inventory.StockMovement`| Yes | UUID | `from_warehouse`, `to_warehouse`, `variant` | **Excellent**: Immutable ledger recording all inflows/outflows with user and reason metadata. |
| **Sale** | `sales.Sale` | Yes | UUID | `customer`, `user`, `items` | **Good**: Supports debt and mixed currency. **Missing**: Link to `Store` and `RegisterSession`. |
| **SaleItem** | `sales.SaleItem` | Indirect (via Sale) | UUID | `sale`, `variant`, `warehouse` | **Solid**: Freezes unit price and warehouse at moment of sale. |
| **Customer** | `customers.Customer`| Yes | UUID | `purchases`, `payments`, `debt_history` | **Solid**: Phone number is unique per tenant. Enforces credit limits. |
| **Payment** | `payments.Payment` | Yes | UUID | `sale`, `customer`, `user` | **Solid**: Stores `original_amount` / `original_currency` + normalized amount in tenant base currency. |
| **PurchaseOrder**| `purchases.PurchaseOrder`| Yes | UUID | `supplier`, `items` | **Basic**: Lacks goods receipt workflow (PO creation vs physical delivery & stock increment). |
| **Expense** | `finance.Expense` | Yes | UUID | `category`, `recorded_by` | **Clean**: Simple daily expense tracker. |

---

## 6. Database Schema & Migration Integrity Assessment

### Key Architectural Strengths
- **UUIDv4 Everywhere**: Ensures that records created on disconnected POS devices or local edge nodes will never conflict with cloud primary keys when synced.
- **PostgreSQL JSONB**: Pragmatic usage of JSONB for dynamic variant attributes (`{"color": "Rouge", "taille": "XL"}`), plan feature flags, and transaction metadata.
- **Database Constraints**: `CheckConstraint(quantity >= 0)` on stock ensures negative inventory cannot be persisted by corrupt routines.

### Problematic Schema Decisions & Discrepancies
1. **Orphaned Column `products_productvariant.stock_quantity`**:
   - *Problem*: `ProductVariant` model removed `stock_quantity`, but migration `0001_initial.py` created it as `NOT NULL`. Subsequent migrations never dropped the column.
   - *Consequence*: Inserting any new `ProductVariant` crashes on PostgreSQL with `django.db.utils.IntegrityError: null value in column "stock_quantity"`.
   - *Required Action*: Create a migration to drop `stock_quantity` and `low_stock_threshold` from `products_productvariant`.
2. **Missing `Store` and `RegisterSession` Tables**:
   - Multi-lane retail and cash drawers cannot be accurately reconciled at end-of-shift without cash float session tracking.
3. **Foreign Key Deletion Rules**:
   - `SaleItem.variant` is set to `PROTECT`, preventing accidental catalog deletion of sold items.
   - `Sale.customer` is set to `SET_NULL`, allowing customer profile cleanup without deleting historic sales.

---

## 7. API Design, Contract & Serializer Assessment

### Endpoints Structure
All endpoints are nested under `/api/v1/` and routed via vertical application routers:
- `/api/v1/users/` (Auth, Registration, Staff management)
- `/api/v1/tenants/` (Tenant config, Profile, Exchange rates)
- `/api/v1/products/` (Categories, Products, Variants)
- `/api/v1/inventory/` (Warehouses, Stocks, Stock Movements, Adjustments)
- `/api/v1/sales/` (Sales checkout, Sale lifecycle transitions)
- `/api/v1/payments/` (Payments ledger, Currency conversion rates)
- `/api/v1/customers/` (Customer CRM, Debt statements)
- `/api/v1/purchases/` (Suppliers, Purchase orders)
- `/api/v1/finance/` (Expenses, Expense categories)
- `/api/v1/reports/` (Dashboard metrics, Inventory health, Financial analytics)
- `/api/v1/invoices/` (Invoice generation, Download, Verification)
- `/api/v1/devices/` (Device hardware registration)
- `/api/v1/sync/` (Offline sync session tracking)

### Response Envelope & Error Standardization
The API utilizes a standardized central response envelope:
```json
{
  "success": true,
  "code": "success",
  "data": { ... }
}
```
And standardized error responses handled via `apps.core.exceptions.custom_exception_handler`:
```json
{
  "success": false,
  "code": "validation_error",
  "message": "Invalid payload provided.",
  "details": {
    "items": ["Insufficient stock for SKU TSHIRT-RED."]
  }
}
```

---

## 8. Authentication, Multi-Tenancy & Authorization Audit

```
                          Request Arrives
                                │
                                ▼
                   ┌───────────────────────────┐
                   │     TenantMiddleware      │
                   │  1. Check X-Tenant-ID     │
                   │  2. Check Subdomain Host  │
                   └─────────────┬─────────────┘
                                 │
                                 ▼
                   ┌───────────────────────────┐
                   │    JWT Authentication     │
                   │  (Cookie / Bearer Header) │
                   └─────────────┬─────────────┘
                                 │
                                 ▼
                   ┌───────────────────────────┐
                   │    Tenant Isolation Check │
                   │  (request.user.tenant_id  │
                   │     == request.tenant.id) │
                   └─────────────┬─────────────┘
                                 │
                                 ▼
                   ┌───────────────────────────┐
                   │  RBAC Capability Check    │
                   │  (e.g., 'sales.checkout') │
                   └───────────────────────────┘
```

### Multi-Tenancy Strategy
- **Shared Database, Shared Schema with Row-Level Scoping**: Each table includes a `tenant_id` foreign key.
- **Query Scoping**: `TenantScopedViewSet` overrides `get_queryset()` to automatically filter queries by `request.tenant`.
- **Tenant Context Resolution**: `TenantMiddleware` extracts tenant ID from `X-Tenant-ID` header (priority 1) or subdomain candidate (priority 2), verified against Redis cache with negative caching for non-existent tenants.

### Role-Based Access Control (RBAC)
Role hierarchy in `apps.users.models.choices.UserRole`:
- `ADMIN`: Platform super-administrator
- `TENANT_OWNER`: Full business privileges (`"*"`)
- `STAFF_MANAGER`: Inventory management, sales, customer management, basic reports
- `STAFF_CASHIER`: Sales checkout, customer viewing/creation, stock lookup
- `CUSTOMER`: Portal access (future)

---

## 9. Inventory & Stock Concurrency Architecture

### Inventory Design Paradigm
Biashara One uses a hybrid inventory architecture:
1. **Real-time Snapshot (`Stock`)**: Stores cached quantity per `(warehouse, variant)` pair for $O(1)$ fast lookups during POS checkout.
2. **Immutable Audit Ledger (`StockMovement`)**: Every change creates a permanent record with `from_warehouse`, `to_warehouse`, `quantity`, `type`, `user`, and `reference`.

```
                    ┌─────────────────────────┐
                    │ POS / Purchase / Adjust │
                    └────────────┬────────────┘
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │ InventoryService (Lock) │
                    │   select_for_update()   │
                    └────────────┬────────────┘
                                 │
                 ┌───────────────┴───────────────┐
                 ▼                               ▼
      ┌─────────────────────┐         ┌─────────────────────┐
      │ Update Stock Row    │         │ Create Immutable    │
      │  (new_quantity)     │         │ StockMovement Log   │
      └─────────────────────┘         └─────────────────────┘
```

### Concurrency Protection & Race Conditions
In `apps.inventory.services.stock_service.InventoryService.update_stock`:
```python
stock, _ = Stock.objects.select_for_update().get_or_create(
    tenant=variant.product.tenant,
    warehouse=warehouse,
    variant=variant,
    defaults={"quantity": Decimal("0")},
)
if stock.quantity + quantity_change < 0:
    raise ValidationError("Insufficient stock...")
stock.quantity += quantity_change
stock.save()
```
This guarantees that two cashiers at different terminals attempting to sell the last remaining unit cannot both succeed; one transaction locks the row while the other is forced to wait and fails the validation check.

---

## 10. Sales / POS Architecture & Transactional Integrity

### Checkout Flow & Atomic Boundaries
The POS transaction in `SaleService.process_sale` executes within `@transaction.atomic`:
1. Calculate line-item subtotals and total sale amount.
2. Convert and validate multi-currency paid amounts.
3. Compute customer debt (`total_amount - paid_amount_in_sale_currency`).
4. Validate that debt sales have an associated customer.
5. Create `Sale` record.
6. Create `Payment` record in the financial ledger (if payment was tendered).
7. Deduct inventory via `InventoryService.update_stock` (acquiring row lock).
8. Create `SaleItem` records.
9. Increment customer debt via `CustomerService.adjust_debt` (if debt remains).
10. Trigger notification event.

If any step fails (e.g. insufficient inventory, unlinked debt customer), the entire database transaction rolls back, preventing orphaned sales or phantom inventory deductions.

---

## 11. Financial Ledger, Multi-Currency & Payment Processing

### Bimonetary Engine (USD & CDF)
- `Tenant` model holds `current_exchange_rate` (e.g. 1 USD = 2,850 CDF) and `base_currency` ("USD" or "CDF").
- Every `Sale` and `Payment` preserves:
  - `original_amount` and `original_currency` (what the customer tendered),
  - `effective_exchange_rate` (the exchange rate at the exact timestamp of the sale),
  - `total_amount` / `paid_amount` normalized in the sale's operating currency.

### Missing African Payment Rails
Currently, payment methods are defined as static enum choices (`M_PESA`, `AIRTEL`, `ORANGE`, `AFRIMONEY`). The system needs:
1. Provider configuration model (API keys per tenant for Vodacom M-Pesa / Airtel Money / Aggregators),
2. Asynchronous STK Push initiator service,
3. Webhook listener with HMAC signature verification,
4. Reconciliation background worker.

---

## 12. Offline-First Architecture & Synchronization Engine

To support local POS operation during internet outages, the target architecture must establish a solid synchronization foundation:

```text
┌────────────────────────────────────────────────────────────────────────┐
│                          Offline POS Terminal                          │
│  - Local SQLite / IndexedDB Storage                                    │
│  - Generates UUIDv4 Client-Side                                        │
│  - Appends to Local Mutation Queue [Action: CREATE_SALE, Payload, TS]   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                         Internet Reconnected
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        Biashara Cloud Backend                          │
│  - POST /api/v1/sync/push/ (Batch of Mutations with Idempotency Keys)  │
│  - Validates mutations in sequential order                             │
│  - Applies business logic (Stock deduction, Debt creation)             │
│  - Returns ACK + Server Version Vector                                 │
└────────────────────────────────────────────────────────────────────────┘
```

### Strategic Architectural Decisions for Offline Readiness
1. **UUID Primary Keys**: Already implemented across all models. Disconnected terminals can create sales and customers without cloud ID negotiation.
2. **Idempotency Keys**: Every mutation sent by an offline device must include an `idempotency_key` (UUID) to prevent duplicate processing on network retries.
3. **Server-Wins vs Last-Write-Wins (LWW)**:
   - **Sales/Payments**: Append-only (no conflicts; cloud creates sales sequentially).
   - **Inventory Snapshots**: Server recalculates stock based on movement replay.
   - **Catalog Edits**: Server-timestamp wins.

---

## 13. Local / Edge Deployment & Hardware Integration (Biashara Box)

For multi-lane stores with unreliable cellular connections, Biashara One supports a **Local Edge Server ("Biashara Box")**:

```text
                        ┌────────────────────────┐
                        │     Biashara Cloud     │
                        └───────────▲────────────┘
                                    │ Sync over cellular/WAN
                                    ▼
                        ┌────────────────────────┐
                        │   Local Edge Server    │
                        │ (Raspberry Pi / Linux) │
                        │  - Local PostgreSQL    │
                        │  - Docker Container    │
                        │  - Wi-Fi Hotspot       │
                        └───────────▲────────────┘
                                    │ Local LAN (192.168.x.x)
                     ┌──────────────┴──────────────┐
                     ▼                             ▼
              ┌──────────────┐              ┌──────────────┐
              │ POS Lane 1   │              │ POS Lane 2   │
              │ (Android/Web)│              │ (Manager PC) │
              └──────────────┘              └──────────────┘
```

### Architectural Requirements for Edge Node
- Docker Compose lightweight runtime (`docker-compose.lite.yml`).
- Read-only master catalog synchronization from Cloud -> Box.
- Transaction queue synchronization from Box -> Cloud.
- Automatic fallback to local DNS when internet gateway ping fails.

---

## 14. Security Audit & Vulnerability Classification

| Severity | Component | Finding | Impact | Recommended Remediation |
| :--- | :--- | :--- | :--- | :--- |
| **CRITICAL** | `ProductVariant` / DB | Schema desynchronization (`stock_quantity` column NOT NULL) | Crashes variant creation and breaks test suite | Issue database migration dropping obsolete column from PostgreSQL |
| **HIGH** | Multi-Tenancy / Scoping | Lack of DB-level row security (RLS) | Relies entirely on application ORM filtering; bug in custom view could leak tenant data | Enforce automated tenant filter verification in base ViewSet and evaluate PostgreSQL RLS policies |
| **MEDIUM** | `DashboardService` | Unhandled query exceptions with invalid enum strings (`status="COMPLETED"`) | 500 error on dashboard analytics endpoints | Update query filters to use valid `Sale.SaleStatus` and `Payment.PaymentStatus` enum values |
| **MEDIUM** | Auth Rate Limiting | Throttling configured at 150/min for users, 5/min for auth | Brute-force attacks on PINs or POS staff logins possible if headers forged | Implement IP + Tenant combined throttling on auth endpoints |
| **LOW** | Static Files | Warning on `/app/staticfiles/` directory missing during test initialization | Harmless log noise during tests | Ensure directory is created in test runner bootstrap |

---

## 15. Performance, Database Indexing & N+1 Audit

### Missing Indexes Identified
1. `sales_sale`: Add composite index `(tenant_id, created_at, status)` for fast dashboard analytics.
2. `inventory_stockmovement`: Add composite index `(tenant_id, created_at)` and `(tenant_id, variant_id)`.
3. `finance_debtrecord`: Add composite index `(tenant_id, customer_id, created_at)`.

### N+1 Query Traps Identified & Addressed
- In `apps/sales/api/views.py`: ViewSet correctly specifies `select_related("customer", "user")` and `prefetch_related("items")`.
- In `ProductVariantAdmin`: `total_stock` aggregated via DB query per variant in list view. Needs `prefetch_related("stocks")` or annotation `annotate(total_stock=Sum('stocks__quantity'))` in admin `get_queryset()`.

---

## 16. Testing Suite & Quality Assurance Assessment

### Test Suite Status
Running `docker compose -f docker-compose.lite.yml run --rm django uv run pytest`:
- **Total Tests**: 117 tests
- **Passed**: 104 tests
- **Failed**: 9 tests (all rooted in the `stock_quantity` migration mismatch and `DashboardService` enum mismatch)
- **Coverage Highlights**:
  - High coverage on `apps/users/` (Auth, Registration, Impersonation, RBAC)
  - High coverage on `apps/invoices/` (PDF generation, HMAC verification, seq numbers)
  - High coverage on `apps/core/` (Audit logging, Tenant middleware, Quotas)

---

## 17. Code Quality, SOLID Principles & Maintainability

### SOLID Principles Compliance
- **Single Responsibility Principle (SRP)**: Handled well via dedicated domain services (`SaleService`, `InventoryService`, `CustomerService`, `CurrencyService`).
- **Open/Closed Principle (OCP)**: Document generator in `apps.invoices` allows adding Excel/PDF formatters without modifying invoice models.
- **Dependency Inversion Principle (DIP)**: `SaleContext` dataclass decouples API controllers from service execution details.

---

## 18. Technical Debt Inventory

1. **Deprecated Package Warning**: `django-fsm` is in maintenance mode; viewflow migration recommended.
2. **Missing Cash Register Models**: Shift tracking currently absent.
3. **Hardcoded Exchange Rates**: Default USD->CDF rate is fixed at 2500.00; needs automatic FX rate sync or daily merchant prompt.
4. **Duplicate Device Concepts**: `apps.devices.RegisteredDevice` (hardware box) vs `apps.notifications.Device` (FCM push token).

---

## 19. Critical Root Cause Problems (Must-Fix)

### Root Cause 1: Variant / Inventory Schema Desync
- **Location**: `apps/products/models/variant.py` vs `apps/products/migrations/0001_initial.py`
- **Mechanism**: The model was refactored to delegate stock to `apps.inventory.models.Stock`. However, migration `0001_initial.py` created `stock_quantity` on `products_productvariant`. No migration dropped it.
- **Resolution**: Generate and apply a migration removing `stock_quantity` and `low_stock_threshold` from `products_productvariant`.

### Root Cause 2: Dashboard Service Invalid Status Filters
- **Location**: `apps/reports/services/dashboard_service.py`
- **Mechanism**: Filters use `status="COMPLETED"`, whereas `Sale.SaleStatus` defines `PAID` / `FULFILLED` and `Payment.PaymentStatus` defines `SUCCESS`.
- **Resolution**: Update `DashboardService` queries to use `Sale.SaleStatus.PAID` / `Sale.SaleStatus.FULFILLED` and `Payment.PaymentStatus.SUCCESS`.

---

## 20. Target Architecture Specification

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                                    BIASHARA ONE V2                                     │
├────────────────────────────────────────────────────────────────────────────────────────┤
│  Core Domain Entities                                                                  │
│                                                                                        │
│  [Tenant / Business]                                                                   │
│         │                                                                              │
│         ├── [Store / Branch] ──┬── [CashRegister] ── [RegisterSession / Shift]         │
│         │                      └── [Warehouse]                                         │
│         │                                                                              │
│         ├── [Product] ──────────── [ProductVariant] ── [Stock (per Warehouse)]         │
│         │                                                                              │
│         ├── [Customer] ─────────── [DebtRecord (Ledger)]                               │
│         │                                                                              │
│         └── [Sale] ────────────┬── [SaleItem] ─────── [StockMovement (Audit)]          │
│                                └── [Payment]                                           │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 21. Architectural Decision Records (ADRs)

### ADR 001: Separation of Product Blueprint vs Sellable Variant
- **Context**: Retailers sell items with different sizes, colors, or packaging (e.g. piece vs carton).
- **Decision**: `Product` stores shared metadata (name, brand, category, description). `ProductVariant` stores sellable SKU, barcode, price, cost price, and attributes.
- **Status**: Accepted & Active.

### ADR 002: Dual Storage of Real-Time Stock and Immutable Movement Ledger
- **Context**: Merchants require fast POS inventory checks and forensic tracking of shrinkage/theft.
- **Decision**: Maintain `Stock` (snapshot) with pessimistic locking and `StockMovement` (ledger).
- **Status**: Accepted & Active.

### ADR 003: UUIDv4 as Universal Primary Key
- **Context**: Enabling offline POS terminals to create transactions without cloud connectivity.
- **Decision**: All business entities use UUIDv4 primary keys generated client-side or server-side.
- **Status**: Accepted & Active.

### ADR 004: Native Bimonetarism (USD / Local Currency)
- **Context**: Central African retail operates with simultaneous multi-currency cash flows.
- **Decision**: Store original tendered currency alongside normalized base currency amount and effective rate.
- **Status**: Accepted & Active.

---

## 22. Phased Development Roadmap (Phases 0 to 8)

```
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 0: Foundation & Technical Stabilization                          │
│ - Fix migration desync & clean test suite                              │
│ - Align enum constants & reporting queries                             │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 1: Core Multi-Store & Catalog Architecture                       │
│ - Formal Store entity & Warehouse-to-Store relationship               │
│ - Enhanced SKU/Barcode & Matrix Variant Attributes                     │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 2: POS, Cash Registers & Shift Management                        │
│ - CashRegister & RegisterSession (Opening float, Closing count)       │
│ - Quick-sale POS API, Split Tender, Barcode Scanning Endpoint          │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 3: Commercial Operations (Purchases, Suppliers, Expenses)        │
│ - Supplier PO Receiving workflow with automated stock increment        │
│ - Operating Expense tracking with Receipt attachments                  │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 4: Business Intelligence, Analytics & Tax Compliance             │
│ - Gross Margin, Profit & Loss, Fast-Moving vs Dead-Stock reports       │
│ - DRC DGI Tax-compliant receipt generation (QR code fiscal signature)  │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 5: African Payment Rails & Mobile Money                          │
│ - Direct Mobile Money integrations (M-Pesa, Airtel, Orange, AfriMoney) │
│ - Webhook receiver engine & automated transaction reconciliation       │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 6: Offline Engine & Local Network Synchronization                │
│ - Client mutation sync protocol with idempotency keys                  │
│ - Server conflict resolution & delta-sync engine                       │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 7: Multi-Branch Transfers & Centralized Supply Chain             │
│ - Inter-store transfer orders with in-transit tracking                 │
│ - Centralized inventory purchasing and replenishment rules             │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Phase 8: Advanced Enterprise & AI Demand Forecasting                   │
│ - Localized AI inventory restocking predictions                        │
│ - Smart cash flow recommendations based on seasonality                 │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 23. Detailed Work Breakdown Structure (WBS)

### Phase 0 — Foundation & Technical Stabilization (P0)
- **Task 0.1**: Create Django migration in `apps/products` to drop `stock_quantity` and `low_stock_threshold` columns from `products_productvariant`.
- **Task 0.2**: Update `apps/reports/services/dashboard_service.py` to aggregate variant inventory from `Stock` model and fix enum statuses.
- **Task 0.3**: Fix `apps/products/admin.py` list display optimization for `total_stock`.
- **Task 0.4**: Achieve 100% passing test suite across all 117 tests.

### Phase 1 — Core Multi-Store & Catalog Architecture (P1)
- **Task 1.1**: Create `apps/tenants/models/store.py` (`Store` model linked to `Tenant`, with physical address, phone, and default warehouse).
- **Task 1.2**: Link `users.User` and `sales.Sale` to `Store`.
- **Task 1.3**: Add SKU generation service and EAN-13 barcode validator.
- **Task 1.4**: Write comprehensive unit and integration tests for store isolation.

### Phase 2 — POS, Cash Registers & Shift Management (P1)
- **Task 2.1**: Implement `CashRegister` and `RegisterSession` models in `apps/sales/`.
- **Task 2.2**: Implement `open_session(opening_cash_float)` and `close_session(counted_cash)` service actions with discrepancy calculation.
- **Task 2.3**: Build high-throughput POS checkout endpoint `/api/v1/sales/pos-checkout/`.
- **Task 2.4**: Implement Fast Cashier Switching via 4-digit PIN authentication.

### Phase 3 — Commercial Operations (Purchases & Expenses) (P2)
- **Task 3.1**: Implement Goods Receipt workflow in `apps/purchases/` that automatically triggers `InventoryService.update_stock(movement_type=RECEIPT)`.
- **Task 3.2**: Add Supplier payment tracking linked to `apps/payments/`.
- **Task 3.3**: Enhance `apps/finance/models/expense.py` with multi-currency expense support.

### Phase 4 — Business Intelligence & Reporting (P2)
- **Task 4.1**: Build daily sales summary, gross profit margin calculation, and debt aging matrix.
- **Task 4.2**: Implement Fast-Moving vs Dead-Stock inventory analytics.
- **Task 4.3**: Add scheduled Celery task for daily executive summary notification.

### Phase 5 — African Payment Rails (P1)
- **Task 5.1**: Create `apps/payments/gateways/` abstraction supporting CinetPay / FlexPay / Direct Mobile Money.
- **Task 5.2**: Implement STK Push initiation endpoint for POS cashiers.
- **Task 5.3**: Build idempotent webhook receiver with cryptographic signature validation.

### Phase 6 — Offline Engine & Synchronization (P1)
- **Task 6.1**: Implement `/api/v1/sync/pull/` (delta-sync returning mutations since timestamp/version).
- **Task 6.2**: Implement `/api/v1/sync/push/` (batch mutation processing with idempotency keys).
- **Task 6.3**: Implement conflict resolution rules and sync session audit logging.

### Phase 7 — Multi-Branch Transfers & Central Supply Chain (P2)
- **Task 7.1**: Implement `StockTransferOrder` with states: `DRAFT` -> `IN_TRANSIT` -> `RECEIVED`.
- **Task 7.2**: Implement in-transit stock ledger to prevent inventory disappearing during inter-city transit.

### Phase 8 — Advanced Platform & AI Insights (P3)
- **Task 8.1**: Restocking recommendation engine based on 30-day moving average sales velocity.
- **Task 8.2**: Merchant WhatsApp automated daily report bot.

---

## 24. Definition of Done (DoD) for Each Phase

Every phase is declared complete only when:
1. **Architectural Conformity**: Adheres strictly to the domain structure and multi-tenant isolation rules.
2. **Schema & Migrations**: All migrations are reversible, tested against PostgreSQL, and include database constraints and indexes.
3. **Transactional Integrity**: All financial and stock operations execute within `transaction.atomic` with row locks.
4. **Test Coverage**: 100% pass rate on test suite with explicit edge case tests for race conditions, currency conversions, and tenant isolation.
5. **OpenAPI / Swagger Specs**: All endpoints documented with request/response schemas in `drf-spectacular`.
6. **Documentation**: Updated architecture guide and changelog under `biashara_docs/`.

---

## 25. Testing Strategy & Quality Gates

### Quality Gate Hierarchy
```
┌──────────────────────────────────────────────────────────┐
│ Quality Gate 1: Static Analysis & Linting (Ruff, Mypy)   │
└────────────────────────────┬─────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────┐
│ Quality Gate 2: Multi-Tenant Isolation Unit Tests       │
└────────────────────────────┬─────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────┐
│ Quality Gate 3: High-Concurrency & Atomic Sale Tests     │
└────────────────────────────┬─────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────┐
│ Quality Gate 4: API Contract & OpenAPI Validation        │
└──────────────────────────────────────────────────────────┘
```

---

## 26. Deployment, Infrastructure & Container Strategy

- **Cloud Deployment**: Standard Docker Compose or Kubernetes deployment with Managed PostgreSQL 16 (AWS RDS / DigitalOcean / Supabase), Managed Redis, and Cloudinary Media Storage.
- **Local Edge Server ("Biashara Box")**: Raspberry Pi 5 / Intel N100 mini PC running Alpine Linux with `docker-compose.lite.yml` running Django, local Postgres, and Redis behind Nginx.

---

## 27. Future Scalability Considerations

1. **Read-Replicas for Analytics**: Route heavy dashboard BI queries (`apps/reports`) to a read-replica database to keep the primary transaction database responsive for POS sales.
2. **Redis Caching Strategy**: Cache exchange rates, tenant plan permissions, and category trees with explicit invalidation signals on model saves.
3. **Asynchronous Ledger Processing**: Offload notification dispatching and PDF invoice rendering to Celery workers.

---

## 28. Risk Assessment & Mitigation Matrix

| Risk | Likelihood | Impact | Mitigation Strategy |
| :--- | :--- | :--- | :--- |
| **High Currency Volatility** | High | High | Freeze `effective_exchange_rate` at sale creation; recalculate daily floating rate. |
| **Cashier Theft / Float Discrepancy** | High | High | Enforce blind cash counts at register session close (cashier does not see expected total until after entering counted cash). |
| **POS Network Dropout** | High | High | Offline-first local mutation queuing with UUID primary keys and idempotent batch sync. |
| **Database Lock Contention** | Medium | Medium | Keep `transaction.atomic` blocks minimal; lock only specific variant rows in sorted order to prevent deadlocks. |

---

## 29. Recommended Engineering Priorities

- **P0 (Immediate / Foundation)**:
  1. Fix `ProductVariant` migration desynchronization.
  2. Fix `DashboardService` status enum mismatches.
  3. Validate clean test suite passing 100%.
- **P1 (Core Product & Retail Realities)**:
  1. Introduce `Store`, `CashRegister`, and `RegisterSession` models.
  2. Implement Fast POS Checkout API and Cashier PIN switching.
  3. Implement Mobile Money STK push payment rail.
- **P2 (Operational Growth)**:
  1. Supplier receiving workflow & purchase order stock increment.
  2. Multi-branch stock transfers (`StockTransferOrder`).
  3. Comprehensive gross margin and tax reporting.
- **P3 (Advanced Platform)**:
  1. Offline synchronization engine with edge node support.
  2. Automated inventory forecasting and WhatsApp alerts.

---

## 30. Final Architectural Recommendations & AI Agent Guardrails

### Mandatory Rules for Future AI Coding Agents Working on Biashara One:
1. **Understand Before Modifying**: Read domain models and architecture documentation before proposing code modifications.
2. **Preserve Multi-Tenant Isolation**: Never create a query or API endpoint without verifying `tenant` scoping.
3. **Atomic Financial & Stock Operations**: Always wrap sales, purchases, and stock movements in `@transaction.atomic` with pessimistic row locking (`select_for_update()`).
4. **Preserve Immutable Ledgers**: Never delete or overwrite historic transactions; always issue compensating reversal records.
5. **No Blind Schema Modifications**: Never remove a field in Python models without verifying and running the corresponding Django migration on PostgreSQL.
6. **No Test Suppression**: Never delete or bypass a failing test to simulate success; diagnose and fix the root cause.
7. **Document All Changes**: Every completed task must update documentation under `biashara_docs/` and adhere to disciplined single-file git commits.
