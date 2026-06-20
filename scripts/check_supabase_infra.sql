select
  exists(select 1 from pg_extension where extname = 'vector') as vector_extension_exists,
  exists(select 1 from storage.buckets where id = 'documents' and public = false) as private_documents_bucket_exists;
