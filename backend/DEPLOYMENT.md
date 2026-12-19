# Brick ERP Production Deployment

## 1. Requirements

- Ubuntu 22.04/24.04 VPS (recommended)
- Docker Engine + Docker Compose plugin
- A domain pointing to the VPS
- At least 2 GB RAM recommended for a small installation

## 2. Configure secrets

Copy `.env.docker.example` to `.env` and replace every `REPLACE_...` value with strong random secrets.

Never commit `.env` to Git.

## 3. Start the ERP

```bash
docker compose up -d --build
```

The frontend and API will be served from the same origin. The frontend proxies `/api/*` to the backend container.

## 4. Verify

```bash
docker compose ps
curl http://YOUR_DOMAIN/health
```

Expected health response contains `"status":"ok"`.

## 5. Database migrations

The backend container runs:

```bash
uv run alembic upgrade head
```

before starting Uvicorn. Migrations therefore run automatically on deployment.

## 6. Logs

```bash
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f db
```

## 7. Backups

Run a backup at least daily:

```bash
./scripts/backup_postgres.sh
```

Keep backups outside the VPS as well. A backup that exists only on the same disk is not a disaster-recovery plan.

## 8. Restore

Stop application writes first, then:

```bash
./scripts/restore_postgres.sh backups/bricks_db_YYYYMMDD_HHMMSS.dump
```

The script requires typing `RESTORE` to reduce accidental database replacement.

## 9. HTTPS

Put the Docker frontend behind a reverse proxy with TLS (for example Caddy or Nginx) when the domain is ready. Do not expose PostgreSQL publicly.

## 10. Security checklist

- Strong unique `JWT_SECRET_KEY`
- Strong unique PostgreSQL password
- HTTPS enabled
- PostgreSQL port not published
- `.env` not committed
- Daily off-server backups
- Regular OS/Docker security updates
- Separate production and test databases
- Review company/user roles before onboarding staff
