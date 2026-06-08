#!/usr/bin/env bash
# Wait for the database, run migrations, then start the API.
set -euo pipefail

echo "Running database migrations..."
# Retry migrations until Postgres is ready (compose healthcheck also gates this).
for attempt in $(seq 1 15); do
  if alembic -c backend/alembic.ini upgrade head; then
    echo "Migrations applied."
    break
  fi
  echo "DB not ready (attempt $attempt), retrying in 2s..."
  sleep 2
done

exec "$@"
