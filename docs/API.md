# Documentación de la API — DevBlog CMS

API REST del portafolio de Miguel Trejo, Full Stack Developer, construida con FastAPI, SQLAlchemy y PostgreSQL.

| Dato | Valor |
| --- | --- |
| Versión | 3.0.0 |
| URL base local | `http://localhost:8000` |
| Prefijo de los recursos | `/api` |
| Formato | JSON (UTF-8) |
| Autenticación | `X-API-Key` para escrituras de posts/landing y gestión de mensajes; ver [Seguridad](#seguridad) |
| Documentación interactiva | `http://localhost:8000/docs` (Swagger UI) y `http://localhost:8000/redoc` |
| Especificación OpenAPI | [`openapi.json`](./openapi.json) en esta carpeta, o `GET /openapi.json` con el servidor en marcha |

## Índice

1. [Convenciones](#convenciones)
2. [Resumen de endpoints](#resumen-de-endpoints)
3. [Estado del servicio](#estado-del-servicio)
4. [Dev-Blog: publicaciones](#dev-blog-publicaciones)
5. [Landing Page](#landing-page)
6. [Bandeja de Mensajes](#bandeja-de-mensajes-contacto)
7. [Actividad y Estadísticas](#actividad-y-estadísticas)
8. [Modelo de datos](#modelo-de-datos)
9. [Seguridad](#seguridad)

## Convenciones

- **Cuerpos de petición**: JSON con `Content-Type: application/json`.
- **Campos opcionales**: si un campo con valor por defecto no se envía, la API usa ese valor.
- **`PUT` reemplaza el recurso completo**: los campos que no se envían vuelven a su valor por defecto. Para editar, envía el objeto completo.
- **Fechas**: ISO 8601 con zona horaria, por ejemplo `2026-12-03T18:20:11.512431+00:00`.
- **Orden de los listados**: publicaciones, mensajes e historial de actividad, del más reciente al más antiguo.

### Códigos de respuesta

| Código | Significado |
| --- | --- |
| `200 OK` | Lectura, edición o eliminación correcta. |
| `201 Created` | Recurso creado (`POST /api/posts`, `POST /api/contact`, `POST /api/activity`). |
| `404 Not Found` | El identificador no existe. |
| `422 Unprocessable Entity` | El cuerpo no cumple el contrato (falta un campo, tipo incorrecto o valor fuera de rango). |
| `401 Unauthorized` | Falta una clave válida en `X-API-Key` para una escritura protegida. |
| `503 Service Unavailable` | La clave `CMS_API_KEY` no está configurada en el servidor; las escrituras protegidas fallan de forma cerrada. |
| `500 Internal Server Error` | Error inesperado, normalmente la base de datos no está disponible. |

### Formato de error

Los errores de negocio devuelven un objeto con `detail` como texto:

```json
{ "detail": "Publicacion no encontrada" }
```

Los errores de validación de FastAPI devuelven `detail` como lista, indicando el campo:

```json
{
  "detail": [
    {
      "type": "literal_error",
      "loc": ["body", "status"],
      "msg": "Input should be 'draft' or 'published'",
      "input": "archived"
    }
  ]
}
```

## Resumen de endpoints

18 endpoints, agrupados por módulo. Las escrituras de posts/landing y la gestión de la bandeja de contacto requieren `X-API-Key`; `POST /api/contact`, `POST /api/activity` y la generación estática son públicos.

| Método | Ruta | Descripción | Éxito |
| --- | --- | --- | --- |
| `GET` | `/` | Estado del servicio | 200 |
| `GET` | `/api/posts` | Lista publicaciones (filtro opcional por estado) | 200 |
| `GET` | `/api/posts/{post_id}` | Obtiene una publicación | 200 |
| `POST` | `/api/posts` | Crea una publicación (borrador o publicada) | 201 |
| `PUT` | `/api/posts/{post_id}` | Reemplaza una publicación | 200 |
| `DELETE` | `/api/posts/{post_id}` | Elimina una publicación | 200 |
| `GET` | `/api/landing` | Lee la configuración de la Landing | 200 |
| `PUT` | `/api/landing` | Guarda la configuración de la Landing | 200 |
| `GET` | `/api/static/landing` | Genera HTML estático de la Landing | 200 |
| `GET` | `/api/static/blog` | Genera HTML estático de los artículos publicados | 200 |
| `GET` | `/api/static/posts/{post_id}` | Genera HTML estático de una publicación | 200 |
| `GET` | `/api/static/export-zip` | Descarga el sitio estático completo en ZIP | 200 |
| `POST` | `/api/contact` | Recibe un mensaje público de contacto | 201 |
| `GET` | `/api/contact` | Lista mensajes; requiere `X-API-Key` | 200 |
| `PATCH` | `/api/contact/{message_id}` | Actualiza el estado; requiere `X-API-Key` | 200 |
| `DELETE` | `/api/contact/{message_id}` | Elimina un mensaje; requiere `X-API-Key` | 200 |
| `POST` | `/api/activity` | Registra un evento de actividad | 201 |
| `GET` | `/api/metrics` | Devuelve las estadísticas del CMS | 200 |

## Estado del servicio

### `GET /`

Comprueba que la API está en marcha. No consulta la base de datos.

```bash
curl http://localhost:8000/
```

```json
{ "status": "ok", "service": "DevBlog CMS API" }
```

## Dev-Blog: publicaciones

Una publicación tiene dos estados:

- **`draft` (borrador)**: solo se ve en el CMS (`/admin`).
- **`published` (publicada)**: aparece en el blog público (`/blog`), que consulta `GET /api/posts?status=published`.

Al crear o editar, el estado lo decide el botón del editor: `Guardar borrador` envía `draft` y `Publicar` envía `published`. Si no se envía `status`, la API usa `published`.

### Objeto `Post`

| Campo | Tipo | Obligatorio | Por defecto | Descripción |
| --- | --- | --- | --- | --- |
| `id` | entero | solo respuesta | — | Identificador asignado por la base de datos. |
| `title` | texto | sí | — | Título (máx. 255 caracteres en la base de datos). |
| `status` | `"draft"` \| `"published"` | no | `"published"` | Estado de la publicación. Cualquier otro valor devuelve 422. |
| `category` | texto | no | `"Desarrollo Full Stack"` | Categoría (máx. 120). |
| `tags` | lista de textos | no | `[]` | Etiquetas, sin `#`. |
| `author` | texto | no | `"Miguel Trejo"` | Autor (máx. 120). |
| `excerpt` | texto | sí | — | Resumen que se muestra en la tarjeta. |
| `content` | texto | sí | — | Contenido con marcadores de texto (encabezados, notas, código, `[imagen]:`, `[video]:`). |
| `blocks` | lista de objetos | no | `[]` | Contenido ya estructurado en bloques, generado por el editor a partir de `content`. |
| `created_at` | fecha | solo respuesta | — | Fecha de creación. |

Tipos de bloque que genera el editor a partir de `content`:

| Línea en `content` | Bloque |
| --- | --- |
| `## Título` | `{ "type": "h2", "text": "Título" }` |
| `### Subtítulo` | `{ "type": "h3", "text": "Subtítulo" }` |
| `> Nota` | `{ "type": "callout", "text": "Nota" }` |
| Bloque entre ```` ``` ```` | `{ "type": "code", "code": "…" }` |
| `[imagen]: https://…` | `{ "type": "image", "url": "https://…" }` |
| `[video]: https://…` | `{ "type": "video", "url": "https://…" }` |
| Cualquier otra línea con texto | `{ "type": "paragraph", "text": "…" }` |

### `GET /api/posts`

Lista las publicaciones, de la más reciente a la más antigua.

| Parámetro de consulta | Tipo | Descripción |
| --- | --- | --- |
| `status` | `draft` \| `published` | Opcional. Filtra por estado. Un valor distinto devuelve una lista vacía (no un error). |

```bash
curl "http://localhost:8000/api/posts?status=published"
```

```json
[
  {
    "id": 12,
    "title": "Cómo organicé el CMS en módulos",
    "status": "published",
    "category": "Desarrollo Full Stack",
    "tags": ["fastapi", "arquitectura"],
    "author": "Miguel Trejo",
    "excerpt": "Resumen del proceso de modularización.",
    "content": "## Contexto\nEl proyecto creció…",
    "blocks": [
      { "type": "h2", "text": "Contexto" },
      { "type": "paragraph", "text": "El proyecto creció…" }
    ],
    "created_at": "2026-12-01T22:14:05.120931+00:00"
  }
]
```

### `GET /api/posts/{post_id}`

Devuelve una publicación por su `id`, en cualquier estado.

- **200**: objeto `Post`.
- **404**: `{ "detail": "Publicacion no encontrada" }`.

### `POST /api/posts`

Crea una publicación. Para guardar un borrador, envía `"status": "draft"`.

```bash
curl -X POST http://localhost:8000/api/posts \
  -H "X-API-Key: <CMS_API_KEY>" \
  -H "Content-Type: application/json" \
  -d '{
        "title": "Borrador de prueba",
        "status": "draft",
        "tags": ["notas"],
        "excerpt": "Resumen corto.",
        "content": "Primer párrafo del artículo."
      }'
```

- **201**: el objeto `Post` creado, con `id` y `created_at`.
- **422**: falta `title`, `excerpt` o `content`, o `status` no es `draft`/`published`.
- **401 / 503**: clave ausente/incorrecta o no configurada en el servidor.

### `PUT /api/posts/{post_id}`

Reemplaza el contenido de una publicación (mismo cuerpo que `POST`). Sirve también para cambiar el estado: enviar `"status": "published"` publica un borrador y `"status": "draft"` lo retira de `/blog`. `id` y `created_at` no cambian.

- **200**: el objeto `Post` actualizado.
- **404**: la publicación no existe.
- **422**: cuerpo inválido.

### `DELETE /api/posts/{post_id}`

Elimina una publicación.

- **200**: `{ "message": "Publicacion #12 eliminada correctamente" }`.
- **404**: la publicación no existe.

## Landing Page

La configuración de la página de inicio se guarda como un único objeto JSON en la tabla `cms_settings`.

### `GET /api/landing`

Devuelve la configuración guardada. Si todavía no se ha guardado ninguna, devuelve la configuración por defecto.

La cabecera de respuesta **`X-CMS-Config-Default`** indica el origen:

- `true`: son los valores por defecto (nada guardado aún).
- `false`: es la configuración guardada en la base de datos.

La cabecera está expuesta por CORS para que el navegador pueda leerla.

Claves de la configuración por defecto:

| Bloque | Claves |
| --- | --- |
| Portada | `heroBadge`, `heroTitle`, `heroSubtitle`, `ctaText`, `ctaHref`, `secondaryCtaText`, `secondaryCtaHref` |
| Sobre mí | `aboutEyebrow`, `aboutHeading`, `aboutItems` (lista) |
| Conocimientos y herramientas | `stackEyebrow`, `stackHeading`, `stackItems` (lista) |
| Publicaciones | `blogEyebrow`, `blogCardTitle`, `blogCardBody`, `blogCardCta` |
| Contacto | `contactEyebrow`, `contactHeading`, `contactBody`, `contactCtaText`, `contactHref` |

### `PUT /api/landing`

Guarda la configuración completa. El objeto va dentro de la propiedad `config`.

```bash
curl -X PUT http://localhost:8000/api/landing \
  -H "X-API-Key: <CMS_API_KEY>" \
  -H "Content-Type: application/json" \
  -d '{
    "config": {
      "heroBadge": "DESARROLLADOR FULL STACK · NEXT.JS · FASTAPI",
      "heroTitle": "Miguel Trejo | Full Stack Developer",
      "heroSubtitle": "Desarrollador Full Stack con enfoque en Next.js, FastAPI, Java, Kotlin y PostgreSQL.",
      "ctaText": "Explorar Dev-Blog ->",
      "ctaHref": "/blog",
      "secondaryCtaText": "Contactar",
      "secondaryCtaHref": "#contacto",
      "aboutEyebrow": "01 / SOBRE MÍ",
      "aboutHeading": "Desarrollo de software Full Stack",
      "aboutItems": [
        { "id": 1, "title": "Desarrollo Full Stack", "body": "Aplicaciones web con Next.js y FastAPI." },
        { "id": 2, "title": "Tecnologías y datos", "body": "Servicios y soluciones con Java, Kotlin y PostgreSQL." }
      ],
      "stackEyebrow": "02 / STACK TÉCNICO",
      "stackHeading": "Tecnologías principales",
      "stackItems": [
        { "id": 1, "title": "Frontend", "body": "Desarrollo de interfaces web.", "techs": ["Next.js"] },
        { "id": 2, "title": "Backend y datos", "body": "APIs y persistencia.", "techs": ["FastAPI", "Java", "Kotlin", "PostgreSQL"] }
      ],
      "blogEyebrow": "03 / PUBLICACIONES TÉCNICAS",
      "blogCardTitle": "Casos de Estudio & Dev-Blog",
      "blogCardBody": "Artículos técnicos sobre desarrollo Full Stack, APIs y bases de datos.",
      "blogCardCta": "Ir al Dev-Blog ->",
      "contactEyebrow": "04 / CONTACTO",
      "contactHeading": "Construyamos algo juntos",
      "contactBody": "Escríbeme para conversar sobre soluciones Full Stack.",
      "contactCtaText": "Enviar Correo Electrónico",
      "contactHref": "mailto:henri.miguel.trejo@gmail.com"
    }
  }'
```

- **200**: devuelve el objeto `config` guardado.
- **422**: falta una clave requerida o una forma anidada no válida.
- **401 / 503**: clave ausente/incorrecta o no configurada en el servidor.

El cuerpo debe incluir todas las claves conocidas del objeto completo (puedes obtenerlo con `GET /api/landing` y editarlo antes del `PUT`). Se aceptan y persisten también claves adicionales en el objeto `config` para dar compatibilidad con los campos del portafolio y futuras extensiones. Las formas de `aboutItems` y `stackItems` siguen validándose; no se aceptan configuraciones parciales.

## Generador de sitio estático

Los endpoints públicos `/api/static` generan HTML autocontenido en memoria, sin escribir archivos en el servidor. El contenido dinámico se escapa como texto HTML y los enlaces solo aceptan URL HTTP(S) o rutas relativas seguras.

### `GET /api/static/landing`

Genera la landing a partir de la configuración guardada (o de los valores por defecto si aún no existe). Soporta `profileImage` como URL o imagen `data:image/...;base64,...`; muestra biografía, habilidades (`skills` o `stackItems`), proyectos y certificados cuando están configurados.

El parámetro opcional `download=true` descarga el archivo como `landing.html`.

### `GET /api/static/blog`

Genera el índice de publicaciones publicadas, ordenadas por fecha más reciente, con enlaces relativos a `posts/post-{id}.html`. `download=true` descarga `blog.html`.

### `GET /api/static/posts/{post_id}`

Genera el HTML de una publicación por su ID. Los bloques estructurados del editor se representan como contenido HTML seguro. Si no existen bloques, se formatean los encabezados, notas y bloques de código del texto. Devuelve `404` con `{ "detail": "Artículo no encontrado" }` si el ID no existe. `download=true` descarga `post-{post_id}.html`.

### `GET /api/static/export-zip`

Descarga `devblog-static-site.zip`, generado en memoria, con `index.html`, `blog.html` y una página bajo `posts/` por cada publicación publicada.

## Bandeja de Mensajes (Contacto)

Los mensajes recibidos se guardan en la tabla `contact_messages`. El envío es público; listar, cambiar estados y eliminar mensajes requiere `X-API-Key`.

### Objeto `ContactMessage`

| Campo | Tipo | Obligatorio | Descripción |
| --- | --- | --- | --- |
| `id` | entero | solo respuesta | Identificador asignado por la base de datos. |
| `name` | texto (máx. 160) | sí | Nombre de quien contacta. |
| `email` | texto (máx. 255) | sí | Correo de respuesta. |
| `message` | texto | sí | Contenido del mensaje. |
| `status` | `"pending"` \| `"read"` | solo respuesta | Estado de lectura; por defecto `"pending"`. |
| `created_at` | fecha | solo respuesta | Fecha de recepción en ISO 8601. |

### `POST /api/contact`

Recibe un mensaje sin requerir API key.

```bash
curl -X POST http://localhost:8000/api/contact \
  -H "Content-Type: application/json" \
  -d '{ "name": "Pat", "email": "pat@example.com", "message": "Hola, quisiera más información." }'
```

- **201**: devuelve el mensaje creado, con `id`, `status: "pending"` y `created_at`.
- **422**: falta un campo requerido o excede su longitud máxima.

### `GET /api/contact`

Lista todos los mensajes del más reciente al más antiguo. Requiere `X-API-Key`.

| Parámetro | Tipo | Descripción |
| --- | --- | --- |
| `status` | `"pending"` \| `"read"` | Filtro opcional por estado. |

### `PATCH /api/contact/{message_id}`

Actualiza el estado de un mensaje. Requiere `X-API-Key`.

```json
{ "status": "read" }
```

- **200**: devuelve el mensaje actualizado.
- **404**: el mensaje no existe.
- **422**: el estado no es `"pending"` ni `"read"`.

### `DELETE /api/contact/{message_id}`

Elimina un mensaje. Requiere `X-API-Key`.

- **200**: devuelve un mensaje de confirmación.
- **404**: el mensaje no existe.

## Actividad y Estadísticas

### `POST /api/activity`

Registra un evento. El frontend lo usa para contar visitas y acciones del CMS.

| Campo | Tipo | Por defecto | Descripción |
| --- | --- | --- | --- |
| `event_name` | texto | `"navigation_view"` | Nombre del evento. |
| `target` | texto | `"/"` | Ruta o recurso afectado. |
| `meta` | objeto | `{}` | Datos adicionales libres. |

Eventos que envía el sistema actualmente: `navigation_view` (visitas a `/`, `/blog`, `/admin` y secciones del CMS), `create_post`, `update_post` y `update_landing`.

Se consideran **visitas de navegación** los eventos `navigation_view`, `navigate`, `page_view` y `open_post`.

```bash
curl -X POST http://localhost:8000/api/activity \
  -H "Content-Type: application/json" \
  -d '{ "event_name": "navigation_view", "target": "/blog" }'
```

- **201**: el evento registrado, con `id` y `created_at`.

### `GET /api/metrics`

Devuelve los indicadores del panel de Estadísticas, calculados en cada petición. Si la base de datos falla, responde con error y no con ceros.

```json
{
  "total_posts": 6,
  "published_posts": 4,
  "draft_posts": 2,
  "total_activities": 152,
  "navigation_views": 131,
  "top_pages": [
    { "route": "/blog", "visits": 58 },
    { "route": "/", "visits": 41 }
  ],
  "event_counts": [
    { "event_name": "navigation_view", "count": 131 },
    { "event_name": "update_post", "count": 9 }
  ],
  "recent_activity": [
    {
      "id": 152,
      "event_name": "navigation_view",
      "target": "/admin",
      "created_at": "2026-12-03T18:20:11.512431+00:00"
    }
  ]
}
```

| Campo | Descripción |
| --- | --- |
| `total_posts` | Publicaciones en cualquier estado. |
| `published_posts` / `draft_posts` | Publicaciones por estado. |
| `total_activities` | Eventos registrados. |
| `navigation_views` | Eventos que cuentan como visita. |
| `top_pages` | Hasta 8 rutas más visitadas, de mayor a menor. |
| `event_counts` | Hasta 8 tipos de evento más frecuentes. |
| `recent_activity` | Últimos 25 eventos, del más reciente al más antiguo. |

## Modelo de datos

Definido en [`database/schema.sql`](../database/schema.sql). Al arrancar, la API crea las tablas que no existan, pero no modifica tablas ya creadas. Para eso están las migraciones aditivas de [`database/migrations/`](../database/migrations/).

| Tabla | Contenido | Endpoints |
| --- | --- | --- |
| `posts` | Publicaciones del Dev-Blog (`status`: `draft`/`published`) | `/api/posts` |
| `cms_settings` | Configuración clave-valor en JSON; la Landing se guarda aquí | `/api/landing` |
| `activity_logs` | Eventos de actividad y navegación | `/api/activity`, `/api/metrics` |
| `contact_messages` | Mensajes de contacto y estado de lectura | `/api/contact` |

## Seguridad

- Configura `CMS_API_KEY` con una cadena aleatoria larga y secreta. Envíala en el encabezado `X-API-Key` en los `POST`/`PUT`/`DELETE` de `/api/posts` y `/api/landing`, y en `GET`/`PATCH`/`DELETE` de `/api/contact`. La comparación de claves es en tiempo constante. Una clave incorrecta o ausente devuelve 401; una clave no configurada en el servidor devuelve 503. `POST /api/contact`, las lecturas públicas de posts/landing y `POST /api/activity` no requieren clave.
- CORS se configura con `CORS_ORIGINS`, una lista separada por comas de orígenes exactos. El valor local predeterminado es `http://localhost:3000`; el comodín `*` se rechaza.
- `.env.example` contiene solo valores de ejemplo. Proporciona un `DATABASE_URL` real para el despliegue. El `.env` local está ignorado por Git y no debe publicarse.
