#!/usr/bin/env sh
set -eu

if [ "$#" -ne 1 ]; then
  echo "Usage: $0 backups/bricks_db_YYYYMMDD_HHMMSS.dump" >&2
  exit 1
fi

FILE="$1"
[ -f "$FILE" ] || { echo "Backup not found: $FILE" >&2; exit 1; }

echo "WARNING: this replaces the current database contents."
read -r answer <<EOF2
Type RESTORE to continue: 
EOF2
printf '%s' "$answer" | grep -qx RESTORE || { echo "Cancelled."; exit 1; }

docker compose exec -T db pg_restore -U "${POSTGRES_USER:-bricks}" -d "${POSTGRES_DB:-bricks_db}" --clean --if-exists --no-owner < "$FILE"
echo "Restore completed."
