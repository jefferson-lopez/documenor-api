#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "DATABASE_URL is required for Supabase infrastructure smoke checks." >&2
  exit 1
fi

PSQL_DATABASE_URL="${DATABASE_URL/postgresql+psycopg:/postgresql:}"
psql "$PSQL_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/check_supabase_infra.sql
