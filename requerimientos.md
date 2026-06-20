# API de documentos inteligentes

La API será responsable de:

```txt
Usuarios
Autenticación
Guardar documentos
Guardar metadata
Guardar texto OCR
Guardar embeddings
Cifrar datos sensibles
Buscar documentos
Vector search
Controlar acceso por usuario
```

La API **no hará**:

```txt
Tomar fotos
Convertir fotos a PDF
OCR
IA
Generar metadata
Generar embeddings
Chat con IA
```

Eso lo hará la app móvil.

---

# Stack recomendado

```txt
Python 3.11+
FastAPI
PostgreSQL
pgvector
SQLAlchemy
Alembic
Pydantic
JWT
Argon2 o bcrypt
AES-256-GCM
S3 / Supabase Storage
Docker
```

---

# Base de datos

Usaría:

```txt
PostgreSQL + pgvector
```

Porque te permite guardar:

```txt
usuarios
documentos
metadata
texto OCR
embeddings
búsqueda vectorial
```

---

# Tablas principales

## users

```txt
id
email
password_hash
full_name
created_at
updated_at
```

---

## user_encryption_keys

```txt
id
user_id
encrypted_document_key
key_version
created_at
```

Esto guarda la clave del usuario cifrada con la `MASTER_KEY` del servidor.

---

## documents

```txt
id
user_id
title
description
summary
category
importance_level
document_date
issuer
amount
file_url
file_name
mime_type
file_size
status
created_at
updated_at
```

Campos sensibles como `title`, `description`, `summary`, `issuer`, etc. pueden guardarse cifrados.

---

## document_texts

```txt
id
document_id
user_id
ocr_text
created_at
```

Aquí guardas el texto extraído del documento.

---

## document_chunks

```txt
id
document_id
user_id
content
chunk_index
page_number
embedding
created_at
```

Aquí guardas pedazos del texto con su embedding.

---

## tags

```txt
id
user_id
name
created_at
```

---

## document_tags

```txt
document_id
tag_id
```

---

# Cifrado

Modelo recomendado:

```txt
Cada usuario tiene una document_key
Esa document_key cifra sus documentos
La document_key se guarda cifrada con una MASTER_KEY del servidor
```

Usar:

```txt
Passwords: Argon2 o bcrypt
Documentos: AES-256-GCM
Master key: variable de entorno segura
```

Ejemplo:

```txt
PDF → AES-256-GCM → PDF cifrado
OCR text → AES-256-GCM → texto cifrado
Metadata sensible → AES-256-GCM → metadata cifrada
```

Esto permite:

```txt
✓ Recuperar documentos si el usuario olvida contraseña
✓ Cifrar datos en reposo
✓ Usar una key diferente por usuario
✓ Mantener la API funcional
```

Pero no puedes venderlo como:

```txt
“Ni nosotros podemos leer tus documentos”
```

Mejor decir:

```txt
“Tus documentos están cifrados en reposo con claves separadas por usuario.”
```

---

# Rutas básicas

## Auth

```txt
POST /auth/register
POST /auth/login
POST /auth/logout
POST /auth/refresh
GET /auth/me
```

### POST /auth/register

Crea usuario y genera su `document_key`.

Recibe:

```json
{
  "email": "user@email.com",
  "password": "password",
  "full_name": "Jefferson"
}
```

Hace:

```txt
Crear password_hash
Crear document_key aleatoria
Cifrar document_key con MASTER_KEY
Guardar usuario
Guardar encrypted_document_key
```

---

### POST /auth/login

Recibe:

```json
{
  "email": "user@email.com",
  "password": "password"
}
```

Devuelve:

```json
{
  "access_token": "...",
  "refresh_token": "...",
  "user": {}
}
```

---

# Documentos

## POST /documents

Crea un documento.

Recibe:

```txt
PDF
title
description
summary
category
importance_level
document_date
issuer
amount
ocr_text
tags
chunks
embeddings
```

Hace:

```txt
Verificar usuario
Subir PDF cifrado a storage
Cifrar metadata sensible
Cifrar OCR text
Guardar documento
Guardar chunks
Guardar embeddings
Guardar tags
```

---

## GET /documents

Lista documentos del usuario.

Filtros:

```txt
category
tag
date_from
date_to
importance_level
q
limit
offset
```

Ejemplo:

```txt
GET /documents?category=Vehículo&limit=20
```

---

## GET /documents/{id}

Devuelve el detalle de un documento.

Hace:

```txt
Verificar que el documento sea del usuario
Descifrar metadata
Devolver datos
```

---

## PATCH /documents/{id}

Edita metadata manualmente.

Permite cambiar:

```txt
title
description
summary
category
importance_level
document_date
tags
```

---

## DELETE /documents/{id}

Elimina:

```txt
documento
texto OCR
chunks
embeddings
archivo en storage
tags relacionados si aplica
```

---

# Archivos

## GET /documents/{id}/file

Devuelve el PDF.

Hace:

```txt
Verificar usuario
Descargar PDF cifrado del storage
Descifrarlo
Devolver PDF
```

O puedes devolver una URL firmada temporal si manejas el descifrado de otra forma.

---

# Texto OCR

## GET /documents/{id}/text

Devuelve el texto extraído.

Hace:

```txt
Verificar usuario
Descifrar OCR text
Devolver texto
```

---

# Chunks y embeddings

## POST /documents/{id}/chunks

Guarda chunks generados desde el frontend.

Recibe:

```json
{
  "chunks": [
    {
      "content": "Cambio de aceite Toyota Corolla...",
      "page_number": 1,
      "chunk_index": 0,
      "embedding": [0.12, -0.45, 0.88]
    }
  ]
}
```

Hace:

```txt
Verificar usuario
Guardar content cifrado
Guardar embedding
Relacionar con documento
```

---

# Vector search

## POST /search/vector

Busca documentos parecidos por embeddings.

Recibe:

```json
{
  "embedding": [0.12, -0.45, 0.88],
  "limit": 5
}
```

Hace:

```txt
Buscar en pgvector
Filtrar solo documentos del usuario
Devolver documentos más parecidos
```

Devuelve:

```json
{
  "results": [
    {
      "document_id": "123",
      "title": "Cambio de aceite Toyota",
      "score": 0.91,
      "chunk": "Cambio de aceite realizado..."
    }
  ]
}
```

---

# Search normal

## GET /search

Búsqueda por texto y filtros.

```txt
GET /search?q=aceite&category=Vehículo
```

Busca en:

```txt
title
description
summary
category
tags
```

Ojo: si esos campos están cifrados, la búsqueda normal será limitada. Para búsqueda potente usa vector search.

---

# Categorías

## GET /categories

Devuelve categorías del usuario.

Categorías iniciales:

```txt
Vehículo
Salud
Migración
Trabajo
Impuestos
Banco
Casa
Garantías
Educación
Otros
```

---

## POST /categories

Crea categoría personalizada.

---

# Tags

```txt
GET /tags
POST /tags
DELETE /tags/{id}
```

---

# Estados del documento

```txt
created
uploaded
completed
failed
archived
```

Como la app hace OCR e IA, normalmente el documento llega ya procesado.

---

# Storage

Puedes usar:

```txt
Supabase Storage
AWS S3
Cloudflare R2
Backblaze B2
```

Ruta sugerida:

```txt
/users/{user_id}/documents/{document_id}/original.pdf.enc
```

Guardarías el PDF ya cifrado.

---

# Variables de entorno

```env
DATABASE_URL=
JWT_SECRET=
JWT_REFRESH_SECRET=
MASTER_KEY=
STORAGE_BUCKET=
STORAGE_ACCESS_KEY=
STORAGE_SECRET_KEY=
STORAGE_ENDPOINT=
MAX_UPLOAD_MB=25
APP_ENV=development
```

---

# Seguridad obligatoria

```txt
JWT access token
Refresh token
Password hash con Argon2/bcrypt
Rate limit
Validación de archivos
Límite de tamaño
Cifrado AES-256-GCM
HTTPS obligatorio
Documentos aislados por user_id
Storage privado
Logs sin datos sensibles
```

---

# Estructura del proyecto

```txt
app/
  main.py

  core/
    config.py
    security.py
    encryption.py

  db/
    session.py
    base.py

  models/
    user.py
    document.py
    tag.py
    encryption_key.py

  schemas/
    auth.py
    document.py
    search.py

  api/
    routes/
      auth.py
      documents.py
      search.py
      categories.py
      tags.py

  services/
    auth_service.py
    document_service.py
    encryption_service.py
    storage_service.py
    vector_service.py

  repositories/
    user_repository.py
    document_repository.py

  migrations/
```

---

# MVP mínimo de la API

Para empezar, construiría solo esto:

```txt
POST /auth/register
POST /auth/login
GET /auth/me

POST /documents
GET /documents
GET /documents/{id}
PATCH /documents/{id}
DELETE /documents/{id}

GET /documents/{id}/file
POST /search/vector
```

Con eso ya tienes una API real.

---

# Resumen simple

Tu API será:

```txt
Un backend seguro para guardar documentos digitales,
con usuarios, cifrado por usuario, storage privado,
metadata, texto OCR, embeddings y búsqueda vectorial.
```

La app hará:

```txt
Escanear, crear PDF, extraer texto, generar metadata,
crear embeddings y usar IA.
```

La API hará:

```txt
Guardar, cifrar, proteger, buscar y devolver documentos.
```
