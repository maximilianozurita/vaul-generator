# API

Base URL: `http://localhost:8000` (default local). In Docker: `http://vault-generator:8000` from other containers.

All request and response bodies are JSON. The API is documented interactively at `/docs` (Swagger UI) when the server is running.

---

## Health

### GET /health

Returns service status and version.

**Response**
```json
{"status": "ok", "version": "1.0.0"}
```

---

## Inbox

### POST /inbox

Save a raw message to the inbox.

**Request**
```json
{
  "content": "La atención en transformers permite relacionar tokens distantes",
  "source": "telegram",
  "metadata": {}
}
```

`source` must be `"telegram"` or `"api"`.

**Response**
```json
{"inbox_id": 42}
```

---

### GET /inbox/unprocessed?limit=20

Returns unprocessed inbox items.

**Response**
```json
{
  "items": [
    {
      "id": 42,
      "content": "...",
      "source": "telegram",
      "timestamp": "2026-06-09T18:00:00",
      "processed": 0,
      "metadata": {}
    }
  ]
}
```

---

### POST /inbox/{inbox_id}/mark-processed

Mark an inbox item as processed.

**Response** `{"ok": true}`

---

### POST /inbox/{inbox_id}/mark-error

Mark an inbox item as failed with an error message.

**Query param**: `detail` (string, optional)

**Response** `{"ok": true}`

---

## Notes

### GET /notes/pending-embedding

Returns notes that have been approved (have a `vault_path`) but not yet embedded into ChromaDB.

**Response**
```json
{"items": [{"id": 7, "vault_path": "Tech/IA/Transformers.md"}]}
```

---

### POST /notes/{note_id}/mark-embedded

Mark a note as embedded.

**Response** `{"ok": true}`

---

### POST /notes/{note_id}/set-vault-path

Update the vault path of a note after approval.

**Query param**: `vault_path` (string, required)

**Response** `{"ok": true}`

---

## Classification

### POST /classify/

Classify raw text using the LLM. Returns structured metadata without generating a file.

**Request**
```json
{
  "content": "La atención en transformers permite relacionar tokens distantes",
  "source": "api"
}
```

Text can start with a prefix (`/concepto`, `/journal`, `/proyecto`, `/investigar`) to force the `tipo`.

**Response**
```json
{
  "tipo": "concepto",
  "nombre": "Mecanismo de Atención en Transformers",
  "area": "Tech/IA",
  "tags": ["transformers", "attention", "nlp"],
  "related": ["Arquitectura Transformer", "BERT"],
  "resumen": "El mecanismo de atención permite a los transformers relacionar tokens distantes en una secuencia.",
  "fuente": "api",
  "raw_input": "La atención en transformers..."
}
```

---

## Markdown generation

### POST /generate-md/

Generate a Markdown note from a `ClassifyResult`. Runs deduplication first.

**Request**
```json
{
  "classify_result": { ...ClassifyResult... },
  "inbox_id": 42
}
```

**Response**
```json
{
  "action": "created",
  "nombre": "Mecanismo de Atención en Transformers",
  "tipo": "concepto",
  "area": "Tech/IA",
  "review_path": "/path/to/_review/Tech/IA/Mecanismo de Atención en Transformers.md",
  "note_id": 7,
  "existing_path": null
}
```

`action` is one of:
- `"created"` — new note written to `_review/`
- `"appended"` — `{nombre}_append.md` patch written to `_review/`; `existing_path` contains the matched note's path
- `"exists"` — `investigacion` duplicate detected; no file written; `existing_path` set

---

## Review

### GET /review/pending

List all `.md` files in `_review/` awaiting approval.

**Response**
```json
{
  "total": 3,
  "files": [
    {
      "nombre": "Mecanismo de Atención en Transformers",
      "area": "Tech/IA",
      "path": "/path/to/_review/Tech/IA/...",
      "is_append": false
    }
  ]
}
```

---

### POST /review/approve

Move a note from `_review/` to the vault. Updates the `notes` table with `vault_path`. Returns 404 if the note is not found, 409 if multiple matches exist.

**Request**
```json
{"nombre": "Mecanismo de Atención en Transformers"}
```

**Response**
```json
{
  "ok": true,
  "vault_path": "Tech/IA/Mecanismo de Atención en Transformers.md",
  "message": "✓ 'Mecanismo de Atención en Transformers' movida al vault."
}
```

---

## Chunking

### POST /generate-chunks/

Chunk an approved note file.

**Request**
```json
{
  "vault_path": "Tech/IA/Mecanismo de Atención en Transformers.md",
  "note_id": 7
}
```

**Response**
```json
{
  "chunks": [
    {
      "id": "uuid",
      "tipo": "concepto",
      "concepto": "Mecanismo de Atención en Transformers",
      "seccion": "Introducción",
      "texto": "Nota: Mecanismo de Atención en Transformers. Sección: Introducción.\n\n...",
      "relaciones": ["Arquitectura Transformer"],
      "tags": ["transformers", "attention"],
      "fuente": "Tech/IA/Mecanismo de Atención en Transformers.md",
      "note_id": 7
    }
  ],
  "count": 4
}
```

---

## Embeddings

### POST /generate-embeddings/

Embed a list of chunks into ChromaDB and SQLite. Deletes existing chunks for the same file first (idempotent).

**Request**
```json
{
  "chunks": [...],
  "note_id": 7
}
```

**Response**
```json
{"embedded": 4}
```

---

## Search and RAG

### POST /search/

Semantic search — returns raw chunks without LLM synthesis.

**Request**
```json
{
  "query": "cómo funciona la atención en transformers",
  "top_k": 5,
  "filter_tipo": "concepto"
}
```

`filter_tipo` is optional. Valid values: `concepto`, `journal`, `proyecto`, `investigacion`.

**Response**
```json
{
  "chunks": [
    {
      "chunk_id": "uuid",
      "concepto": "Mecanismo de Atención en Transformers",
      "seccion": "Introducción",
      "texto": "...",
      "fuente": "Tech/IA/...",
      "score": 0.2341,
      "tags": ["transformers"],
      "relaciones": ["BERT"]
    }
  ]
}
```

Lower `score` = more similar. Scores are L2 distances from normalized embeddings.

---

### POST /answer/

Generate an LLM answer from a pre-retrieved chunk list.

**Request**
```json
{
  "query": "cómo funciona la atención en transformers",
  "chunks": [...]
}
```

**Response**
```json
{
  "answer": "El mecanismo de atención calcula pesos de similitud...",
  "sources": ["Tech/IA/Mecanismo de Atención en Transformers.md"]
}
```

---

### POST /query/

Combined endpoint: search + answer in one call.

**Request**
```json
{
  "query": "cómo funciona la atención en transformers",
  "top_k": 5,
  "filter_tipo": null
}
```

**Response**
```json
{
  "answer": "El mecanismo de atención...",
  "sources": ["Tech/IA/..."],
  "chunks": [...]
}
```

---

## Import

### POST /import

Process all Markdown files in `_import/` through the classify → generate-md pipeline.

**Response**
```json
{
  "processed": 3,
  "results": [
    {"file": "nota1.md", "action": "created", "nombre": "..."},
    {"file": "nota2.md", "action": "appended", "nombre": "..."}
  ]
}
```

---

## URL ingestion

### POST /ingest-url/

Extract transcript from a YouTube URL, classify as `investigacion`, generate a note.

**Request**
```json
{"url": "https://www.youtube.com/watch?v=abc123", "fuente": "telegram"}
```

**Response**: same shape as `/generate-md/` response.

---

## Projects

### GET /projects

List all project notes from the vault and `_review/`.

**Response**
```json
[
  {
    "nombre": "vault-generator",
    "area": "Proyectos",
    "path": "Proyectos/vault-generator.md",
    "source": "vault"
  }
]
```

---

### GET /projects/tasks?project_path=Proyectos/vault-generator.md

Get pending tasks (unchecked `- [ ]` items) from a project note.

**Response**
```json
{"tasks": ["Agregar documentación", "Configurar CI"]}
```

---

### POST /projects/tasks/add

Add a task to a project note.

**Request**
```json
{"project_path": "Proyectos/vault-generator.md", "task": "Agregar documentación"}
```

**Response** `{"ok": true}`

---

## Todos / Media / Libros

All three follow the same pattern.

### GET /todo — GET /media — GET /libros

**Response example** (`/todo`):
```json
{
  "todos": [
    {"index": 1, "text": "Revisar notas de ayer"},
    {"index": 2, "text": "Actualizar README"}
  ],
  "total": 2
}
```

For `/media` and `/libros` the key is `"items"` instead of `"todos"`.

---

### POST /todo — POST /media — POST /libros

Add an item.

**Request** `{"text": "Revisar notas de ayer"}`

**Response** `{"ok": true, "text": "..."}`

---

### POST /todo/done — POST /media/done — POST /libros/done

Mark an item as completed by 1-based index.

**Request** `{"index": 1}`

**Response** `{"ok": true}` or `{"ok": false}` if index not found.

---

## Prompts

### GET /prompt

Returns the content of `prompts/chat_import_template.txt` — the template shown to users by the `/prompt` Telegram command.

**Response**
```json
{"template": "...template text..."}
```

---

## Error handling

All endpoints return standard HTTP status codes:

| Code | Meaning |
|---|---|
| 200 | Success |
| 404 | Resource not found (e.g., note name not in `_review/`) |
| 409 | Conflict (e.g., multiple notes match the same name) |
| 422 | Validation error (invalid source, missing required field) |
| 500 | Internal error — detail contains the exception message |

Errors from LLM calls or file system operations propagate as 500 with the exception message in `detail`.
