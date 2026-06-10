# Documentación: vault_generator
> Generado automáticamente el 2026-05-16 desde el código fuente.

## Índice

- [Arquitectura General](#arquitectura-general)
- [Grafo de Dependencias](#grafo-de-dependencias)
- [API Routes](#api-routes)
- [Esquema de Base de Datos](#esquema-de-base-de-datos)
- [Flujos de Datos](#flujos-de-datos)
- [Deep Dive por Módulo](#deep-dive-por-módulo)

---

## Arquitectura General

```mermaid
graph TD
    Bot[🤖 Telegram Bot]
    CLI[💻 CLI / Scripts]
    API[⚡ FastAPI Server]
    LLM[🧠 LLM / Gemini / OpenRouter]
    RAG[🔍 RAG Service]
    ChromaDB[(ChromaDB)]
    SQLite[(SQLite)]
    Vault[📁 Obsidian Vault]

    Bot -->|HTTP POST| API
    CLI -->|HTTP / directo| API
    API --> LLM
    API --> RAG
    RAG --> ChromaDB
    API --> SQLite
    API --> Vault
    LLM -->|respuesta| API
```

---

## Grafo de Dependencias

Cada flecha `A → B` significa que el módulo `A` importa desde `B`.

```mermaid
graph LR
    subgraph root
        api[api]
        core[core]
    end
    subgraph api
        api_routers[routers]
        api_routers_answer[answer]
        api_routers_classify[classify]
        api_routers_generate_chunks[generate_chunks]
        api_routers_generate_embeddings[generate_embeddings]
        api_routers_generate_md[generate_md]
        api_routers_import_run[import_run]
        api_routers_inbox[inbox]
        api_routers_ingest_url[ingest_url]
        api_routers_libros[libros]
        api_routers_media[media]
        api_routers_projects[projects]
        api_routers_prompts[prompts]
        api_routers_query[query]
        api_routers_review[review]
        api_routers_search[search]
        api_routers_todos[todos]
        api_server[server]
    end
    subgraph core
        core_chunker[chunker]
        core_classify[classify]
        core_config[config]
        core_db[db]
        core_embeddings[embeddings]
        core_frontmatter[frontmatter]
        core_libros[libros]
        core_llm[llm]
        core_logger[logger]
        core_md_generator[md_generator]
        core_media[media]
        core_rag[rag]
        core_todo[todo]
        core_url_loader[url_loader]
    end
    subgraph scripts
        scripts_approve_note[approve_note]
        scripts_import_drop[import_drop]
        scripts_import_tasks[import_tasks]
        scripts_process_unprocessed[process_unprocessed]
        scripts_search[search]
        scripts_telegram_bot[telegram_bot]
        scripts_vault_sync[vault_sync]
    end

    api_routers_answer --> core_rag
    api_routers_classify --> core_classify
    api_routers_generate_chunks --> core_chunker
    api_routers_generate_chunks --> core_config
    api_routers_generate_embeddings --> core_embeddings
    api_routers_generate_md --> core_classify
    api_routers_generate_md --> core_md_generator
    api_routers_import_run --> core_classify
    api_routers_import_run --> core_config
    api_routers_import_run --> core_db
    api_routers_import_run --> core_logger
    api_routers_import_run --> core_md_generator
    api_routers_inbox --> core_db
    api_routers_ingest_url --> core_classify
    api_routers_ingest_url --> core_db
    api_routers_ingest_url --> core_logger
    api_routers_ingest_url --> core_md_generator
    api_routers_ingest_url --> core_url_loader
    api_routers_libros --> core_libros
    api_routers_libros --> core_logger
    api_routers_media --> core_logger
    api_routers_media --> core_media
    api_routers_projects --> core_config
    api_routers_projects --> core_db
    api_routers_projects --> core_frontmatter
    api_routers_query --> core_rag
    api_routers_review --> core_config
    api_routers_review --> core_db
    api_routers_review --> core_logger
    api_routers_search --> core_rag
    api_routers_todos --> core_logger
    api_routers_todos --> core_todo
    api_server --> api_routers
    api_server --> core_config
    api_server --> core_db
    api_server --> core_embeddings
    api_server --> core_logger
    core_classify --> core_llm
    core_classify --> core_logger
    core_embeddings --> core
    core_embeddings --> core_config
    core_embeddings --> core_logger
    core_libros --> core_config
    core_llm --> core_config
    core_md_generator --> core_classify
    core_md_generator --> core_config
    core_md_generator --> core_db
    core_md_generator --> core_frontmatter
    core_md_generator --> core_llm
    core_md_generator --> core_logger
    core_md_generator --> core_rag
    core_media --> core_config
    core_rag --> core_embeddings
    core_rag --> core_llm
    core_rag --> core_logger
    core_todo --> core_config
    scripts_approve_note --> core_config
    scripts_approve_note --> core_db
    scripts_import_drop --> core_classify
    scripts_import_drop --> core_config
    scripts_import_drop --> core_db
    scripts_import_drop --> core_logger
    scripts_import_drop --> core_md_generator
    scripts_import_tasks --> core_chunker
    scripts_import_tasks --> core_config
    scripts_import_tasks --> core_db
    scripts_import_tasks --> core_embeddings
    scripts_import_tasks --> core_llm
    scripts_process_unprocessed --> core_config
    scripts_process_unprocessed --> core_logger
    scripts_telegram_bot --> core_config
    scripts_telegram_bot --> core_logger
    scripts_vault_sync --> core_chunker
    scripts_vault_sync --> core_config
    scripts_vault_sync --> core_db
    scripts_vault_sync --> core_embeddings
```

---

## API Routes

| Método | Ruta | Función | Módulo | Descripción |
|--------|------|---------|--------|-------------|
| `POST` | `/answer` | `answer` | `api.routers.answer` | — |
| `POST` | `/classify` | `classify` | `api.routers.classify` | — |
| `POST` | `/generate-chunks` | `generate_chunks` | `api.routers.generate_chunks` | — |
| `POST` | `/generate-embeddings` | `generate_embeddings` | `api.routers.generate_embeddings` | — |
| `POST` | `/generate-md` | `generate_md` | `api.routers.generate_md` | — |
| `POST` | `/import/run` | `run_import` | `api.routers.import_run` | — |
| `POST` | `/inbox` | `create_inbox` | `api.routers.inbox` | — |
| `GET` | `/inbox/unprocessed` | `get_unprocessed` | `api.routers.inbox` | — |
| `POST` | `/inbox/{inbox_id}/mark-error` | `mark_error` | `api.routers.inbox` | — |
| `POST` | `/inbox/{inbox_id}/mark-processed` | `mark_processed` | `api.routers.inbox` | — |
| `POST` | `/ingest-url` | `ingest_url` | `api.routers.ingest_url` | — |
| `GET` | `/libros` | `list_libros` | `api.routers.libros` | — |
| `POST` | `/libros` | `add_libro` | `api.routers.libros` | — |
| `POST` | `/libros/done` | `mark_done` | `api.routers.libros` | — |
| `GET` | `/media` | `list_media` | `api.routers.media` | — |
| `POST` | `/media` | `add_media` | `api.routers.media` | — |
| `POST` | `/media/done` | `mark_done` | `api.routers.media` | — |
| `GET` | `/notes/pending-embedding` | `get_pending_embedding` | `api.routers.inbox` | — |
| `POST` | `/notes/{note_id}/mark-embedded` | `mark_embedded` | `api.routers.inbox` | — |
| `POST` | `/notes/{note_id}/set-vault-path` | `set_vault_path` | `api.routers.inbox` | Called by approve_note.py after moving a file from /review to vault. |
| `GET` | `/pending-actions` | `list_projects` | `api.routers.projects` | Return all proyecto notes from vault and review folders. |
| `POST` | `/pending-actions` | `save_pending_action` | `api.routers.projects` | — |
| `GET` | `/pending-actions/tasks` | `get_pending_tasks` | `api.routers.projects` | — |
| `POST` | `/pending-actions/tasks/add` | `add_task` | `api.routers.projects` | — |
| `DELETE` | `/pending-actions/{chat_id}` | `delete_pending_action` | `api.routers.projects` | — |
| `GET` | `/pending-actions/{chat_id}` | `get_pending_action` | `api.routers.projects` | — |
| `GET` | `/prompt/{name}` | `get_prompt` | `api.routers.prompts` | — |
| `POST` | `/query` | `query` | `api.routers.query` | — |
| `POST` | `/review/approve` | `approve_note` | `api.routers.review` | — |
| `GET` | `/review/pending` | `get_pending_review` | `api.routers.review` | — |
| `POST` | `/search` | `search` | `api.routers.search` | — |
| `GET` | `/todo` | `list_todos` | `api.routers.todos` | — |
| `POST` | `/todo` | `add_todo` | `api.routers.todos` | — |
| `POST` | `/todo/done` | `mark_done` | `api.routers.todos` | — |

---

## Esquema de Base de Datos

```mermaid
erDiagram
    inbox {
        INTEGER id PK
        TEXT content
        TEXT source
        DATETIME timestamp
        INTEGER processed
        TEXT processing_error
        TEXT metadata_json
    }
    notes {
        INTEGER id PK
        INTEGER inbox_id FK
        TEXT tipo
        TEXT nombre
        TEXT review_path
        TEXT vault_path
        DATETIME created_at
        TEXT metadata_json
        DATETIME embedded_at
    }
    chunks {
        TEXT id PK
        INTEGER note_id FK
        TEXT vault_file
        TEXT tipo
        TEXT concepto
        TEXT seccion
        TEXT texto
        TEXT relaciones
        TEXT tags
        TEXT metadata_json
        DATETIME embedded_at
    }
    pending_actions {
        TEXT chat_id PK
        TEXT action_type
        TEXT payload_json
        DATETIME created_at
    }
    processing_log {
        INTEGER id PK
        INTEGER inbox_id FK
        TEXT stage
        TEXT status
        TEXT message
        INTEGER duration_ms
        DATETIME created_at
    }

    notes }o--|| inbox : "inbox_id"
    chunks }o--|| notes : "note_id"
    processing_log }o--|| inbox : "inbox_id"
```

### `inbox`

| Columna | Tipo | Constraints |
|---------|------|-------------|
| `id` | `INTEGER` | PRIMARY KEY |
| `content` | `TEXT` | NOT NULL |
| `source` | `TEXT` | NOT NULL |
| `timestamp` | `DATETIME` | NOT NULL |
| `processed` | `INTEGER` | NOT NULL |
| `processing_error` | `TEXT` | — |
| `metadata_json` | `TEXT` | NOT NULL |

### `notes`

| Columna | Tipo | Constraints |
|---------|------|-------------|
| `id` | `INTEGER` | PRIMARY KEY |
| `inbox_id` | `INTEGER` | FK → `inbox.id`, NOT NULL |
| `tipo` | `TEXT` | NOT NULL |
| `nombre` | `TEXT` | NOT NULL |
| `review_path` | `TEXT` | NOT NULL |
| `vault_path` | `TEXT` | — |
| `created_at` | `DATETIME` | NOT NULL |
| `metadata_json` | `TEXT` | NOT NULL |
| `embedded_at` | `DATETIME` | — |

### `chunks`

| Columna | Tipo | Constraints |
|---------|------|-------------|
| `id` | `TEXT` | PRIMARY KEY |
| `note_id` | `INTEGER` | FK → `notes.id`, NOT NULL |
| `vault_file` | `TEXT` | NOT NULL |
| `tipo` | `TEXT` | NOT NULL |
| `concepto` | `TEXT` | NOT NULL |
| `seccion` | `TEXT` | NOT NULL |
| `texto` | `TEXT` | NOT NULL |
| `relaciones` | `TEXT` | NOT NULL |
| `tags` | `TEXT` | NOT NULL |
| `metadata_json` | `TEXT` | NOT NULL |
| `embedded_at` | `DATETIME` | — |

### `pending_actions`

| Columna | Tipo | Constraints |
|---------|------|-------------|
| `chat_id` | `TEXT` | PRIMARY KEY |
| `action_type` | `TEXT` | NOT NULL |
| `payload_json` | `TEXT` | NOT NULL |
| `created_at` | `DATETIME` | NOT NULL |

### `processing_log`

| Columna | Tipo | Constraints |
|---------|------|-------------|
| `id` | `INTEGER` | PRIMARY KEY |
| `inbox_id` | `INTEGER` | FK → `inbox.id` |
| `stage` | `TEXT` | NOT NULL |
| `status` | `TEXT` | NOT NULL |
| `message` | `TEXT` | — |
| `duration_ms` | `INTEGER` | — |
| `created_at` | `DATETIME` | NOT NULL |

---

## Flujos de Datos

### Flujo 1: Ingesta y clasificación de mensaje

```mermaid
sequenceDiagram
    participant U as Usuario/Bot
    participant API as FastAPI
    participant CL as ClassifyService
    participant MD as MDGeneratorService
    participant RAG as RAGService
    participant DB as SQLite
    participant V as Vault/_review

    U->>API: POST /inbox {content}
    API->>DB: insert_inbox()
    U->>API: POST /classify {text}
    API->>CL: classify(text)
    CL-->>API: ClassifyResult {tipo, nombre, tags...}
    U->>API: POST /generate-md {ClassifyResult}
    API->>RAG: search() — chequeo duplicados
    RAG-->>API: similar_notes
    API->>MD: generate(ClassifyResult)
    MD->>DB: insert_note()
    MD->>V: escribe .md en _review/
    MD-->>API: {action: created|appended|exists}
```

### Flujo 2: Aprobación y embedding

```mermaid
sequenceDiagram
    participant U as Usuario/Bot
    participant API as FastAPI
    participant CH as ChunkerService
    participant EM as EmbeddingsService
    participant DB as SQLite
    participant CR as ChromaDB

    U->>API: POST /review/approve {nombre}
    API->>DB: set_note_vault_path()
    Note over API: mueve archivo _review → vault
    API->>API: POST /generate-chunks
    API->>CH: chunk_file(path)
    CH-->>API: list[Chunk]
    API->>API: POST /generate-embeddings
    API->>EM: embed_chunks(chunks, note_id)
    EM->>CR: delete existing + upsert chunks
    EM->>DB: insert_chunk() × N
    EM-->>API: {count: N}
```

### Flujo 3: Búsqueda RAG

```mermaid
sequenceDiagram
    participant U as Usuario
    participant API as FastAPI
    participant RAG as RAGService
    participant CR as ChromaDB
    participant LLM as LLM

    U->>API: POST /query {query}
    API->>RAG: search(query, top_k=5)
    RAG->>CR: similarity_search_with_score()
    CR-->>RAG: chunks + scores
    RAG->>LLM: answer(query, chunks)
    LLM-->>RAG: respuesta con citas
    RAG-->>API: {answer, sources}
    API-->>U: respuesta formateada
```

---

## Deep Dive por Módulo

*41 módulos analizados.*

### `api/__init__.py`

*Módulo sin clases ni funciones (configuración, constantes, o imports).*


### `api/routers/__init__.py`

*Módulo sin clases ni funciones (configuración, constantes, o imports).*


### `api/routers/answer.py`

> api/routers/answer.py — POST /answer

**Importa de:** `core.rag`

**Dependencias externas:** `fastapi`, `pydantic`

#### Clases

#### `AnswerRequest(BaseModel)`

#### `AnswerResponse(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `answer` | `req: AnswerRequest` | `AnswerResponse` | — |


### `api/routers/classify.py`

> api/routers/classify.py — POST /classify

**Importa de:** `core.classify`

**Dependencias externas:** `fastapi`, `pydantic`

#### Clases

#### `ClassifyRequest(BaseModel)`

#### `ClassifyResponse(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `classify` | `req: ClassifyRequest` | `ClassifyResponse` | — |


### `api/routers/generate_chunks.py`

> api/routers/generate_chunks.py — POST /generate-chunks

**Importa de:** `core.chunker`, `core.config`

**Dependencias externas:** `fastapi`, `pydantic`

**Constantes:** `VAULT_PATH`

#### Clases

#### `GenerateChunksRequest(BaseModel)`

#### `GenerateChunksResponse(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `generate_chunks` | `req: GenerateChunksRequest` | `GenerateChunksResponse` | — |


### `api/routers/generate_embeddings.py`

> api/routers/generate_embeddings.py — POST /generate-embeddings

**Importa de:** `core.embeddings`

**Dependencias externas:** `fastapi`, `pydantic`

#### Clases

#### `GenerateEmbeddingsRequest(BaseModel)`

#### `GenerateEmbeddingsResponse(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `generate_embeddings` | `req: GenerateEmbeddingsRequest` | `GenerateEmbeddingsResponse` | — |


### `api/routers/generate_md.py`

> api/routers/generate_md.py — POST /generate-md

**Importa de:** `core.classify`, `core.md_generator`

**Dependencias externas:** `fastapi`, `pathlib`, `pydantic`

#### Clases

#### `GenerateMdRequest(BaseModel)`

#### `GenerateMdResponse(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `generate_md` | `req: GenerateMdRequest` | `GenerateMdResponse` | — |


### `api/routers/import_run.py`

> api/routers/import_run.py — POST /import/run

**Importa de:** `core.classify`, `core.config`, `core.db`, `core.logger`, `core.md_generator`

**Dependencias externas:** `datetime`, `fastapi`, `pathlib`, `pydantic`, `shutil`

**Constantes:** `IMPORT_DIR`, `DONE_DIR`

#### Clases

#### `ImportResult(BaseModel)`

#### `ImportRunResponse(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `run_import` | — | `ImportRunResponse` | — |


### `api/routers/inbox.py`

> api/routers/inbox.py — Inbox and notes management endpoints.

**Importa de:** `core.db`

**Dependencias externas:** `fastapi`, `json`, `pydantic`

#### Clases

#### `InboxCreateRequest(BaseModel)`

#### `InboxCreateResponse(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `create_inbox` | `req: InboxCreateRequest` | `InboxCreateResponse` | — |
| `get_unprocessed` | `limit: int` = `20` | `dict` | — |
| `mark_processed` | `inbox_id: int` = `Path(...)` | `dict` | — |
| `mark_error` | `inbox_id: int` = `Path(...)`, `detail: str` = `''` | `dict` | — |
| `get_pending_embedding` | — | `dict` | — |
| `mark_embedded` | `note_id: int` = `Path(...)` | `dict` | — |
| `set_vault_path` | `note_id: int` = `Path(...)`, `vault_path: str` = `''` | `dict` | Called by approve_note.py after moving a file from /review to vault. |


### `api/routers/ingest_url.py`

> api/routers/ingest_url.py — POST /ingest-url

**Importa de:** `core.classify`, `core.db`, `core.logger`, `core.md_generator`, `core.url_loader`

**Dependencias externas:** `fastapi`, `pydantic`

#### Clases

#### `IngestURLRequest(BaseModel)`

#### `IngestURLResponse(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `ingest_url` | `req: IngestURLRequest` | `IngestURLResponse` | — |


### `api/routers/libros.py`

> api/routers/libros.py — Libros management endpoints.

**Importa de:** `core.libros`, `core.logger`

**Dependencias externas:** `fastapi`, `pydantic`

#### Clases

#### `AddLibroRequest(BaseModel)`

#### `AddLibroResponse(BaseModel)`

#### `LibroItem(BaseModel)`

#### `ListLibrosResponse(BaseModel)`

#### `DoneLibroRequest(BaseModel)`

#### `DoneLibroResponse(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `add_libro` | `req: AddLibroRequest` | `AddLibroResponse` | — |
| `list_libros` | — | `ListLibrosResponse` | — |
| `mark_done` | `req: DoneLibroRequest` | `DoneLibroResponse` | — |


### `api/routers/media.py`

> api/routers/media.py — Media (series y películas) management endpoints.

**Importa de:** `core.logger`, `core.media`

**Dependencias externas:** `fastapi`, `pydantic`

#### Clases

#### `AddMediaRequest(BaseModel)`

#### `AddMediaResponse(BaseModel)`

#### `MediaItem(BaseModel)`

#### `ListMediaResponse(BaseModel)`

#### `DoneMediaRequest(BaseModel)`

#### `DoneMediaResponse(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `add_media` | `req: AddMediaRequest` | `AddMediaResponse` | — |
| `list_media` | — | `ListMediaResponse` | — |
| `mark_done` | `req: DoneMediaRequest` | `DoneMediaResponse` | — |


### `api/routers/projects.py`

> api/routers/projects.py — /projects and /pending-actions endpoints

**Importa de:** `core.config`, `core.db`, `core.frontmatter`

**Dependencias externas:** `fastapi`, `json`, `pathlib`, `pydantic`

**Constantes:** `VAULT_PATH`, `REVIEW_PATH`

#### Clases

#### `ProjectItem(BaseModel)`

#### `AddTaskRequest(BaseModel)`

#### `AddTaskResponse(BaseModel)`

#### `PendingTasksResponse(BaseModel)`

#### `PendingActionRequest(BaseModel)`

#### `PendingActionResponse(BaseModel)`

#### `PendingActionData(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `_is_proyecto` | `md_file: Path` | `bool` | Return True if the .md file is a proyecto note based on its frontmatter tags. |
| `_scan_projects` | `base: Path`, `source: str` | `list[ProjectItem]` | — |
| `_get_pending_tasks` | `md_path: Path` | `list[str]` | Return text of all '- [ ]' items in ## Plan de acción section. |
| `_add_task_to_plan` | `md_path: Path`, `task: str` | `None` | Insert '- [ ] task' at end of ## Plan de acción section. |
| `list_projects` | — | `list[ProjectItem]` | Return all proyecto notes from vault and review folders. |
| `get_pending_tasks` | `project_path: str` | `PendingTasksResponse` | — |
| `add_task` | `req: AddTaskRequest` | `AddTaskResponse` | — |
| `get_pending_action` | `chat_id: str` | `PendingActionData` | — |
| `save_pending_action` | `req: PendingActionRequest` | `PendingActionResponse` | — |
| `delete_pending_action` | `chat_id: str` | `PendingActionResponse` | — |


### `api/routers/prompts.py`

> api/routers/prompts.py — GET /prompt/{name}

**Dependencias externas:** `fastapi`, `pathlib`

**Constantes:** `PROMPTS_DIR`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `get_prompt` | `name: str` | `dict` | — |


### `api/routers/query.py`

> api/routers/query.py — POST /query

**Importa de:** `core.rag`

**Dependencias externas:** `fastapi`, `pydantic`, `typing`

#### Clases

#### `QueryRequest(BaseModel)`

#### `QueryResponse(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `query` | `req: QueryRequest` | `QueryResponse` | — |


### `api/routers/review.py`

> api/routers/review.py — /review endpoints

**Importa de:** `core.config`, `core.db`, `core.logger`

**Dependencias externas:** `fastapi`, `pathlib`, `pydantic`, `shutil`, `urllib`

**Constantes:** `REVIEW_PATH`, `VAULT_PATH`, `N8N_CHUNKS_WEBHOOK`, `AUTO_TRIGGER_CHUNKS`

#### Clases

#### `ReviewFile(BaseModel)`

#### `ReviewPendingResponse(BaseModel)`

#### `ApproveRequest(BaseModel)`

#### `ApproveResponse(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `get_pending_review` | — | `ReviewPendingResponse` | — |
| `approve_note` | `req: ApproveRequest` | `ApproveResponse` | — |
| `_update_db` | `review_path: Path`, `vault_relative: str` | `None` | — |
| `_trigger_chunks` | — | `None` | — |


### `api/routers/search.py`

> api/routers/search.py — POST /search

**Importa de:** `core.rag`

**Dependencias externas:** `fastapi`, `pydantic`, `typing`

#### Clases

#### `SearchRequest(BaseModel)`

#### `SearchResponse(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `search` | `req: SearchRequest` | `SearchResponse` | — |


### `api/routers/todos.py`

> api/routers/todos.py — ToDo management endpoints.

**Importa de:** `core.logger`, `core.todo`

**Dependencias externas:** `fastapi`, `pydantic`

#### Clases

#### `AddTodoRequest(BaseModel)`

#### `AddTodoResponse(BaseModel)`

#### `TodoItem(BaseModel)`

#### `ListTodosResponse(BaseModel)`

#### `DoneTodoRequest(BaseModel)`

#### `DoneTodoResponse(BaseModel)`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `add_todo` | `req: AddTodoRequest` | `AddTodoResponse` | — |
| `list_todos` | — | `ListTodosResponse` | — |
| `mark_done` | `req: DoneTodoRequest` | `DoneTodoResponse` | — |


### `api/server.py`

> api/server.py — FastAPI application.

**Importa de:** `api.routers`, `core.config`, `core.db`, `core.embeddings`, `core.logger`

**Dependencias externas:** `contextlib`, `fastapi`, `time`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `lifespan` | `app: FastAPI` | — | — |
| `log_requests` | `request: Request`, `call_next` | — | — |
| `health` | — | `dict` | — |


### `core/__init__.py`

*Módulo sin clases ni funciones (configuración, constantes, o imports).*


### `core/chunker.py`

> core/chunker.py — Markdown chunking service.

**Dependencias externas:** `frontmatter`, `pathlib`, `re`, `typing`, `uuid`

**Constantes:** `MAX_CHUNK_CHARS`, `WIKILINK_RE`

#### Clases

#### `Chunk(TypedDict)`

#### `ChunkerService`

| Método | Argumentos | Retorna | Descripción |
|--------|-----------|---------|-------------|
| `chunk_file` | `file_path: Path`, `vault_root: Path` | `list[Chunk]` | Parse a .md file and return one Chunk per ## section. |

<details><summary>Métodos privados</summary>

| Método | Argumentos | Retorna |
|--------|-----------|---------|
| `_parse_frontmatter` | `content: str` | `tuple[dict, str]` |
| `_split_on_headers` | `body: str` | `list[tuple[str, str]]` |
| `_extract_wikilinks` | `text: str` | `list[str]` |
| `_split_large_section` | `text: str` | `list[str]` |
| `_infer_tipo` | `meta: dict`, `vault_file: str` | `str` |

</details>


### `core/classify.py`

> core/classify.py — Classification service.

**Importa de:** `core.llm`, `core.logger`

**Dependencias externas:** `datetime`, `json`, `langchain_core`, `pathlib`, `typing`

**Constantes:** `PROMPT_PATH`, `VALID_TIPOS`

#### Clases

#### `ClassifyResult(TypedDict)`

#### `ClassifyService`

| Método | Argumentos | Retorna | Descripción |
|--------|-----------|---------|-------------|
| `classify` | `text: str`, `source: str` = `'telegram'` | `ClassifyResult` | Classify raw text. Returns ClassifyResult. |

<details><summary>Métodos privados</summary>

| Método | Argumentos | Retorna |
|--------|-----------|---------|
| `__init__` | — | `None` |

</details>

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `_extract_prefix` | `text: str` | `tuple[str | None, str]` | Detect a leading prefix and return (forced_tipo, cleaned_text). |


### `core/config.py`

> core/config.py — Centralized settings via Pydantic BaseSettings.

**Dependencias externas:** `pathlib`, `pydantic`, `pydantic_settings`

#### Clases

#### `Settings(BaseSettings)`

| Método | Argumentos | Retorna | Descripción |
|--------|-----------|---------|-------------|
| `default_review_path` | `v`, `info` | — | — |
| `default_git_root` | `v`, `info` | — | — |
| `validate_runtime` | — | `None` | Call at startup to assert required credentials are set. |


### `core/db.py`

> core/db.py — SQLite data access layer.

**Dependencias externas:** `contextlib`, `datetime`, `json`, `pathlib`, `sqlite3`, `typing`

**Constantes:** `DB_PATH`, `SCHEMA_PATH`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `_json_dumps` | `obj: object` | `str` | JSON serializer that handles date/datetime objects. |
| `get_conn` | — | `Generator[sqlite3.Connection, None, None]` | Yield a sqlite3 connection with WAL mode and Row factory enabled. |
| `init_db` | — | `None` | Create all tables if they don't exist. Idempotent. |
| `migrate_notes_embedded_at` | — | `None` | Add embedded_at column to notes table for existing databases. |
| `migrate_tipo_check` | — | `None` | Add 'investigacion' to the tipo CHECK on notes and chunks tables. |
| `insert_inbox` | `content: str`, `source: str`, `metadata: dict` | `int` | Insert a raw message into inbox. Returns the new row id. |
| `get_unprocessed_inbox` | `limit: int` = `20` | `list[dict]` | Return up to `limit` unprocessed inbox rows as dicts. |
| `mark_processed` | `inbox_id: int`, `error: str \| None` = `None` | `None` | Set processed=1 on an inbox row. Stores error message if provided. |
| `insert_note` | `inbox_id: int`, `tipo: str`, `nombre: str`, `review_path: str`, `metadata: dict` | `int` | Insert a generated note record. Returns new note id. |
| `set_note_vault_path` | `note_id: int`, `vault_path: str` | `None` | Update the vault_path of a note after human approval. |
| `get_notes_pending_embedding` | — | `list[dict]` | Return notes that have been approved (vault_path set) but not yet embedded. |
| `mark_note_embedded` | `note_id: int` | `None` | Mark a note as embedded (sets embedded_at). Called after chunking+embedding, even if 0 chunks. |
| `get_note_by_inbox_id` | `inbox_id: int` | `dict | None` | — |
| `get_note_by_vault_path` | `vault_path: str` | `dict | None` | Return the most recent notes row for a given vault_path, or None. |
| `nullify_note_vault_path` | `vault_path: str` | `None` | Clear vault_path on a note when its file is deleted from the vault. |
| `create_sync_inbox_entry` | — | `int` | Insert a synthetic inbox row to anchor vault-sync notes. |
| `create_sync_note` | `inbox_id: int`, `tipo: str`, `nombre: str`, `vault_path: str` | `int` | Insert a synthetic notes row for a file written directly in the vault |
| `insert_chunk` | `chunk: dict` | `None` | Insert a chunk row. chunk must match the chunk JSON schema. |
| `mark_chunk_embedded` | `chunk_id: str` | `None` | Set embedded_at = now() for a chunk. |
| `delete_chunks_by_file` | `vault_file: str` | `int` | Delete all chunks for a vault file. Returns count deleted. |
| `get_chunks_by_file` | `vault_file: str` | `list[dict]` | Return all chunks for a given vault file. |
| `log_processing` | `inbox_id: int \| None`, `stage: str`, `status: str`, `message: str` = `''`, `duration_ms: int` = `0` | `None` | Append a row to processing_log for observability. |


### `core/embeddings.py`

> core/embeddings.py — Embeddings service.

**Importa de:** `core`, `core.config`, `core.logger`

**Dependencias externas:** `functools`, `json`, `langchain_chroma`, `langchain_core`, `langchain_huggingface`

**Constantes:** `CHROMA_DIR`, `COLLECTION_NAME`, `EMBEDDING_MODEL`

#### Clases

#### `EmbeddingsService`

| Método | Argumentos | Retorna | Descripción |
|--------|-----------|---------|-------------|
| `embed_chunks` | `chunks: list[dict]`, `note_id: int` | `int` | Embed a list of chunks and upsert into ChromaDB + SQLite. |
| `delete_by_file` | `vault_file: str` | `int` | Delete all ChromaDB docs and SQLite chunks for a vault file. |

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `get_embeddings` | — | `HuggingFaceEmbeddings` | Cached — model loads once per process lifetime. |
| `get_chroma` | — | `Chroma` | Cached Chroma client. |


### `core/frontmatter.py`

> core/frontmatter.py — YAML frontmatter parsing utilities.

**Dependencias externas:** `re`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `extract_frontmatter_tags` | `content: str` | `list[str]` | Extract tags list from YAML frontmatter. Returns [] on parse failure. |
| `has_frontmatter` | `content: str` | `bool` | Return True if content starts with a YAML frontmatter block. |


### `core/libros.py`

> core/libros.py — Manage the single Libros.md file in the vault.

**Importa de:** `core.config`

**Dependencias externas:** `datetime`, `pathlib`, `re`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `_libros_file` | — | `Path` | — |
| `_init_file` | — | `None` | Create Libros.md with base structure if it does not exist. |
| `_read` | — | `str` | — |
| `_write` | `content: str` | `None` | — |
| `_update_timestamp` | `content: str` | `str` | — |
| `_parse_pending` | `content: str` | `list[str]` | Return list of pending item texts (without the '- [ ] ' prefix). |
| `add_item` | `text: str` | `None` | Append a new item to the Por Leer section. |
| `get_pending` | — | `list[dict]` | Return pending items as [{"index": 1, "text": "..."}, ...]. |
| `mark_done` | `index: int` | `bool` | Mark the N-th pending item (1-based) as read. |


### `core/llm.py`

> core/llm.py — LLM factory.

**Importa de:** `core.config`

**Dependencias externas:** `functools`, `langchain_google_genai`, `langchain_openai`

**Constantes:** `FREE_OPENROUTER_MODELS`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `_make_openrouter` | `model: str` | — | — |
| `_make_gemini` | `model: str` = `''` | — | — |
| `get_llm` | — | — | Return a cached LLM instance with cross-provider fallback. |


### `core/logger.py`

> core/logger.py — Shared logger factory.

**Dependencias externas:** `functools`, `logging`, `pathlib`, `sys`

**Constantes:** `LOGS_DIR`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `get_logger` | `name: str` | `logging.Logger` | Return a cached logger that writes to logs/{name}.log and stdout. |


### `core/md_generator.py`

> core/md_generator.py — Markdown note generation service.

**Importa de:** `core.classify`, `core.config`, `core.db`, `core.frontmatter`, `core.llm`, `core.logger`, `core.rag`

**Dependencias externas:** `json`, `langchain_core`, `pathlib`, `re`

**Constantes:** `VAULT_PATH`, `REVIEW_PATH`, `PROMPTS_DIR`, `RELATED_CONTEXT_CHARS`, `SIMILARITY_THRESHOLD`

#### Clases

#### `MDGeneratorService`

| Método | Argumentos | Retorna | Descripción |
|--------|-----------|---------|-------------|
| `generate` | `classify_result: ClassifyResult`, `inbox_id: int` | `tuple[str, Path, int, str, str | None]` | Generate a .md note from a ClassifyResult. |

<details><summary>Métodos privados</summary>

| Método | Argumentos | Retorna |
|--------|-----------|---------|
| `__init__` | — | `None` |
| `_generate_append` | `classify_result: ClassifyResult`, `inbox_id: int`, `existing_path: Path`, `existing_content: str` | `tuple[str, Path, int, str, str]` |
| `_find_similar` | `classify_result: ClassifyResult` | `tuple[Path | None, str | None]` |
| `_find_similar_in_review` | `nombre: str`, `tags: set[str]` | `Path | None` |
| `_find_similar_in_vault` | `resumen: str`, `tipo: str \| None` = `None` | `str | None` |
| `_get_output_path` | `tipo: str`, `nombre: str`, `area: str` | `Path` |
| `_get_append_path` | `tipo: str`, `nombre: str`, `area: str` | `Path` |
| `_load_related_context` | `related: list[str]` | `str` |

</details>

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `_strip_fences` | `text: str` | `str` | — |
| `_normalize` | `name: str` | `str` | Lowercase, remove accents approximation, collapse spaces. |


### `core/media.py`

> core/media.py — Manage the single Media.md file in the vault.

**Importa de:** `core.config`

**Dependencias externas:** `datetime`, `pathlib`, `re`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `_media_file` | — | `Path` | — |
| `_init_file` | — | `None` | Create Media.md with base structure if it does not exist. |
| `_read` | — | `str` | — |
| `_write` | `content: str` | `None` | — |
| `_update_timestamp` | `content: str` | `str` | — |
| `_parse_pending` | `content: str` | `list[str]` | Return list of pending item texts (without the '- [ ] ' prefix). |
| `add_item` | `text: str` | `None` | Append a new item to the Por Ver section. |
| `get_pending` | — | `list[dict]` | Return pending items as [{"index": 1, "text": "..."}, ...]. |
| `mark_done` | `index: int` | `bool` | Mark the N-th pending item (1-based) as watched. |


### `core/rag.py`

> core/rag.py — RAG service.

**Importa de:** `core.embeddings`, `core.llm`, `core.logger`

**Dependencias externas:** `json`, `langchain_core`, `pathlib`

**Constantes:** `PROMPTS_DIR`, `DEFAULT_TOP_K`

#### Clases

#### `RAGService`

| Método | Argumentos | Retorna | Descripción |
|--------|-----------|---------|-------------|
| `search` | `query: str`, `top_k: int` = `DEFAULT_TOP_K`, `filter_tipo: str \| None` = `None` | `list[dict]` | Embed query and run similarity search in ChromaDB. |
| `answer` | `query: str`, `chunks: list[dict]` | `tuple[str, list[str]]` | Format chunks as numbered context blocks, call LLM, return (answer, sources). |


### `core/todo.py`

> core/todo.py — Manage the single ToDo.md file in the vault.

**Importa de:** `core.config`

**Dependencias externas:** `datetime`, `pathlib`, `re`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `_todo_file` | — | `Path` | — |
| `_init_file` | — | `None` | Create ToDo.md with base structure if it does not exist. |
| `_read` | — | `str` | — |
| `_write` | `content: str` | `None` | — |
| `_update_timestamp` | `content: str` | `str` | — |
| `_parse_pending` | `content: str` | `list[str]` | Return list of pending item texts (without the '- [ ] ' prefix). |
| `add_item` | `text: str` | `None` | Append a new pending todo item. |
| `get_pending` | — | `list[dict]` | Return pending items as [{"index": 1, "text": "..."}, ...]. |
| `mark_done` | `index: int` | `bool` | Mark the N-th pending item (1-based) as done. |


### `core/url_loader.py`

> core/url_loader.py — Extracts content from YouTube URLs.

**Dependencias externas:** `httpx`, `re`, `youtube_transcript_api`

#### Clases

#### `URLLoaderService`

| Método | Argumentos | Retorna | Descripción |
|--------|-----------|---------|-------------|
| `load` | `url: str` | `str` | Extract transcript and metadata from a YouTube URL. |

<details><summary>Métodos privados</summary>

| Método | Argumentos | Retorna |
|--------|-----------|---------|
| `_extract_video_id` | `url: str` | `str | None` |
| `_fetch_metadata` | `url: str` | `tuple[str, str]` |
| `_fetch_transcript` | `video_id: str` | `list[dict]` |
| `_calc_duration` | `segments: list[dict]` | `str` |
| `_format_result` | `title: str`, `channel: str`, `url: str`, `duration: str`, `content: str` | `str` |

</details>


### `scripts/approve_note.py`

> scripts/approve_note.py — Human approval tool.

**Importa de:** `core.config`, `core.db`

**Dependencias externas:** `argparse`, `pathlib`, `re`, `shutil`, `sys`, `urllib`

**Constantes:** `VAULT_PATH`, `REVIEW_PATH`, `N8N_CHUNKS_WEBHOOK`, `AUTO_TRIGGER_CHUNKS`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `list_pending` | — | `None` | List all .md files currently in /review. |
| `approve` | `review_path: Path`, `vault_subpath: str \| None`, `trigger_chunks: bool` | `None` | — |
| `_approve_append` | `review_path: Path`, `trigger_chunks: bool` | `None` | Merge an _append.md patch into the existing vault note. |
| `_merge_sections` | `original: str`, `patch: str` | `str` | Merge patch content into original note section by section. |
| `_split_sections` | `text: str` | `list[dict]` | Split a markdown document into a list of {"heading": str\|None, "body": str}. |
| `_join_sections` | `sections: list[dict]` | `str` | — |
| `_norm_heading` | `heading: str \| None` | `str` | Normalize a heading for comparison: lowercase, strip #, strip whitespace. |
| `_update_db` | `review_path: Path`, `vault_relative: str` | `None` | Find the note by review_path and update vault_path. |
| `_trigger_chunks_workflow` | — | `None` | Call the n8n chunks webhook to process the newly approved note immediately. |
| `main` | — | `None` | — |


### `scripts/import_drop.py`

> scripts/import_drop.py — Import AI chat summaries into the vault pipeline.

**Importa de:** `core.classify`, `core.config`, `core.db`, `core.logger`, `core.md_generator`

**Dependencias externas:** `argparse`, `datetime`, `pathlib`, `shutil`, `sys`

**Constantes:** `VAULT_PATH`, `IMPORT_DIR`, `DONE_DIR`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `list_pending` | — | `list[Path]` | — |
| `archive` | `source: Path` | `Path` | Move a processed file to _done/ with a timestamp suffix. |
| `process_file` | `file_path: Path`, `dry_run: bool` = `False` | `None` | — |
| `main` | — | `None` | — |


### `scripts/import_tasks.py`

> scripts/import_tasks.py — Import task session logs from _import/ into the vault.

**Importa de:** `core.chunker`, `core.config`, `core.db`, `core.embeddings`, `core.llm`

**Dependencias externas:** `argparse`, `datetime`, `langchain_core`, `logging`, `pathlib`, `sys`

**Constantes:** `VAULT_PATH`, `IMPORT_DIR`, `TASKS_DIR`, `PROCESSED_DIR`, `PROMPT_PATH`, `LOG_FILE`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `_setup_logging` | — | `logging.Logger` | — |
| `_task_id_from_stem` | `stem: str` | `str | None` | Extract task_id from a log filename stem. |
| `_collect_logs` | — | `dict[str, list[Path]]` | Return {task_id: [sorted log paths]} for all *_log*.md files in IMPORT_DIR. |
| `_synthesize` | `task_id: str`, `logs: list[Path]`, `existing_note: str \| None` | `str` | — |
| `_embed` | `vault_file: str`, `note_id: int` | `int` | — |
| `process` | `dry_run: bool` = `False` | `int` | Process all log files in _import/. Returns number of errors. |
| `main` | — | `None` | — |


### `scripts/process_unprocessed.py`

> scripts/process_unprocessed.py — Fallback para procesar inbox no procesado.

**Importa de:** `core.config`, `core.logger`

**Dependencias externas:** `httpx`, `logging`, `pathlib`, `sys`, `time`, `urllib`

**Constantes:** `API_BASE`, `MAX_ITEMS`, `PAUSE_BETWEEN`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `send_telegram` | `chat_id: str`, `text: str` | `None` | Enviar mensaje por Telegram (usando urllib, sin dependencias extra). |
| `process_item` | `item: dict`, `client: httpx.Client` | `None` | — |
| `main` | — | `None` | — |


### `scripts/search.py`

> scripts/search.py — Búsqueda semántica + RAG sobre el vault.

**Dependencias externas:** `argparse`, `json`, `pathlib`, `sys`, `textwrap`, `urllib`

**Constantes:** `API_DEFAULT`, `TIPOS`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `_hr` | `char: str` = `'─'` | `str` | — |
| `print_chunks` | `chunks: list[dict]` | `None` | — |
| `print_answer` | `answer: str`, `sources: list[str]` | `None` | — |
| `call_query_api` | `api_url: str`, `query: str`, `top_k: int`, `filter_tipo: str \| None` | `dict` | — |
| `call_search_api` | `api_url: str`, `query: str`, `top_k: int`, `filter_tipo: str \| None` | `list[dict]` | — |
| `run` | `query: str`, `top_k: int`, `filter_tipo: str \| None`, `solo_buscar: bool`, `mostrar_chunks: bool`, `api_url: str` | `None` | — |
| `main` | — | `None` | — |


### `scripts/telegram_bot.py`

> scripts/telegram_bot.py — Telegram bot replacing n8n workflow_ingesta.json.

**Importa de:** `core.config`, `core.logger`

**Dependencias externas:** `html`, `httpx`, `json`, `logging`, `pathlib`, `re`, `sys`, `telegram`, `typing`, `urllib`

**Constantes:** `API_BASE`, `BOT_TOKEN`, `CHAT_ID`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `_is_youtube_url` | `text: str` | `bool` | — |
| `api_get` | `path: str`, `params: dict \| None` = `None` | `Any` | — |
| `api_post` | `path: str`, `json_body: dict \| None` = `None` | `Any` | — |
| `esc` | `text: str` | `str` | Escape special HTML characters for Telegram HTML parse mode. |
| `truncate` | `text: str`, `max_len: int` = `3800` | `str` | Truncate text to max_len, leaving room for Telegram limit (4096). |
| `cmd_comandos` | `update: Update`, `context` | `None` | Lista de comandos disponibles. |
| `cmd_yt` | `update: Update`, `context` | `None` | Ingesta un video de YouTube como nota: /yt <url> |
| `cmd_review` | `update: Update`, `context` | `None` | Lista notas pendientes agrupadas por área. |
| `cmd_aprobar` | `update: Update`, `context` | `None` | Aprueba una nota: /aprobar NombreNota |
| `cmd_tarea` | `update: Update`, `context` | `None` | Agregar tarea a proyecto: /tarea Proyecto \| descripción de tarea |
| `cmd_proyecto` | `update: Update`, `context` | `None` | Crea una nota de proyecto: /proyecto <descripción> |
| `cmd_proyectos` | `update: Update`, `context` | `None` | Lista todos los proyectos. |
| `cmd_todos` | `update: Update`, `context` | `None` | Lista todos pendientes. |
| `cmd_todo` | `update: Update`, `context` | `None` | Agregar un todo: /todo texto del todo |
| `cmd_done` | `update: Update`, `context` | `None` | Marcar todo como hecho: /done índice |
| `cmd_media` | `update: Update`, `context` | `None` | Agregar media: /media texto |
| `cmd_medias` | `update: Update`, `context` | `None` | Lista media pendiente. |
| `cmd_mediadone` | `update: Update`, `context` | `None` | Marcar media como vista: /mediadone índice |
| `cmd_libro` | `update: Update`, `context` | `None` | Agregar libro: /libro texto |
| `cmd_libros` | `update: Update`, `context` | `None` | Lista libros pendientes. |
| `cmd_librodone` | `update: Update`, `context` | `None` | Marcar libro como leído: /librodone índice |
| `cmd_prompt` | `update: Update`, `context` | `None` | Muestra la plantilla de chat import. |
| `cmd_import` | `update: Update`, `context` | `None` | Ejecuta importación de archivos en _import/. |
| `cmd_buscar` | `update: Update`, `context` | `None` | Búsqueda semántica con RAG: /buscar [solo] [tipo:X] query |
| `cmd_tareas` | `update: Update`, `context` | `None` | Lista tareas de proyectos. Si se especifica proyecto, muestra sus tareas. |
| `_find_project_by_name` | `proyectos: list`, `query: str` | `dict | None` | Busca proyecto por nombre (coincidencia parcial). |
| `_listar_proyectos_para_seleccion` | `update: Update`, `chat_id: str`, `action_type: str` | `None` | Lista proyectos y guarda pending action para selección. |
| `_save_pending_and_list` | `update: Update`, `chat_id: str`, `action_type: str`, `payload: dict` | `None` | Guarda pending action y lista proyectos para selección. |
| `handle_pending_action` | `update: Update`, `context` | `None` | Procesa respuesta numérica para una acción pendiente. |
| `handle_message` | `update: Update`, `context` | `None` | Procesa mensajes de texto: inbox + clasificación + generación de nota. |
| `main` | — | `None` | — |


### `scripts/vault_sync.py`

> scripts/vault_sync.py — Daily vault sync.

**Importa de:** `core.chunker`, `core.config`, `core.db`, `core.embeddings`

**Dependencias externas:** `argparse`, `chromadb`, `datetime`, `frontmatter`, `logging`, `pathlib`, `re`, `sqlite3`, `subprocess`, `sys`, `urllib`

**Constantes:** `VAULT_PATH`, `EXCLUDED_DIRS`, `GIT_ROOT`, `LOG_FILE`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `DROPBOX_PY`

#### Funciones

| Función | Argumentos | Retorna | Descripción |
|---------|-----------|---------|-------------|
| `_setup_logging` | — | `logging.Logger` | — |
| `send_telegram` | `msg: str` | `None` | — |
| `check_dropbox_synced` | — | `bool` | Return True if Dropbox reports 'Actualizado' (fully synced). |
| `_git` | — | `str` | Run a git command in GIT_ROOT. |
| `git_pull` | — | `None` | Pull latest remote changes before detecting local diffs. |
| `_to_vault_relative` | `git_path: str` | `str | None` | Convert a git-root-relative path to a vault-relative path. |
| `detect_git_changes` | — | `dict[str, list[str]]` | Run `git status --porcelain` in GIT_ROOT and return vault-relative .md |
| `commit_and_push` | `summary: str` | `None` | Stage vault changes, commit with a sync message, and push. |
| `_infer_tipo` | `file_path: Path` | `str` | Infer tipo from frontmatter or file path. |
| `get_or_create_note_id` | `vault_file: str`, `file_path: Path`, `sync_inbox_id: int` | `int` | Return the notes.id for a vault file, creating a synthetic row if needed. |
| `embed_file` | `vault_file: str`, `note_id: int` | `int` | Chunk and embed a vault .md file. Returns the number of chunks embedded. |
| `remove_file` | `vault_file: str` | `None` | Remove all chunks for a deleted vault file from ChromaDB + SQLite, |
| `reset_chroma` | `dry_run: bool` = `False` | `None` | Delete the pkm_chunks ChromaDB collection and clear the SQLite chunks table. |
| `initial_import` | `dry_run: bool` = `False` | `None` | Bulk-embed all vault .md files that have no chunks in ChromaDB yet. |
| `sync` | `dry_run: bool` = `False` | `int` | Pull, detect git changes, update Chroma+SQLite, commit+push. |
| `embed_pending` | `dry_run: bool` = `False` | `None` | Embed notes that have been approved (vault_path set) but not yet chunked. |
| `main` | — | `None` | — |

