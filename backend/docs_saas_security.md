# SaaS Security Architecture

## Tenant model

Every brick/bhatta company is a `Tenant`. Business records carry a `tenant_id`.
A user is a global identity and joins one or more companies through `Membership`.
A membership has a tenant-specific `Role`.

This means the same person can later be given access to multiple brick companies
without duplicating the identity.

## Authentication

- Passwords are stored using salted `scrypt` hashes; plaintext passwords are never stored.
- Access tokens are signed JWTs and contain user, tenant and role identifiers.
- Refresh tokens are random opaque tokens stored only as SHA-256 hashes.
- Refresh token rotation revokes the old refresh token when a new one is issued.
- Password changes revoke all refresh tokens for that user.
- Login requires the company slug, username and password.

## Authorization

Default roles:

- owner
- admin
- accountant
- manager
- clerk
- cashier
- hr
- production
- viewer

Permissions are explicit, such as `parties.read`, `parties.write`,
`accounting.read`, `accounting.write`, `production.write`, `users.write`, etc.
Tenants can create custom roles using the existing permission catalog.

## Tenant isolation

There are two layers:

1. Application-level SQLAlchemy tenant filtering using the authenticated request tenant.
2. PostgreSQL Row Level Security (RLS) policies as the database-level backstop.

The API sets `app.tenant_id` for PostgreSQL transactions. RLS permits rows only
for that tenant. Never disable RLS in production.

## SaaS onboarding

`POST /api/auth/register-tenant` creates:

1. the company tenant,
2. default RBAC roles,
3. the owner membership,
4. the standard permission catalog,
5. the tenant's chart of accounts.

## Login flow

`POST /api/auth/login` → access token + refresh token → React stores the tokens
securely → API requests use `Authorization: Bearer <access_token>` → refresh
before expiry using `/api/auth/refresh`.

For the production web frontend, prefer an HttpOnly Secure SameSite cookie strategy
for refresh tokens rather than exposing long-lived tokens to JavaScript.


## Product model

There are no Starter/Professional/Enterprise feature tiers. Every tenant has access to the complete ERP. Subscription state controls whether the tenant account is active, not which modules are available.

## SaaS commercial model

Brick ERP uses a single universal product. Every company receives every ERP feature. There are no Starter/Professional/Enterprise feature tiers and no metered limits for users, employees, production, storage, or API calls.

The commercial model is a **fixed monthly company fee**. Subscription records therefore track company billing lifecycle (trial, active, suspended, cancelled, expired), fixed monthly fee, currency, renewal, and billing dates. Usage counters, if retained for operational analytics, must never be used to deny an ERP feature or block a company because of quantity.

Future payment-provider integration must update subscription state through trusted server-side webhooks. The browser must never be trusted to mark an invoice as paid.
