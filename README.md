# vault-generator

## Documentation

| | |
|---|---|
| [Architecture](docs/architecture.md) | System design, components and data flow |
| [Structure](docs/structure.md) | Project organization and module responsibilities |
| [Installation](docs/installation.md) | Requirements and steps to run the project |
| [Technical decisions](docs/decisions.md) | Trade-offs and design justifications |
| [Usage guide](docs/usage.md) | Telegram bot commands, MCP tools, and common flows |
| [API](docs/api.md) | HTTP endpoints, request/response schemas and examples |
| [Testing](docs/testing.md) | How to run tests and what they cover |

---

## Description

vault-generator automates a Spanish-language Personal Knowledge Management (PKM) system built around an Obsidian vault. Raw text arrives through a Telegram bot or HTTP API, an LLM classifies it and generates a structured Markdown note, the note is chunked and embedded into ChromaDB, and a RAG pipeline serves semantic search and Q&A over the entire vault.

The problem it solves: capturing ideas, research, todos, and project tasks from a messaging interface and turning them into well-structured, searchable knowledge without manual formatting or filing.

Typical use: send a Telegram message describing something you learned, receive back a classified Markdown note waiting in `_review/`, approve it with `/aprobar`, and later retrieve it with `/buscar`.

## Quick start

```bash
# 1. Clone and set up environment
git clone <repo-url> vault_generator
cd vault_generator
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure
cp .env.example .env
# Edit .env — set VAULT_PATH, GOOGLE_API_KEY (or OPENROUTER_API_KEY), TELEGRAM_BOT_TOKEN

# 3. Initialize database
python3 -c "from core.db import init_db; init_db()"

# 4. Run
uvicorn api.server:app --host 0.0.0.0 --port 8000 --reload
```

Or with Docker:

```bash
docker-compose up -d
```

## Technologies used

**Backend / API**
- FastAPI + Uvicorn — HTTP server and routing
- Pydantic v2 — request/response validation and settings management

**LLM and AI**
- LangChain — prompt chaining, output parsing
- Google Gemini / OpenRouter — LLM providers (configurable, with cross-provider fallback)
- `sentence-transformers/all-MiniLM-L6-v2` — local embedding model (HuggingFace)
- ChromaDB — vector store for semantic search

**Storage**
- SQLite (WAL mode) — inbox, notes, chunks, pending actions, processing log
- Obsidian Markdown vault — source of truth for knowledge

**Interfaces**
- python-telegram-bot v22 — Telegram bot frontend
- FastMCP — MCP server exposing vault tools to Claude and other AI clients
- `youtube-transcript-api` — YouTube ingestion

**Infrastructure**
- Docker / Docker Compose — three-service deployment (API, MCP server, Telegram bot)

## Quick installation

1. Copy `.env.example` to `.env` and fill in `VAULT_PATH`, LLM credentials, and `TELEGRAM_BOT_TOKEN`
2. `pip install -r requirements.txt` then `python3 -c "from core.db import init_db; init_db()"`
3. `uvicorn api.server:app --host 0.0.0.0 --port 8000` (or `docker-compose up -d`)

Full instructions: [docs/installation.md](docs/installation.md)

## Architecture summary

Three deployed services communicate over an internal Docker network: the **Telegram bot** forwards user commands to the **FastAPI backend**, which runs the classify-generate-chunk-embed pipeline and stores results in SQLite and ChromaDB. The **MCP server** exposes the same backend as 19 tools consumable by Claude via the Model Context Protocol.

Full diagram and component breakdown: [docs/architecture.md](docs/architecture.md)

## Project structure

```
vault_generator/
├── api/            # FastAPI app and routers (thin HTTP wrappers)
├── core/           # All business logic: classify, generate, chunk, embed, RAG
├── telegram_bot/   # Standalone bot container, proxies commands to the API
├── vault_mcp/      # FastMCP server — 19 tools over Streamable HTTP
├── prompts/        # Plain-text LLM prompt templates
├── templates/      # Markdown templates for journal and proyecto notes
├── tests/          # pytest suite
├── data/           # SQLite DB, ChromaDB, schema.sql (gitignored runtime data)
└── logs/           # Rotating log files per component
```

Full breakdown: [docs/structure.md](docs/structure.md)
