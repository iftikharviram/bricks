# Brick ERP Release Checklist

## Automated checks

- [ ] `pytest -q` passes with the production dependency set.
- [ ] Frontend `npm run build` passes in CI.
- [ ] Docker images build successfully.
- [ ] `GET /health` returns `status=ok`.
- [ ] `GET /health/db` returns `database=ok`.
- [ ] `alembic upgrade head` completes on a fresh PostgreSQL database.

## Business acceptance flow

- [ ] Tenant/company registration and login.
- [ ] User roles and permissions.
- [ ] Party and Khata creation.
- [ ] Labour advance and adjustment.
- [ ] Production circle and daily production.
- [ ] Circle finalization and Jamadaar commission.
- [ ] Kachi stock receipt.
- [ ] Bhatta conversion and manufacturing cost capitalization.
- [ ] Pakki stock valuation.
- [ ] Credit/cash sale and customer receipt.
- [ ] Purchase and supplier payment.
- [ ] Employee payroll and salary payment.
- [ ] Expense posting.
- [ ] Roznamcha and Cash Book.
- [ ] General Ledger and Trial Balance.
- [ ] Profit & Loss and Balance Sheet.
- [ ] Financial-year closing.
- [ ] Closed-year transaction rejection.

## Production operations

- [ ] Strong unique secrets configured.
- [ ] HTTPS enabled.
- [ ] PostgreSQL is not publicly exposed.
- [ ] Daily off-server backups configured.
- [ ] Restore procedure tested before go-live.
- [ ] Production `.env` is never committed.
- [ ] VPS, Docker, and PostgreSQL updates scheduled.
