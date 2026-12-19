#!/usr/bin/env sh
set -eu

mkdir -p backups
STAMP="$(date +%Y%m%d_%H%M%S)"
FILE="backups/bricks_db_${STAMP}.dump"

docker compose exec -T db pg_dump -U "${POSTGRES_USER:-bricks}" -d "${POSTGRES_DB:-bricks_db}" -Fc > "$FILE"
echo "Backup created: $FILE"
