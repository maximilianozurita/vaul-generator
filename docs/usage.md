# Usage guide

This document covers day-to-day use of vault-generator. It assumes the service is already running (see [installation.md](installation.md)).

## Telegram bot — main interface

The bot works in two modes: free-text messages and slash commands.

### Capturing a free-text message

Any message that does not start with `/` is saved to the inbox and processed immediately:

1. Message is stored in SQLite (`inbox` table)
2. LLM classifies it into `tipo`, `nombre`, `area`, `tags`, `related`, `resumen`
3. A Markdown note is generated in `_review/`
4. Bot replies with the note name, tipo, and area

```
User: La regularización L2 penaliza los pesos grandes reduciendo el overfitting
Bot: ✓ Nota Regularización L2 (concepto, área: Tech/ML) lista para revisión.
```

### Forcing a note type with a prefix

Prepend a command to bypass LLM type inference:

```
/concepto   → forces tipo=concepto
/journal    → forces tipo=journal
/proyecto   → forces tipo=proyecto
/investigar → forces tipo=investigacion
```

Example: `/investigar transformers en visión computacional` — the LLM classifies the rest of the text but `tipo` is always set to `investigacion`.

### Reviewing and approving notes

After notes are generated, they wait in `_review/`:

```
/review           — lists all pending notes grouped by area
/aprobar <nombre> — moves the note to the vault and triggers chunking + embedding
```

Example:
```
User: /review
Bot: Notas pendientes:
     Tech/ML
       • Regularización L2
       • Dropout en Redes Neuronales
     journal
       • 2026-06-09

User: /aprobar Regularización L2
Bot: ✓ 'Regularización L2' movida al vault.
```

The `nombre` must match the filename stem exactly (case-sensitive). After approval, the note is chunked and embedded automatically — it becomes searchable immediately.

### Semantic search and Q&A

```
/buscar <query>                — full RAG: semantic search + LLM-synthesized answer
/buscar solo <query>           — raw chunk search only, no LLM synthesis
/buscar tipo:<tipo> <query>    — filter results to one note type
```

Examples:
```
/buscar cómo funciona el mecanismo de atención
/buscar solo regularización
/buscar tipo:proyecto estado del vault-generator
```

The response includes the LLM answer and source note names.

### Ingesting a YouTube video

```
/yt <youtube-url>
```

Extracts the video transcript (Spanish preferred, falls back to English), classifies the content as `tipo=investigacion`, and generates a note in `_review/Investigacion/`. The video must have subtitles available.

Example:
```
User: /yt https://www.youtube.com/watch?v=abc123
Bot: ✓ Nota Attention Is All You Need (investigacion) lista para revisión.
```

### Managing todos

```
/todo <texto>     — add an item to ToDo.md in the vault
/todos            — list all pending todos with 1-based indices
/done <índice>    — mark a todo as done
```

### Managing media watchlist

```
/media <texto>        — add a series or film to Media.md
/medias               — list pending items
/mediadone <índice>   — mark as watched
```

### Managing reading list

```
/libro <texto>        — add a book to Libros.md
/libros               — list pending books
/librodone <índice>   — mark as read
```

### Managing projects and tasks

```
/proyectos              — list all project notes
/proyecto <descripción> — create a new project note via the full pipeline
/tarea <Proyecto | tarea description> — add a task to a project
/tareas [proyecto]      — list pending tasks (- [ ] items) from project notes
```

The `/tarea` command accepts a pipe-separated format: `Proyecto | descripción de la tarea`. If the project name is ambiguous, the bot lists all projects and waits for a numeric reply to resolve the selection.

### Importing from files

```
/import
```

Processes all `.md` files in `{VAULT_PATH}/_import/` through the classify → generate-md pipeline, then removes them from `_import/`. Useful for bulk importing notes from another source.

```
/prompt
```

Returns the `chat_import_template.txt` content — a template for formatting multi-item imports via Telegram.

---

## MCP interface — for Claude

When the MCP server is running (`vault-mcp` on port 8014), Claude can use the vault as a knowledge base through 19 tools. Tool names are in Spanish to match the vault's domain language.

### Core tools

| Tool | What it does |
|---|---|
| `agregar_mensaje(content)` | Full pipeline: inbox → classify → generate-md → `_review/` |
| `listar_pendientes_revision()` | Lists notes awaiting approval |
| `aprobar_nota(nombre)` | Approves a note and triggers chunking + embedding |
| `clasificar(content)` | Preview classification without generating a file |
| `buscar(query, top_k, filter_tipo)` | Semantic search with RAG answer |
| `buscar_chunks(query, top_k, filter_tipo)` | Raw chunk search without LLM synthesis |
| `ingestar_youtube(url)` | YouTube transcript ingestion |

### Checklist tools

| Tool | What it does |
|---|---|
| `agregar_todo(text)` | Add todo |
| `listar_todos()` | List pending todos |
| `completar_todo(index)` | Mark todo done |
| `agregar_media(text)` | Add to watchlist |
| `listar_media()` | List watchlist |
| `completar_media(index)` | Mark as watched |
| `agregar_libro(text)` | Add to reading list |
| `listar_libros()` | List reading list |
| `completar_libro(index)` | Mark as read |

### Project tools

| Tool | What it does |
|---|---|
| `listar_proyectos()` | List all project notes with paths |
| `tareas_proyecto(project_path)` | Get pending tasks from a project |
| `agregar_tarea(project_path, task)` | Add a task to a project |

---

## Note types and vault structure

Notes are organized by `tipo` and `area` in the vault:

| tipo | Default location in vault | When to use |
|---|---|---|
| `concepto` | `{area}/` (e.g., `Tech/IA/`) | Evergreen knowledge, definitions, explanations |
| `journal` | `journal/` | Daily notes, reflections, time-stamped entries |
| `proyecto` | `Proyectos/` | Active projects with tasks and status |
| `investigacion` | `Investigacion/` | Research on a specific topic, YouTube transcripts |

In `_review/`, the structure mirrors the vault layout. Append patches are named `{nombre}_append.md`.

---

## Common flows

### "I want to capture something I just read"

Send it as free text or with `/concepto` prefix. If a note on the same topic already exists, the system generates an append patch instead of a duplicate.

### "I want to search my notes"

Use `/buscar <query>`. For narrow searches, add `tipo:concepto` or another tipo filter.

### "I approved a note but it's not appearing in search"

Search uses ChromaDB embeddings. A note only becomes searchable after approval triggers chunking and embedding. Check if the approval succeeded with `/review` (the note should no longer appear there). If the note still does not appear in search, check `logs/embeddings.log`.

### "I want to add a task to an existing project"

Use `/tarea ProjectName | task description`. The bot fuzzy-matches the project name; if multiple projects match, it asks you to select one by number.
