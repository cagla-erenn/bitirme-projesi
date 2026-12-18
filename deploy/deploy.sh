#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
test -s .env
docker compose config --quiet
mkdir -p private-backups
chmod 700 private-backups
# Back up existing data before applying migrations; never delete volumes.
if docker compose ps --status running --services | grep -qx db; then
  backup="private-backups/pre-deploy-$(date -u +%Y%m%dT%H%M%SZ).sql"
  docker compose exec -T db pg_dump -U talep --no-owner talep > "$backup"
  chmod 600 "$backup"
fi
docker compose build
docker compose up -d db
docker compose run --rm migrate
docker compose up -d --wait backend1 backend2 frontend
docker compose ps
