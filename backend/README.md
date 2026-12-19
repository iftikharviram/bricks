# Brick Company ERP Backend — SaaS v7

FastAPI + SQLAlchemy + PostgreSQL backend for a multi-company Brick/Bhatta ERP.

## SaaS architecture

The backend is now designed as a **multi-tenant SaaS platform**. Each brick/bhatta
company is a tenant, and all business data is isolated by `tenant_id`.

A global user identity can belong to one or more companies through a membership.
Each membership has its own role and permissions.

### Authentication

- Secure salted `scrypt` password hashing; plaintext passwords are never stored.
- Short-lived signed JWT access tokens.
- Rotating opaque refresh tokens stored only as SHA-256 hashes.
- Logout/revocation support.
- Password change revokes all refresh tokens for the user.
- Login requires company slug + username + password.

### RBAC

Built-in roles:

- owner
- admin
- accountant
- manager
- clerk
- cashier
- hr
- production
- viewer

Permissions are granular, for example:

- `parties.read` / `parties.write`
- `labour.read` / `labour.write`
- `production.read` / `production.write`
- `accounting.read` / `accounting.write`
- `sales.read` / `sales.write`
- `inventory.read` / `inventory.write`
- `payments.read` / `payments.write`
- `users.read` / `users.write`
- `reports.read`

Tenants can create custom roles from the permission catalog.

## Tenant isolation

Two layers protect company data:

1. SQLAlchemy tenant filtering at the application layer.
2. PostgreSQL Row Level Security (RLS) at the database layer.

For PostgreSQL, the API sets `app.tenant_id` for each authenticated transaction.
RLS policies reject rows belonging to another tenant even if application code
contains a mistake.

Never disable RLS in production.

## SaaS onboarding

`POST /api/auth/register-tenant` creates a company, its default roles and
permissions, the first owner user, and a tenant-specific chart of accounts.

Then use:

`POST /api/auth/login`

with:

```json
{
  "tenant_slug": "my-brick-company",
  "username": "owner",
  "password": "your-password"
}
```

The response contains an access token and refresh token.

## Core ERP

The business transaction is recorded once and flows through the accounting journal.
The backend supports:

- Roznamcha
- Cash Book
- Party Khata
- Receivables / Payables
- Profit & Loss
- Balance Sheet
- Trial Balance
- Annual Hisab Kitab
- Thapaire / Bharai / Jalai / Nakasi labour
- Labour advances and adjustments
- Production circles and settlements
- Jamadaar commissions
- Kachi → Pakki Bhatta conversion
- Weighted-average inventory costing
- Sales and COGS
- Purchases and supplier payables
- Employee payroll
- Miscellaneous expenses

## Environment

Copy `.env.example` to `.env` and set a real PostgreSQL URL and a strong random
JWT secret. Do not commit `.env`.

```text
DATABASE_URL=postgresql+psycopg://postgres:PASSWORD@localhost:5432/bricks_db
JWT_SECRET_KEY=<at least 32 random characters>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

## Database migration

For an existing v6 database:

```powershell
uv run alembic upgrade head
```

The SaaS migration creates a `legacy` tenant and assigns existing business rows
to it. Existing user roles are mapped into the new membership/RBAC system.

**Back up the production database before running the migration.**

## Testing

SQLite automated validation currently passes locally:

```text
25 passed
```

For PostgreSQL integration testing on Windows, use a separate database:

```powershell
$env:DATABASE_URL="postgresql+psycopg://postgres:PASSWORD@localhost:5432/bricks_db"
$env:TEST_DATABASE_URL="postgresql+psycopg://postgres:PASSWORD@localhost:5432/bricks_test_db"
uv run pytest -q
```

Or:

```powershell
.\scripts\run_integration_tests.ps1
```

**Never set `TEST_DATABASE_URL` to your real `bricks_db`.**

## Running the API

```powershell
uv sync
uv run uvicorn app.main:app --reload
```

API: `http://127.0.0.1:8000`

Health check: `GET /health`

## Production roadmap

The backend is now ready for the next SaaS layers:

1. React tenant login and role-aware navigation.
2. SaaS admin/control panel for companies and plans.
3. Subscription/billing integration.
4. Usage limits and plan enforcement.
5. Backups, monitoring and error tracking.
6. Production deployment with HTTPS, reverse proxy and PostgreSQL backups.

## SaaS architecture (v8)

The backend is now prepared as a multi-tenant SaaS platform. Each brick/bhatta company is a tenant and tenant-scoped records are isolated by application tenant context plus PostgreSQL Row Level Security where enabled.

### SaaS concepts
- Tenant: one brick company/bhatta company.
- User: one login identity; memberships connect users to companies.
- Role/Permission: tenant-specific RBAC.
- Plan: reusable SaaS package with user, employee, production and storage limits plus feature flags.
- Subscription: one active subscription record per tenant, with trial/current-period dates and status.
- UsageCounter: monthly usage metrics for future metering/billing.
- Platform admin: SaaS operator account, separate from tenant Owner/Admin roles.

### Current SaaS API
- `GET /api/saas/plans` — public plan catalog.
- `GET /api/saas/subscription` — current company's subscription.
- `POST /api/saas/platform/plans` — platform-admin plan creation.
- `GET /api/saas/platform/tenants` — platform-admin tenant list.
- `POST /api/saas/platform/tenants/{tenant_id}/activate` — activate/select plan.
- `POST /api/saas/platform/tenants/{tenant_id}/suspend` — suspend a tenant.

### Production billing note
Payment gateway integration is intentionally not hard-coded yet. The subscription domain is ready for Stripe/other gateway integration later. A payment provider should create/update subscription state through a controlled webhook/service layer; the ERP should never trust a browser to mark an invoice as paid.

### Migration
After v7, run:

```powershell
uv run alembic upgrade head
```

This adds SaaS plans, subscriptions and usage counters and assigns existing tenants to the single All Features subscription model when a subscription does not already exist.


## SaaS commercial model

Brick ERP uses a **single universal feature model**. Every customer company receives the complete ERP feature set: accounting, labour, production, inventory, sales, purchases, payroll, reports, audit logs, roles and API access.

Subscription status is used for the SaaS lifecycle (trial, active, suspended, cancelled, expired), not to remove ERP modules. Pricing can therefore be based on billing terms, company size, support level or usage without creating Starter/Professional/Enterprise feature silos.

## SaaS billing model

This is a multi-tenant SaaS ERP. All companies receive the complete ERP feature set. We do **not** use Starter/Professional/Enterprise feature restrictions, per-user pricing, per-employee pricing, per-bhatta pricing, production quotas, or storage quotas.

The intended commercial model is a **fixed monthly fee per company**. Subscription status controls access to the SaaS account, while roles and permissions control what each employee can do inside that company.

Recommended production flow:
`Company signup -> trial -> fixed monthly subscription -> trusted payment webhook -> active/suspended status`.

## Responsive Web Frontend
The `frontend/` folder is a Vite + React + TypeScript responsive web dashboard. Copy `.env.example` to `.env`, set `VITE_API_BASE_URL`, then run `npm install` and `npm run dev`.

The frontend uses the SaaS JWT login, refresh-token flow, tenant-aware `/api/auth/me`, and the tenant dashboard summary endpoint. All ERP features are available to every company; subscriptions are for fixed monthly company billing/status only.

## v16 frontend progress
- Added responsive Bhatta module connected to `/api/bhatta` and inventory APIs.
- Added responsive Inventory module with item creation, stock in/out, movement history and valuation.
- Bhatta workflow: Kachi Eint -> Bhatta Batch -> Pakki Eint, with automatic stock updates and weighted-average cost carried to finished stock.
- Sidebar navigation now opens Bhatta and Inventory instead of placeholders.
- Backend regression suite: 27 passed.
- Frontend build was not verified in this environment because npm dependency installation timed out; `node_modules` is intentionally not included in the package.
