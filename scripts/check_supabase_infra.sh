#!/usr/bin/env bash
set -euo pipefail

supabase db query < scripts/check_supabase_infra.sql
