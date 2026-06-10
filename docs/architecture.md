# Architecture

## System overview

vault-generator is a three-service system. All services share a Docker network (`home_net`) and communicate exclusively over HTTP. No service shares memory or a file system with another, except that the API container mounts the Obsidian vault directory and the `data/` and `logs/` directories from the host.

```
                  ┌───────────────────────────────────────┐
User              │  Docker network: home_net              │
  │               │                                        │
  ├─ Telegram ──► │  telegram-hub (:no port, polling)      │
  │               │        │ HTTP                           │
  │               │        ▼                               │
  └─ Claude ────► │  vault-mcp (:8014)                     │
                  │        │ HTTP                           │
                  │        ▼                               │
                  │  vault-generator (:8000)               │
                  │        │                               │
                  │   ┌────┴──────────────────┐            │
                  │   │ SQLite (inbox.db)      │            │
                  │   │ ChromaDB (chroma_db/)  │            │
                  │   │ Obsidian vault (mount) │            │
                  │   └───────────────────────┘            │
                  └───────────────────────────────────────┘
```

## Services

### vault-generator (FastAPI, port 8000)

The core backend. It owns all business logic, all storage, and exposes a REST API. The Telegram bot and MCP server are thin clients to this service — they hold no state themselves.

On startup it:
1. Validates required environment variables (`VAULT_PATH` existence, LLM credentials)
2. Runs `init_db()` to create SQLite tables if they do not exist
3. Loads the sentence-transformers embedding model into memory (`lru_cache`) so the first request does not incur a 90MB cold start

### telegram-hub (python-telegram-bot, long-polling)

A standalone container that only knows the API URL (`VAULT_API_URL`). All command logic lives in `plugins/vault.py`. Every command is an async HTTP call to the backend, and the response is formatted and sent back to the user. No local state exists in the bot process.

Access control: if `ALLOWED_USER_IDS` is set in the bot's env, all handlers are gated behind a `filters.User(user_id=...)` filter.

### vault-mcp (FastMCP, port 8014)

Exposes 19 tools via the Model Context Protocol over Streamable HTTP. All tools are async proxies to `vault-generator`. The `app.py` wrapper rewrites the `Host` header to `localhost:8014` to bypass FastMCP's DNS rebinding protection when requests arrive from remote clients.

## Data pipeline

```
Input (Telegram message or API call)
  │
  ▼
POST /inbox              — save raw content to SQLite inbox table
  │
  ▼
POST /classify/          — LangChain chain: prompt | Gemini/OpenRouter | JsonOutputParser
  │                         returns ClassifyResult: tipo, nombre, area, tags, related, resumen
  │
  ├─ If /investigar, /concepto, /proyecto, /journal prefix detected:
  │    tipo is forced; LLM still infers nombre/area/tags/resumen
  │
  ▼
POST /generate-md/       — deduplication check (review/ scan + ChromaDB RAG)
  │                       → action=created  : new .md written to _review/{area}/{nombre}.md
  │                       → action=appended : patch written to _review/{area}/{nombre}_append.md
  │                       → action=exists   : investigacion duplicate, skip generation
  │
  [Human approval step — /aprobar <nombre> via Telegram or aprobar_nota() via MCP]
  │
  ▼
POST /review/approve     — copy _review/.../nombre.md → vault/{area}/nombre.md
  │                         update notes.vault_path in SQLite
  │
  ▼
POST /generate-chunks/   — ChunkerService: split on ## headers, paragraph-split if > 1500 chars
  │                         each chunk prefixed with "Nota: X. Sección: Y."
  │
  ▼
POST /generate-embeddings/ — EmbeddingsService: delete old chunks, upsert into ChromaDB,
                              persist chunk rows to SQLite
```

### RAG query path

```
POST /query/
  │
  ├─ RAGService.search() — embed query, ChromaDB similarity_search_with_score, filter by tipo
  ├─ RAGService.answer() — numbered context blocks → LLM → answer string + sources list
  └─ Return QueryResponse{answer, sources, chunks}
```

## Components and responsibilities

### core/ — business logic layer

| Module | Primary class / function | Responsibility |
|---|---|---|
| `classify.py` | `ClassifyService.classify()` | Raw text → `ClassifyResult` via LangChain chain |
| `md_generator.py` | `MDGeneratorService.generate()` | `ClassifyResult` → `.md` file; deduplication logic |
| `chunker.py` | `ChunkerService.chunk_file()` | `.md` file → `list[Chunk]` split on `##` headers |
| `embeddings.py` | `EmbeddingsService.embed_chunks()` | Chunk list → ChromaDB upsert + SQLite persistence |
| `rag.py` | `RAGService.search()` / `.answer()` | Query → ChromaDB → LLM answer with citations |
| `llm.py` | `get_llm()` | LLM factory with cross-provider fallback, `lru_cache` |
| `db.py` | functions | SQLite DAL: inbox, notes, chunks, pending_actions, processing_log |
| `config.py` | `Settings` | Pydantic settings, runtime validation at startup |
| `url_loader.py` | `URLLoaderService.load()` | YouTube URL → transcript + metadata |
| `markdown_list.py` | `MarkdownChecklist` | Shared base for pending/done checklist files |
| `todo.py` / `media.py` / `libros.py` | module-level functions | Thin wrappers over `MarkdownChecklist` for their respective `.md` files |
| `frontmatter.py` | `extract_frontmatter_tags()` | Parse YAML frontmatter from Markdown |
| `logger.py` | `get_logger(name)` | Named file logger, writes to `logs/{name}.log` |

### api/routers/ — HTTP layer

Each router is a thin wrapper: validate request, call a `core/` service, return response. No business logic lives in routers. The server mounts all routers in `api/server.py`.

### prompts/ — LLM behavior

All system prompts are plain text files loaded at service instantiation. Editing a prompt file changes LLM behavior without any code change. The classify prompt defines the exact JSON schema the model must return; the generate prompts are Markdown templates with generation instructions per note type.

## Deduplication logic

Before generating a new note, `MDGeneratorService._find_similar()` checks two sources in order:

1. **`_review/` scan**: compares normalized filename and frontmatter tag overlap (≥2 tags in common). This catches same-batch duplicates not yet in the vault.
2. **ChromaDB RAG**: embeds the `resumen` field and runs a similarity search filtered by `tipo`. If the top result has L2 distance ≤ 0.5 (`SIMILARITY_THRESHOLD`), it is considered a match.

For `concepto`, `journal`, `proyecto`: a match produces an `{nombre}_append.md` patch file.
For `investigacion`: a match skips generation entirely and returns `action=exists`.

## SQLite schema

Five tables:

- `inbox` — every raw input message, with `processed` flag and optional error
- `notes` — one row per generated note; links `inbox_id` and tracks `review_path` → `vault_path` transition and `embedded_at`
- `chunks` — one row per embedded chunk; links `note_id`, stores `vault_file`, `tipo`, `concepto`, `seccion`, `texto`, `tags`, `relaciones`
- `pending_actions` — keyed by `chat_id`; used for two-step bot commands (e.g., `/tarea` project selection)
- `processing_log` — append-only event log per pipeline stage

WAL mode is enabled on every connection for concurrent async access. Foreign keys are enforced.

## LLM provider and fallback

`core/llm.py` constructs the LLM once per process (`lru_cache`). Providers:

- **Gemini primary**: uses `langchain-google-genai`. Falls back to OpenRouter free models if `OPENROUTER_API_KEY` is set.
- **OpenRouter primary**: uses `langchain-openai` pointed at `https://openrouter.ai/api/v1`. With `LLM_MODEL=free`, it cycles through a priority-ordered list of free models (`FREE_OPENROUTER_MODELS`). Falls back to Gemini if `GOOGLE_API_KEY` is set.

All LLM calls use `temperature=0` for deterministic, structured outputs.

## Embedding model

`sentence-transformers/all-MiniLM-L6-v2` is loaded via `langchain-huggingface`. It runs locally inside the container (`HF_HOME=/app/.cache/huggingface`). The model and the Chroma client are both `lru_cache`'d — they load once and persist for the process lifetime. The collection is named `pkm_chunks`.

Embeddings use `normalize_embeddings=True`, which means ChromaDB returns L2 distances in [0, 2] where lower is more similar. The deduplication threshold of 0.5 captures strong conceptual overlap.
