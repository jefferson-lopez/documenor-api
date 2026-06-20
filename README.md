# Documenor API

API FastAPI para guardar documentos, metadata, texto OCR y embeddings generados por la app móvil.

## Qué hace

- Usuarios y autenticación JWT.
- Clave de cifrado por usuario protegida con `MASTER_KEY` del servidor.
- Documentos con metadata sensible cifrada con AES-256-GCM.
- Texto OCR cifrado.
- Chunks cifrados + embeddings para búsqueda vectorial.
- Búsqueda normal limitada a campos no sensibles y tags.

## Qué NO hace

- Tomar fotos.
- Convertir fotos a PDF.
- OCR.
- IA.
- Generar metadata.
- Generar embeddings.
- Chat con IA.

Eso corresponde a la app móvil.

## Instalación local

```bash
python3 -m pip install -r requirements.txt
cp .env.example .env
python3 -c "from app.core.crypto import generate_master_key; print(generate_master_key())"
```

Copia el valor generado en `MASTER_KEY` dentro de `.env`. Para desarrollo rápido puedes dejar SQLite. Para el siguiente paso serio usa PostgreSQL con pgvector.

## PostgreSQL + pgvector + Alembic

Levanta PostgreSQL con la extensión `vector`:

```bash
docker compose up -d postgres
```

Configura `.env` para usar PostgreSQL:

```env
DATABASE_URL=postgresql+psycopg://documenor:documenor@localhost:5432/documenor
EMBEDDING_DIMENSIONS=1536
AUTO_CREATE_SQLITE_TABLES=false
```

Ejecuta migraciones:

```bash
alembic upgrade head
```

Regla importante: en PostgreSQL la estructura de tablas pertenece a Alembic. La dimensión del embedding queda fijada en la migración inicial como `vector(1536)`; si cambias de modelo a 3072 dimensiones, cambia la migración antes de crear la base. `create_all()` queda solo para SQLite local. Esto evita el error de principiante de tener dos fuentes de verdad para el esquema.

## Ejecutar

```bash
uvicorn main:app --reload
```

Documentación interactiva:

```txt
http://127.0.0.1:8000/docs
```

## Endpoints principales

### Auth

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/logout`
- `POST /auth/refresh`
- `GET /auth/me`

### Documentos

- `POST /documents`
- `GET /documents`
- `GET /documents/{document_id}`
- `PATCH /documents/{document_id}`
- `DELETE /documents/{document_id}`
- `GET /documents/{document_id}/file`
- `GET /documents/{document_id}/text`
- `POST /documents/{document_id}/chunks`

### Búsqueda

- `GET /search?q=...`
- `POST /search/vector`

### Categorías

- `GET /categories`
- `POST /categories`

## Nota de arquitectura

Este MVP corre con SQLite para desarrollo local, pero PostgreSQL + pgvector ya está soportado mediante Alembic. En SQLite los embeddings se guardan como JSON para permitir smoke tests sin servidor; en PostgreSQL se guardan como tipo nativo `vector(1536)` con índice HNSW de similitud coseno. No vendas esta versión como “ni nosotros podemos leer tus documentos”: la arquitectura usa `MASTER_KEY` del servidor, así que el mensaje correcto es: “tus documentos están cifrados en reposo con claves separadas por usuario”.

## Deploy recomendado: Render + Supabase

Para producción usa:

```txt
Render Web Service -> FastAPI
Supabase Postgres -> PostgreSQL + pgvector
Supabase Storage -> PDFs cifrados
```

La guía completa está en [`DEPLOY_RENDER_SUPABASE.md`](./DEPLOY_RENDER_SUPABASE.md). La infraestructura Supabase se prepara con `./scripts/setup_supabase.sh <project-ref>`.

Puntos críticos:

- La app acepta `postgresql://` de Supabase/Render y lo normaliza a `postgresql+psycopg://`.

- `STORAGE_BACKEND=supabase` en Render.
- `SUPABASE_SERVICE_ROLE_KEY` solo en el servidor, nunca en la app móvil.
- El bucket `documents` debe ser privado.
- Render Free ejecuta `alembic upgrade head` dentro del build antes de arrancar la API y usa `/ready` para verificar conexión a DB/Supabase.
