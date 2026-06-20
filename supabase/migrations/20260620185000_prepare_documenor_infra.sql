-- Documenor Supabase infrastructure.
-- This migration is intentionally limited to Supabase-owned infrastructure:
-- extensions and storage buckets. The application schema remains owned by Alembic.

create extension if not exists vector;

insert into storage.buckets (
  id,
  name,
  public,
  file_size_limit,
  allowed_mime_types
)
values (
  'documents',
  'documents',
  false,
  52428800,
  null
)
on conflict (id) do update set
  name = excluded.name,
  public = false,
  file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;
