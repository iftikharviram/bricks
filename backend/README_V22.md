# Brick ERP v22

## Production readiness

- Dockerized PostgreSQL + FastAPI + React deployment
- Automatic Alembic migrations at backend startup
- Same-origin frontend/API deployment through Nginx
- PostgreSQL health check and API database health endpoint
- Production database connection pooling configuration
- PostgreSQL backup/restore scripts
- Production deployment and security checklist
- GitHub Actions backend regression test workflow
- SQLAlchemy SQL echo disabled by default

## Verification

Backend regression suite should be run with the repository's test configuration before release. The CI workflow uses Python 3.12, uv, and an isolated SQLite database.
