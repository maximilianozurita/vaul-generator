# Project structure

## Directory tree

```
vault_generator/
├── api/
│   ├── server.py                    # FastAPI app, router mounting, lifespan, access log middleware
│   └── routers/
│       ├── inbox.py                 # POST /inbox, GET /inbox/unprocessed, notes management
│       ├── classify.py              # POST /classify/
│       ├── generate_md.py           # POST /generate-md/
│       ├── generate_chunks.py       # POST /generate-chunks/
│       ├── generate_embeddings.py   # POST /generate-embeddings/
│       ├── review.py                # GET /review/pending, POST /review/approve
│       ├── import_run.py            # POST /import — batch import from _import/
│       ├── ingest_url.py            # POST /ingest-url/ — YouTube ingestion
│       ├── search.py                # POST /search/ — raw chunk search
│       ├── answer.py                # POST /answer/ — LLM answer from chunks
│       ├── query.py                 # POST /query/ — combined search + answer
│       ├── projects.py              # GET/POST /projects, /projects/tasks
│       ├── todos.py                 # GET/POST /todo, /todo/done
│       ├── media.py                 # GET/POST /media, /media/done
│       ├── libros.py                # GET/POST /libros, /libros/done
│       └── prompts.py               # GET /prompt — returns classify prompt template
│
├── core/
│   ├── config.py                    # Pydantic Settings, validate_runtime()
│   ├── db.py                        # SQLite DAL — all database access
│   ├── llm.py                       # LLM factory with cross-provider fallback
│   ├── classify.py                  # ClassifyService, ClassifyResult, PREFIX_OVERRIDES
│   ├── md_generator.py              # MDGeneratorService — note generation and deduplication
│   ├── chunker.py                   # ChunkerService — Markdown section splitting
│   ├── embeddings.py                # EmbeddingsService, get_embeddings(), get_chroma()
│   ├── rag.py                       # RAGService — search() and answer()
│   ├── url_loader.py                # URLLoaderService — YouTube transcript extraction
│   ├── markdown_list.py             # MarkdownChecklist — shared base for todo/media/libros
│   ├── todo.py                      # ToDo.md wrapper
│   ├── media.py                     # Media.md wrapper
│   ├── libros.py                    # Libros.md wrapper
│   ├── frontmatter.py               # YAML frontmatter parsing helpers
│   └── logger.py                    # get_logger(name) → logs/{name}.log
│
├── telegram_bot/
│   ├── Dockerfile                   # Separate image — only installs bot requirements
│   ├── requirements.txt             # python-telegram-bot + httpx only
│   ├── config.py                    # Bot-specific settings (VAULT_API_URL, ALLOWED_USER_IDS)
│   ├── main.py                      # Application builder and run_polling()
│   └── plugins/
│       ├── __init__.py              # BotPlugin abstract base
│       └── vault.py                 # VaultPlugin — all 20 command handlers
│
├── vault_mcp/
│   ├── app.py                       # ASGI wrapper — rewrites Host header for remote access
│   └── server.py                    # FastMCP tool definitions (19 tools)
│
├── prompts/
│   ├── classify.txt                 # JSON schema + classification instructions
│   ├── generate_concepto.txt        # Markdown template for concepto notes
│   ├── generate_journal.txt         # Markdown template for journal notes
│   ├── generate_proyecto.txt        # Markdown template for proyecto notes
│   ├── generate_investigacion.txt   # Markdown template for investigacion notes
│   ├── generate_append.txt          # Instructions for generating append patches
│   ├── generate_tarea.txt           # Instructions for tarea notes
│   ├── rag_answer.txt               # RAG answer generation instructions
│   └── chat_import_template.txt     # Template shown by /prompt command
│
├── templates/
│   ├── journal.md                   # Obsidian template for journal notes
│   └── proyecto.md                  # Obsidian template for proyecto notes
│
├── tests/
│   ├── conftest.py                  # Shared fixtures (FastAPI TestClient, mock patches)
│   ├── test_classify.py
│   ├── test_chunker.py
│   ├── test_db.py
│   ├── test_frontmatter.py
│   ├── test_markdown_list.py
│   ├── test_md_generator_helpers.py
│   ├── test_approve_note.py
│   ├── test_rag.py
│   ├── test_todo.py
│   ├── test_media.py
│   ├── test_libros.py
│   ├── test_api_inbox.py
│   ├── test_api_todos.py
│   ├── test_api_media.py
│   ├── test_api_libros.py
│   ├── test_api_projects.py
│   └── test_api_validation.py
│
├── data/
│   ├── schema.sql                   # SQLite schema — source of truth for table definitions
│   ├── inbox.db                     # SQLite database (runtime, gitignored)
│   └── chroma_db/                   # ChromaDB persistence directory (runtime, gitignored)
│
├── logs/                            # Log files: access.log, pipeline.log, embeddings.log, rag.log
├── .env.example                     # All environment variable declarations with comments
├── Dockerfile                       # Image for vault-generator and vault-mcp services
├── docker-compose.yml               # Three-service deployment
└── requirements.txt                 # Python dependencies for the API and core services
```

## Layer responsibilities

### `core/` — the only place business logic lives

Every service in `core/` is a class with one primary public method. Routers call core services; they do not implement logic themselves. Nothing outside `core/` touches SQLite directly — all DB access goes through `core/db.py`.

The `MarkdownChecklist` pattern in `core/markdown_list.py` is the canonical example: `todo.py`, `media.py`, and `libros.py` are all thin wrappers over the same shared base, differing only in file path and section names. New checklist types should follow this pattern.

### `api/routers/` — HTTP translation only

Each router file contains one or two endpoints. The pattern is always: parse request body, call a `core/` service or `core/db` function, return a Pydantic response model. Error handling is limited to catching exceptions and raising `HTTPException`.

No service instance should be created inside a router at import time if it depends on settings that may not be resolved yet — the `RAGService` instance in `query.py` is an exception since it has no `__init__` side effects.

### `telegram_bot/` — a separate deployable

The bot directory is self-contained with its own `Dockerfile` and `requirements.txt`. It has no dependency on `core/` or `api/`. All intelligence lives in the backend — the bot is purely a transport layer. State (pending actions, todos, etc.) is stored server-side.

### `vault_mcp/` — MCP surface

`server.py` defines all 19 tools. `app.py` is a thin ASGI wrapper that solves a specific infrastructure problem (DNS rebinding protection in FastMCP). No business logic belongs here.

### `prompts/` — LLM configuration as data

Prompt files control LLM behavior. The classify prompt defines the exact JSON keys the model must return and their constraints. Generate prompts specify the Markdown structure for each note type. These files are the primary mechanism for tuning output quality without code changes.

### What does not belong where

- Do not add business logic to `api/routers/`. If a computation is non-trivial, it belongs in `core/`.
- Do not import from `core/` in `telegram_bot/`. The bot communicates with the backend over HTTP only.
- Do not write directly to the vault or `_review/` from routers. The `MDGeneratorService` and `review.py` manage those paths.
- Do not add a new checklist type (todo/media/libros pattern) without subclassing `MarkdownChecklist`.
