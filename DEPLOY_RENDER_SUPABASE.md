# Deploy: Render + Supabase

Esta API está preparada para desplegar así:

```txt
Render Web Service -> FastAPI
Supabase Postgres -> PostgreSQL + pgvector
Supabase Storage -> PDFs cifrados por la API
```

## 1. Supabase

Crea un proyecto en Supabase desde el dashboard. Eso sigue siendo manual porque necesitas elegir organización, región y plan. Después, el repo automatiza la infraestructura con Supabase CLI.

Prerequisitos locales:

```bash
supabase login
```

Luego ejecuta:

```bash
./scripts/setup_supabase.sh <project-ref>
```

Ese script hace:

1. `supabase link --project-ref <project-ref>`
2. `supabase db push`
3. Aplica `supabase/migrations/20260620185000_prepare_documenor_infra.sql`

La migración Supabase prepara SOLO infraestructura Supabase:

- `create extension if not exists vector;`
- bucket privado `documents` en `storage.buckets`

La migración de tablas de la app sigue siendo Alembic. NO mezcles esto: Supabase CLI prepara plataforma; Alembic prepara el schema de la aplicación.

Puedes verificar infraestructura con:

```bash
./scripts/check_supabase_infra.sh
```

## 2. Variables en Render

Render usará `render.yaml`, pero debes cargar secretos manualmente:

```env
DATABASE_URL=postgresql://USER:PASSWORD@HOST:PORT/DATABASE
MASTER_KEY=<base64 de 32 bytes>
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_SERVICE_ROLE_KEY=<service-role-key>
CORS_ORIGINS=https://tu-app.com
```

La app normaliza `postgresql://` a `postgresql+psycopg://` automáticamente para usar el driver moderno `psycopg`.

Variables ya definidas en `render.yaml`:

```env
AUTO_CREATE_SQLITE_TABLES=false
EMBEDDING_DIMENSIONS=1536
STORAGE_BACKEND=supabase
SUPABASE_STORAGE_BUCKET=documents
SUPABASE_STORAGE_PREFIX=encrypted-documents
```

Genera `MASTER_KEY` localmente:

```bash
python3 -c "from app.core.crypto import generate_master_key; print(generate_master_key())"
```

NO cambies `MASTER_KEY` después de tener documentos guardados. Esa key protege las claves de documento por usuario. Si la pierdes, pierdes acceso a los datos cifrados.

## 3. Render

1. Sube este repo a GitHub.
2. En Render, crea un Blueprint desde el repo o crea un Web Service manual.
3. Si lo haces manualmente usa:

```bash
Build Command: pip install -r requirements.txt && alembic upgrade head
Start Command: uvicorn main:app --host 0.0.0.0 --port $PORT
Health Check Path: /ready
```

## 4. Verificación post-deploy

Cuando Render termine:

```bash
curl https://TU-SERVICIO.onrender.com/health
curl https://TU-SERVICIO.onrender.com/ready
```

`/health` confirma que el proceso está vivo. `/ready` confirma conexión DB y configuración mínima de Supabase Storage. Render usa `/ready` como health check para fallar rápido si el deploy no puede conectarse a Supabase.

## 5. Advertencias importantes

- `SUPABASE_SERVICE_ROLE_KEY` solo va en Render. Nunca en la app móvil.
- El bucket `documents` debe ser privado.
- La API cifra el PDF antes de subirlo a Supabase Storage.
- La DB debe tener `vector(1536)`. Si cambias de modelo de embeddings, crea una migración antes de producción.
- El storage local queda solo para desarrollo. En deploy usa `STORAGE_BACKEND=supabase`.

## 6. GitHub Actions: deploy automático por push

Este repo incluye `.github/workflows/supabase-deploy.yml`.

Cuando haces push a `main` o `master` y cambian archivos bajo `supabase/**` o scripts relacionados, GitHub Actions hace:

```txt
checkout
setup supabase cli
supabase link
supabase db push
opcional: smoke check de infraestructura
opcional: trigger de Render deploy hook
```

Configura estos secrets en GitHub:

```env
SUPABASE_ACCESS_TOKEN=<token de Supabase CLI>
SUPABASE_PROJECT_REF=<project-ref>
SUPABASE_DB_PASSWORD=<password de la DB remota>
SUPABASE_DB_URL=<connection string directa de PostgreSQL>
RUN_SUPABASE_SMOKE_TESTS=true
RENDER_DEPLOY_HOOK_URL=<deploy hook URL de Render>
```

Notas:

- `RENDER_DEPLOY_HOOK_URL` es opcional, pero recomendado si quieres que el push dispare el deploy de Render después de preparar Supabase.
- `SUPABASE_DB_URL` debe ser conexión directa cuando sea posible. El workflow evita usar URLs de pooler para migraciones si detecta `pooler.` o puerto `6543`.
- Render Free no soporta `preDeployCommand`, así que este proyecto ejecuta `alembic upgrade head` dentro del `buildCommand`. GitHub Actions solo prepara infraestructura Supabase.

También existe `.github/workflows/ci.yml`, que en cada PR/push valida:

```txt
pip install
compileall
bash -n scripts
alembic upgrade head --sql
smoke test SQLite
```
