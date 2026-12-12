# Biashara One — Phase 0 Execution Plan

**Phase:** 0 — Backend Stabilization & Baseline  
**Project:** Biashara One  
**Repository:** `biasharaone` / `boutika_platform`  
**Date:** August 2026  
**Status:** Planned

---

## 1. Purpose

Phase 0 establishes a clean, trustworthy engineering baseline before new core business features are implemented.

The objective is to ensure that:

- Django models and PostgreSQL schema are synchronized.
- Known runtime defects are fixed at their root cause.
- The existing test suite is green.
- Critical tenant, inventory, and transaction invariants remain intact.
- Static checks and API documentation are usable as quality gates.
- The repository is ready for controlled Phase 1 development.

This phase is a **stabilization phase**, not a feature-development phase.

---

# 2. Current Known Problems

The architecture audit identifies two immediate P0 issues:

### P0.1 — ProductVariant migration/schema desynchronization

The Python `ProductVariant` model no longer contains `stock_quantity`, but the database migration still creates the column as `NOT NULL`.

This can cause:

```text
IntegrityError:
null value in column "stock_quantity"
```

The audit recommends a corrective migration that removes the obsolete column(s).

### P0.2 — Dashboard status mismatch

`DashboardService` contains queries using status values that do not correspond to the actual `SaleStatus` definitions.

Example identified by the audit:

```text
status="COMPLETED"
```

while the current domain uses statuses such as:

```text
SaleStatus.PAID
SaleStatus.FULFILLED
```

This can result in dashboard/reporting failures.

### P0.3 — Test baseline

The audit reports:

- 117 tests
- 104 passing
- 9 failing
- remaining test-state discrepancies requiring verification

The goal is not merely to make the number green. Every failure must be understood and classified.

---

# 3. Phase 0 Non-Goals

Do NOT implement:

- Store
- CashRegister
- RegisterSession
- Mobile Money gateways
- Offline synchronization
- Biashara Box
- New reporting features
- AI/forecasting
- Large architectural refactors
- Microservices
- New business workflows

Do not modify unrelated domain logic unless required to fix a verified Phase 0 issue.

---

# 4. Execution Principles

## Rule 1 — Diagnose before modifying

The coding agent must inspect the relevant model, migrations, tests, settings, and database state before changing anything.

## Rule 2 — Root-cause fixes only

Do not:

- suppress errors
- remove tests
- change assertions simply to make tests pass
- add compatibility hacks without architectural justification
- rename domain concepts merely for stylistic preference

## Rule 3 — Minimal change surface

Each task should modify only the files necessary to solve the task.

## Rule 4 — Preserve existing architecture

The existing:

- multi-tenant foundation
- UUID strategy
- soft deletion
- immutable ledgers
- inventory locking
- service-layer business logic

must not be replaced during Phase 0.

## Rule 5 — Database changes require migrations

Never change a Django model and assume PostgreSQL will follow automatically.

Every schema change must have an explicit migration.

## Rule 6 — Business transactions remain atomic

Sales, payments, stock operations, and other financial/stock operations must preserve transactional integrity.

---

# 5. Work Breakdown Structure

```text
PHASE 0 — BACKEND STABILIZATION
│
├── WP-0.1 Database & Migration Integrity
│   ├── 0.1.1 Inspect ProductVariant model
│   ├── 0.1.2 Inspect migration history
│   ├── 0.1.3 Inspect actual PostgreSQL schema
│   ├── 0.1.4 Confirm obsolete columns
│   ├── 0.1.5 Create corrective migration
│   ├── 0.1.6 Apply migration
│   └── 0.1.7 Verify schema/model consistency
│
├── WP-0.2 Reporting Status Integrity
│   ├── 0.2.1 Inspect SaleStatus definitions
│   ├── 0.2.2 Audit DashboardService status queries
│   ├── 0.2.3 Correct invalid status references
│   ├── 0.2.4 Add regression tests
│   └── 0.2.5 Verify report endpoints
│
├── WP-0.3 Full Test Baseline
│   ├── 0.3.1 Run Django system checks
│   ├── 0.3.2 Run migrations from clean state
│   ├── 0.3.3 Run full test suite
│   ├── 0.3.4 Classify every failure
│   ├── 0.3.5 Fix legitimate regressions
│   └── 0.3.6 Achieve clean test baseline
│
├── WP-0.4 Engineering Quality Gates
│   ├── 0.4.1 Ruff
│   ├── 0.4.2 Mypy
│   ├── 0.4.3 Django checks
│   ├── 0.4.4 API/OpenAPI validation
│   └── 0.4.5 CI verification
│
└── WP-0.5 Documentation & Release Baseline
    ├── 0.5.1 Update architecture documentation
    ├── 0.5.2 Record migration changes
    ├── 0.5.3 Record test baseline
    ├── 0.5.4 Update changelog
    └── 0.5.5 Final Phase 0 review
```

---

# 6. Task 0.1 — Database & Migration Integrity

## Objective

Synchronize the Django model state with the actual PostgreSQL schema.

## Scope

Primary focus:

```text
apps/products/
```

Specifically:

```text
ProductVariant
```

and its migration history.

## Required investigation

Before modifying anything, inspect:

1. Current `ProductVariant` model.
2. All migrations affecting `ProductVariant`.
3. Migration dependencies.
4. Current migration status.
5. Actual PostgreSQL table definition.
6. Existing tests that create `ProductVariant`.
7. Admin/forms/serializers that may still reference obsolete fields.

Verify whether the audit's identified obsolete columns are actually present:

```text
stock_quantity
low_stock_threshold
```

Do not assume they are present simply because the audit says so; verify the current repository/database state.

## Expected implementation

If confirmed:

- Create a new corrective Django migration.
- Remove obsolete database columns.
- Do not reintroduce those fields into the Python model.
- Do not rewrite historical migrations unless there is a compelling repository-level reason.
- Apply the migration against PostgreSQL.
- Verify migration consistency.

## Acceptance Criteria

- `python manage.py makemigrations --check` passes.
- `python manage.py migrate --plan` shows no unexpected migration.
- PostgreSQL schema matches the Django model.
- Creating a `ProductVariant` succeeds.
- Existing ProductVariant tests pass.
- No unrelated schema changes are introduced.

---

# 7. Task 0.2 — Dashboard Status Integrity

## Objective

Remove status mismatches between reporting services and the actual sales domain.

## Investigation

Inspect:

- `SaleStatus`
- `Sale`
- `DashboardService`
- report serializers
- report endpoints
- existing dashboard tests

Build a small mapping before modifying code:

```text
Actual SaleStatus
        ↓
Dashboard business meaning
        ↓
Current query
        ↓
Expected query
```

Do not assume `COMPLETED` should simply become `PAID`.

Determine the intended business meaning from the existing code.

For example, distinguish:

```text
PAID
FULFILLED
CANCELLED
PENDING
```

if those states actually exist.

## Implementation

Replace invalid status references with the correct domain constants.

Prefer enum/constants over raw strings.

For example:

```python
SaleStatus.PAID
```

instead of:

```python
"PAID"
```

where consistent with the existing architecture.

## Acceptance Criteria

- Dashboard service no longer queries nonexistent statuses.
- Existing dashboard endpoints return valid responses.
- Regression tests cover the corrected behavior.
- No unrelated reporting behavior changes.
- No raw invalid status strings remain in the affected service.

---

# 8. Task 0.3 — Full Test Baseline

After 0.1 and 0.2:

Run:

```bash
python manage.py check
python manage.py test
```

If the project has a documented pytest configuration, also use the project's established pytest command.

Do not invent a second testing framework.

## Failure classification

Every failure must be classified:

```text
A — Phase 0 regression
B — Existing defect
C — Environment/configuration issue
D — Stale/incorrect test
E — Test infrastructure issue
F — Unknown — requires investigation
```

Do not modify a test until its intended behavior is understood.

## Acceptance Criteria

The target is:

```text
0 failing tests
```

and a documented explanation for any intentionally skipped tests.

The final test report must include:

```text
Total:
Passed:
Failed:
Skipped:
Errors:
Duration:
```

---

# 9. Task 0.4 — Engineering Quality Gates

Verify the project's existing tools before changing configuration.

Potential checks:

```bash
ruff check .
mypy .
python manage.py check
```

Only run tools that are actually configured in the repository.

Do not add a new linter/type-checker simply because it is fashionable.

## API validation

Verify the existing `drf-spectacular` OpenAPI generation if configured.

Confirm that the schema can be generated without errors.

---

# 10. Task 0.5 — Documentation

Update documentation only after the implementation is verified.

At minimum document:

### Architecture

Explain that Phase 0 corrected database/schema drift without changing the domain model.

### Migration

Record:

- obsolete columns removed
- migration name
- reason
- deployment considerations

### Dashboard

Record the status consistency correction.

### Testing

Record the final test baseline.

### Changelog

Add a concise Phase 0 entry.

---

# 11. Git Strategy

Use small, focused commits.

Recommended structure:

```text
fix(products): synchronize ProductVariant database schema

fix(reports): align dashboard queries with SaleStatus

test: restore backend test baseline

chore: establish backend quality gates

docs: document phase 0 stabilization
```

Do not create one giant commit containing all Phase 0 changes.

Before each commit:

```bash
git diff
git status
```

Review the diff for unrelated changes.

---

# 12. Definition of Done

Phase 0 is complete only when all conditions below are true.

## Database

- [ ] PostgreSQL schema matches Django models.
- [ ] ProductVariant obsolete columns are removed if confirmed obsolete.
- [ ] Migrations are clean.
- [ ] No unexpected migrations remain.

## Backend

- [ ] Dashboard status mismatches are fixed.
- [ ] No known P0 runtime defects remain.
- [ ] No unrelated architectural refactor was introduced.

## Tests

- [ ] Full test suite passes.
- [ ] No test was deleted to achieve green status.
- [ ] No assertion was weakened without documented justification.
- [ ] Important regression tests exist.

## Quality

- [ ] Django checks pass.
- [ ] Configured linting passes.
- [ ] Configured type checking passes.
- [ ] OpenAPI generation succeeds if configured.

## Security

- [ ] Tenant scoping has not been weakened.
- [ ] Authentication/authorization behavior remains intact.
- [ ] No secrets are introduced into source control.

## Documentation

- [ ] Architecture documentation updated.
- [ ] Changelog updated.
- [ ] Phase 0 completion recorded.

## Git

- [ ] Changes are logically separated.
- [ ] Working tree is clean after commits.
- [ ] Commit messages are meaningful.

---

# 13. Phase 0 Quality Gate

The project may proceed to Phase 1 only if:

```text
                    PHASE 0
                       │
             ┌─────────┴─────────┐
             │                   │
         DATABASE             CODE
             │                   │
       migrations ✓         checks ✓
       schema ✓             lint ✓
                             types ✓
             │                   │
             └─────────┬─────────┘
                       │
                    TESTS
                       │
                 0 failures
                       │
                       ▼
                ARCHITECTURE
                  VERIFIED
                       │
                       ▼
              PHASE 0 APPROVED
                       │
                       ▼
                PHASE 1 START
```

---

# 14. AI Coding Agent Prompt — Task 0.1

Use the following prompt with the coding agent.

---

## ROLE

Act as a Senior Django Backend Engineer working on Biashara One.

You are executing **Task 0.1 — Database & Migration Integrity**.

Your job is to investigate and, only after verification, correct the known ProductVariant migration/schema inconsistency.

Do not perform unrelated refactoring.

## BUSINESS CONTEXT

Biashara One is a multi-tenant retail management platform.

Products are catalog entities.

`ProductVariant` represents sellable variants such as:

```text
Product: T-Shirt
Variant: Red / XL
SKU: ...
Barcode: ...
```

Inventory quantities belong to the inventory domain rather than being stored as a product catalog attribute.

The existing architecture uses:

```text
Product
   ↓
ProductVariant
   ↓
Stock
   ↓
StockMovement
```

Preserve this architecture.

## KNOWN AUDIT FINDING

The architecture audit reports that:

- `ProductVariant` no longer contains `stock_quantity` in Python.
- An earlier migration created `stock_quantity` in PostgreSQL as NOT NULL.
- The database column may therefore be orphaned.
- `low_stock_threshold` may also be an obsolete database column.

However:

**Do not blindly trust this statement. Verify the current repository and database first.**

## REQUIRED STEPS

### Step 1 — Inspect

Inspect:

- `ProductVariant`
- product migrations
- migration dependencies
- serializers
- admin
- forms
- services
- tests

Search for:

```text
stock_quantity
low_stock_threshold
```

Determine every remaining reference.

### Step 2 — Inspect migration state

Run the project's appropriate migration inspection commands.

Determine:

- current migration state
- unapplied migrations
- migration history
- whether the migration graph is consistent

### Step 3 — Inspect PostgreSQL

If a PostgreSQL database is available, inspect the actual table schema.

Confirm whether these columns exist:

```text
stock_quantity
low_stock_threshold
```

### Step 4 — Determine the root cause

Explain:

```text
Python model
       vs
Migration state
       vs
Actual PostgreSQL schema
```

Do not modify anything until this is understood.

### Step 5 — Implement the smallest correct fix

If obsolete columns are confirmed:

- create a new corrective migration
- remove the obsolete database fields
- keep the current Python domain model intact
- do not edit historical migrations unless specifically justified

### Step 6 — Validate

Run:

```bash
python manage.py makemigrations --check
python manage.py migrate --plan
python manage.py check
```

Then run the relevant ProductVariant tests.

If possible, verify that a ProductVariant can be created successfully against PostgreSQL.

### Step 7 — Review

Before finishing:

```bash
git diff
git status
```

Ensure no unrelated files changed.

## HARD CONSTRAINTS

Do NOT:

- redesign ProductVariant
- move stock logic into ProductVariant
- introduce Store
- introduce CashRegister
- implement offline synchronization
- change payment architecture
- modify unrelated migrations
- delete tests
- weaken assertions
- suppress warnings
- add speculative abstractions

## OUTPUT

At the end provide:

### Investigation

What was found?

### Root Cause

Why did the mismatch occur?

### Changes

Exactly what files were changed and why.

### Migration

Migration name and operations.

### Tests

Commands executed and results.

### Risk

Any deployment/migration risks.

### Git Diff Summary

List every changed file.

### Recommendation

Whether Task 0.1 is ready to be marked complete.

Do not claim success unless the database and test behavior were actually verified.

---

# 15. Important Project Rule

After Task 0.1 is completed, **stop**.

Do not automatically continue to Task 0.2.

We will review the result first.

The workflow is:

```text
AI Agent
   ↓
Task 0.1
   ↓
Evidence
   ↓
Human/Architecture Review
   ↓
Approve
   ↓
Task 0.2
```

This controlled approach is intentional.

---

# 16. Phase 1 Entry Criteria

Phase 1 must not begin merely because Phase 0 code has been written.

The following must be true:

```text
✓ PostgreSQL schema synchronized
✓ Migrations clean
✓ ProductVariant creation works
✓ Dashboard status queries valid
✓ Full tests green
✓ Django checks green
✓ Configured lint/type checks green
✓ OpenAPI generation works
✓ Documentation updated
✓ Git history clean
✓ No unresolved P0 issue
```

Only then should we start:

**Phase 1 — Business / Store / Warehouse / Catalog Architecture.**
