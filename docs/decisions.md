# Technical decisions

## Separate Telegram bot container

The Telegram bot runs as its own container with its own `Dockerfile` and `requirements.txt`, depending only on `python-telegram-bot` and `httpx`. It communicates with the backend exclusively over HTTP.

The alternative — running the bot inside the same process as FastAPI — would couple the bot's startup to the API's lifespan (embedding model warm-up, DB init) and create a monolith that is harder to restart independently. Separating them means a bot restart does not interrupt in-flight API requests, and the bot can be upgraded without rebuilding the full API image.

## Human approval step before embedding

Generated notes land in `_review/` and must be explicitly approved before they are embedded into ChromaDB. This is a deliberate gate: LLM-generated content is imperfect, and allowing unreviewed notes into the search index would degrade RAG quality over time.

The tradeoff is friction — the user must run `/aprobar` for every note. The design assumes the vault owner is the primary user and values quality over automation speed.

## LLM output is validated, not trusted

`ClassifyService` validates that all required keys are present in the JSON response and that `tipo` is one of the four valid values. If the LLM returns malformed JSON, it retries once with an explicit reminder to return valid JSON. `MDGeneratorService` checks that generated Markdown contains YAML frontmatter before writing to disk.

This catches the most common failure modes (the model adding prose before the JSON, wrapping output in markdown fences, omitting required fields) without requiring a complex structured output library. Temperature=0 reduces but does not eliminate these failures.

## Prefix overrides force note type

Prefixes `/concepto`, `/journal`, `/proyecto`, `/investigar` bypass LLM type classification. The LLM still infers `nombre`, `area`, `tags`, `related`, and `resumen` from the cleaned text — only `tipo` is forced.

This is more reliable than telling the LLM "if the message starts with /concepto, set tipo=concepto" inside the prompt, because prefix parsing happens in Python before the LLM call, making it deterministic. It also means new prefixes can be added without prompt engineering.

## Three deduplication outcomes instead of two

When a similar note exists, the behavior differs by `tipo`:
- `concepto`, `journal`, `proyecto`: generate an `{nombre}_append.md` patch for the user to review
- `investigacion`: skip generation entirely and return `action=exists` pointing to the existing note

The rationale: investigacion notes are typically research on a specific topic and are usually complete. Appending to them frequently produces low-value patches. Concept and project notes, by contrast, evolve over time, and an append patch is a meaningful contribution.

## ChromaDB for vector storage, not a hosted service

ChromaDB runs embedded in the same process as FastAPI, persisting to a local directory. The alternative (Pinecone, Weaviate, etc.) would add a network dependency, latency, and cost for a single-user system. The embedding model (`all-MiniLM-L6-v2`) is also local — the entire search path works without external calls once the model is downloaded.

The tradeoff: the embedding model adds ~90MB to the memory footprint and ~30s to cold start. This is acceptable for a homelab deployment; it would not be acceptable in a multi-tenant or serverless context.

## `lru_cache` for LLM and embeddings

Both `get_llm()` and `get_embeddings()` are decorated with `@lru_cache(maxsize=1)`. They load once per process and are reused across all requests. This is safe because both objects are stateless and thread-safe.

The consequence: changing LLM provider at runtime requires a process restart. This is an acceptable constraint for a service where the LLM provider is set via environment variable.

## SQLite with WAL mode

SQLite in WAL (Write-Ahead Logging) mode allows concurrent readers without blocking writes. For this system's access pattern — many reads from the RAG path and occasional writes from the pipeline — WAL is a better fit than the default journal mode.

A hosted database (PostgreSQL) would be the alternative for multi-process or high-concurrency scenarios. This is a single-user system where SQLite's operational simplicity (no separate server, single file, easy backup) outweighs its concurrency limitations.

## MCP Host header rewrite

FastMCP's DNS rebinding protection rejects HTTP requests where the `Host` header does not match `localhost`. When Claude Desktop or another MCP client connects from outside the container, the `Host` header contains the host's IP address, causing 403 responses.

`vault_mcp/app.py` wraps the ASGI app and rewrites `Host: localhost:8014` on every incoming request. This is a narrow workaround for a private-network deployment assumption — the MCP server is not intended to be exposed to the public internet.

## Chunking on `##` headers with paragraph fallback

Chunks map to Markdown sections (one chunk per `##` header). This preserves semantic coherence: each chunk is about a single topic within a note. When a section exceeds 1500 characters, it is split at double-newline (paragraph) boundaries.

Alternative: fixed-size token windows (the typical approach in RAG tutorials). Rejected because it produces chunks that cut mid-sentence or mid-concept, reducing retrieval precision for structured Markdown notes that already have meaningful section boundaries.

## Chunk text is self-contained

Every chunk text is prefixed with `"Nota: {concepto}. Sección: {seccion}.\n\n"`. This makes each chunk interpretable without the surrounding document — the LLM in the RAG answer step does not need to look up the source note to understand the context.

## `MarkdownChecklist` shared base class

`todo.py`, `media.py`, and `libros.py` all manage two-section Markdown files (pending items / done items) with identical logic differing only in file path and section header names. The shared `MarkdownChecklist` class in `core/markdown_list.py` was extracted specifically to avoid three copies of the same add/list/mark-done logic. Tests patch `_checklist._file` to redirect I/O to a temp path without touching the real vault files.

## `pending_actions` table for two-step bot commands

The `/tarea` command requires the user to select a project from a numbered list before adding the task — a two-step interaction. Rather than keeping this state in the bot process (which would be lost on restart), the payload is written to a `pending_actions` table keyed by `chat_id`. A subsequent numeric reply resolves the pending action by reading from the table.

This pattern keeps the bot stateless and makes multi-step flows resilient to bot restarts.

## `SKIP_SECTIONS_BY_TIPO` in chunker

Project notes have sections like `"Tareas"` and `"Stack / Herramientas"` that are frequently updated and contain low-signal content for semantic search (task lists, technology names). Embedding these would pollute search results with stale data. The `SKIP_SECTIONS_BY_TIPO` dict in `chunker.py` excludes these sections at chunk time. The exclusion list is per-tipo and empty by default for other types.
