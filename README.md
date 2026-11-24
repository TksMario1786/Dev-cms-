# CMS API — Miguel Trejo | Full Stack Developer

API REST de Miguel Trejo, Full Stack Developer, para gestionar publicaciones, una Landing editable, mensajes de contacto y estadísticas.

Construida con **FastAPI**, **SQLAlchemy** y **PostgreSQL**, con arquitectura hexagonal por módulo.

- **Documentación de la API:** [docs/API.md](docs/API.md) · especificación [OpenAPI](docs/openapi.json) · Swagger UI en `http://localhost:8000/docs` con el servidor en marcha

## Módulos

| Módulo | Prefijo | Qué hace |
| --- | --- | --- |
| Dev-Blog (`posts`) | `/api/posts` | CRUD de artículos con estados `draft` (borrador) y `published` (publicado). |
| Landing Page (`landing`) | `/api/landing` | Lectura y guardado de la configuración de la página de inicio. |
| Contacto (`contact`) | `/api/contact` | Recepción y gestión de mensajes enviados desde el formulario de contacto. |
| Estadísticas (`activity`) | `/api/activity`, `/api/metrics` | Registro de eventos y métricas del CMS. |

En total hay 14 endpoints. La lista completa, con ejemplos, está en [docs/API.md](docs/API.md).

## Requisitos

- Python 3.12 (versión con la que se probó)
- PostgreSQL en ejecución, con un usuario que pueda crear bases de datos
- Git

## Puesta en marcha

Los comandos están escritos para **PowerShell en Windows**. Donde cambian en macOS/Linux se indica aparte.

### 1. Abrir el repositorio

```powershell
cd cms-api
```

Clona el repositorio publicado en tu cuenta de GitHub y abre su carpeta local.

### 2. Crear el entorno virtual e instalar dependencias

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

En macOS/Linux, activa el entorno con `source .venv/bin/activate`.

> Si PowerShell no permite ejecutar `Activate.ps1`, puedes saltarte la activación y usar `.\.venv\Scripts\python.exe` en lugar de `python` en todos los comandos siguientes.

### 3. Crear la base de datos

Crea una base vacía llamada `cms_db`, por ejemplo desde `psql` o pgAdmin:

```sql
CREATE DATABASE cms_db;
```

Después aplica el esquema (opcional: la API crea las tablas al arrancar si no existen):

```powershell
psql -U postgres -d cms_db -f database/schema.sql
```

Si `psql` no está en el PATH, abre `database/schema.sql` en pgAdmin y ejecútalo sobre `cms_db`.

**Base de datos que ya existía:** aplica las migraciones de `database/migrations/` en orden (la API también crea tablas faltantes al iniciar):

```powershell
psql -U postgres -d cms_db -f database/migrations/20261203_contact_messages.sql
psql -U postgres -d cms_db -f database/migrations/20261203_profile_defaults.sql
psql -U postgres -d cms_db -f database/migrations/20261203_remove_legacy_sites.sql
```

### 4. Configurar las variables de entorno

```powershell
Copy-Item .env.example .env
```

En macOS/Linux: `cp .env.example .env`.

Edita `.env` y pon en `DATABASE_URL` tu usuario y contraseña reales de PostgreSQL. El archivo `.env` está en `.gitignore` y nunca debe subirse al repositorio.

| Variable | Obligatoria | Descripción |
| --- | --- | --- |
| `DATABASE_URL` | sí* | URL completa: `postgresql://usuario:contraseña@localhost:5432/cms_db` |
| `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME` | sí* | Alternativa por partes. Solo se usan si `DATABASE_URL` no está definida. |
| `CORS_ORIGINS` | no | Orígenes exactos del frontend, separados por coma. Por defecto `http://localhost:3000`; no se admite `*`. |
| `CMS_API_KEY` | sí para gestión | Clave secreta de `X-API-Key` para escribir posts/landing y consultar o gestionar mensajes de contacto. Sin configurar, esas operaciones responden 503. |

\* Basta con una de las dos formas. Para despliegues, configura una `DATABASE_URL` real proporcionada para tu PostgreSQL; el ejemplo contiene solo marcadores.

Genera una clave segura (por ejemplo, `python -c "import secrets; print(secrets.token_urlsafe(32))"`) y guárdala en `CMS_API_KEY`. El cliente de administración debe enviar esa misma clave en `X-API-Key`. No uses una clave de ejemplo en producción.

### 5. Arrancar la API

```powershell
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Comprobar que funciona

- `http://localhost:8000/` responde `{"status": "ok", "service": "DevBlog CMS API"}`.
- `http://localhost:8000/api/posts` responde `[]` en una base nueva.
- `http://localhost:8000/docs` muestra la documentación interactiva.

El frontend de administración se ejecuta por separado en `http://localhost:3000/admin`.

## Pruebas

Las pruebas usan `unittest` (biblioteca estándar) con repositorios en memoria. No necesitan base de datos:

```powershell
python -m unittest discover -s tests -t .
```

Incluyen pruebas de arquitectura (`tests/unit/test_architecture.py`), que verifican que `domain/` y `application/` no dependan de FastAPI, SQLAlchemy ni de la infraestructura.

## Estructura

```
app/
├── main.py            # Raíz de composición: CORS, manejadores de error y routers
├── config.py          # Lectura de variables de entorno
├── shared/            # Errores de dominio y conexión SQLAlchemy
├── posts/             # Dev-Blog
├── landing/           # Landing Page
├── contact/           # Bandeja de mensajes de contacto
└── activity/          # Actividad y métricas
database/
├── schema.sql         # Esquema completo para instalaciones nuevas
└── migrations/        # Migraciones aditivas para bases existentes
docs/
├── API.md             # Documentación de la API
└── openapi.json       # Especificación OpenAPI generada por FastAPI
tests/                 # Pruebas unitarias y de arquitectura
```

Cada módulo de `app/` sigue la arquitectura hexagonal:

- `domain/`: entidades puras, reglas y puertos (`typing.Protocol`), sin frameworks.
- `application/`: casos de uso, una clase por caso con un método `execute`.
- `infrastructure/`: modelos ORM, repositorios SQLAlchemy y el renderizador HTML.
- `api/`: esquemas Pydantic, dependencias y router de FastAPI.

Las dependencias van en un solo sentido: `api` → `application` → `domain` ← `infrastructure`.

## Seguridad

Las escrituras en `/api/posts` y `/api/landing`, y la lectura/gestión de `/api/contact`, requieren `X-API-Key`, configurada mediante `CMS_API_KEY`. El envío `POST /api/contact` y `POST /api/activity` son públicos. Si falta la clave, las operaciones protegidas responden 503. Usa HTTPS, protege los secretos y configura orígenes CORS exactos antes de exponer la API.

## Perfil

Miguel Trejo — Full Stack Developer. Tecnologías: Next.js, FastAPI, Java, Kotlin y PostgreSQL.
