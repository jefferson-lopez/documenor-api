#!/usr/bin/env bash
set -euo pipefail

cat <<'USAGE'
Documenor Supabase setup

Prerequisites:
  1. Create a Supabase project in the dashboard.
  2. Get the project ref from Project Settings.
  3. Login once with: supabase login

Usage:
  ./scripts/setup_supabase.sh <project-ref>

What this does:
  - Links this repo to the Supabase project.
  - Pushes Supabase infrastructure migrations:
    - pgvector extension
    - private Storage bucket: documents

What this does NOT do:
  - It does not run Alembic application migrations.
  - Alembic still owns app tables: users, documents, document_chunks, etc.
USAGE

if [[ $# -ne 1 ]]; then
  echo "\nERROR: Missing project ref." >&2
  exit 1
fi

PROJECT_REF="$1"

supabase link --project-ref "$PROJECT_REF"
supabase db push

echo "\nSupabase infrastructure is ready."
echo "Next: configure Render env vars and let Render run: alembic upgrade head"
