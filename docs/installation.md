# Installation

## Prerequisites

- Python 3.11 (the Dockerfile uses `python:3.11-slim`; older versions are not tested)
- An Obsidian vault directory accessible on the host
- At least one LLM API key: Google AI (Gemini) or OpenRouter
- A Telegram bot token (required only for the Telegram interface)
- Docker and Docker Compose (for containerized deployment)

## Option A — local development

### 1. Clone and create the virtual environment

```bash
git clone <repo-url> vault_generator
cd vault_generator
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in at minimum:

```dotenv
# Required
VAULT_PATH=/absolute/path/to/your/obsidian/vault
GOOGLE_API_KEY=AIzaSy...          # if using Gemini (default)
TELEGRAM_BOT_TOKEN=xxx:YYY        # if running the bot

# Defaults that work as-is for local dev
LLM_PROVIDER=gemini
LLM_MODEL=gemini-2.5-flash
CHROMA_DB_PATH=/absolute/path/to/vault_generator/data/chroma_db
SQLITE_DB_PATH=/absolute/path/to/vault_generator/data/inbox.db
API_HOST=0.0.0.0
API_PORT=8000
```

`REVIEW_PATH` defaults to `{VAULT_PATH}/_review` if not set.

### 3. Initialize the database

```bash
python3 -c "from core.db import init_db; init_db()"
```

This creates `data/inbox.db` with the schema from `data/schema.sql`. It is idempotent — safe to re-run.

### 4. Run the API server

```bash
uvicorn api.server:app --host 0.0.0.0 --port 8000 --reload
```

### 5. Run the Telegram bot (optional, separate terminal)

```bash
cd telegram_bot
pip install -r requirements.txt   # if not already installed
# The bot reads TELEGRAM_BOT_TOKEN and API_BASE_URL from the root .env
python main.py
```

The bot's `config.py` reads `VAULT_API_URL` which defaults to `http://localhost:8000` for local dev.

### 6. Run the MCP server (optional, separate terminal)

```bash
uvicorn vault_mcp.app:app --host 0.0.0.0 --port 8014
```

### 7. Verify everything works

```bash
curl http://localhost:8000/health
# {"status":"ok","version":"1.0.0"}

curl -X POST http://localhost:8000/classify/ \
  -H "Content-Type: application/json" \
  -d '{"content": "La atención en transformers permite al modelo relacionar tokens distantes", "source": "api"}'
```

## Option B — Docker Compose

This is the recommended deployment. Three containers start in the correct order with the right network configuration.

### 1. Configure environment variables

```bash
cp .env.example .env
# Edit .env — same variables as above
```

Additional variable needed for Docker:

```dotenv
FASTAPI_URL=http://vault-generator:8000   # internal container-to-container URL
```

The `VAULT_PATH` variable is used as a bind mount — the same absolute path must exist on the host and is mounted at the same path inside the container.

### 2. Start all services

```bash
docker-compose up -d
```

Services started:
- `vault-generator` on port 8000 — the API backend
- `vault-mcp` on port 8014 — MCP server
- `telegram-hub` — Telegram bot (no exposed port, uses long-polling)

### 3. Verify

```bash
docker-compose ps
curl http://localhost:8000/health
docker-compose logs vault-generator --tail 50
```

The first startup takes longer because the sentence-transformers model (~90MB) downloads to `~/.cache/huggingface` (or the path in `HF_CACHE_DIR`).

## Environment variable reference

| Variable | Required | Default | Description |
|---|---|---|---|
| `VAULT_PATH` | Yes | — | Absolute path to Obsidian vault root |
| `REVIEW_PATH` | No | `{VAULT_PATH}/_review` | Where generated notes are staged |
| `LLM_PROVIDER` | No | `gemini` | `gemini` or `openrouter` |
| `LLM_MODEL` | No | `gemini-2.5-flash` | Model ID; use `free` with openrouter for fallback chain |
| `GOOGLE_API_KEY` | If Gemini | — | Google AI Studio API key |
| `OPENROUTER_API_KEY` | If OpenRouter | — | OpenRouter API key |
| `TELEGRAM_BOT_TOKEN` | If bot | — | BotFather token |
| `TELEGRAM_CHAT_ID` | No | — | Optional, for direct notifications |
| `CHROMA_DB_PATH` | No | `data/chroma_db` | ChromaDB persistence directory |
| `SQLITE_DB_PATH` | No | `data/inbox.db` | SQLite database file path |
| `API_HOST` | No | `0.0.0.0` | FastAPI bind host |
| `API_PORT` | No | `8000` | FastAPI port |
| `FASTAPI_URL` | MCP/Docker | `http://vault-generator:8000` | Internal URL used by MCP server |
| `MCP_BASE_URL` | No | `http://localhost:8001` | Public URL of MCP server |
| `MCP_ADMIN_PASSWORD` | No | — | Password for MCP OAuth form |
| `MCP_JWT_SECRET` | No | — | JWT signing secret (generate with `openssl rand -hex 32`) |
| `GIT_ROOT` | No | `VAULT_PATH` | Path for git operations on the vault |
| `DROPBOX_PY` | No | — | Path to Dropbox CLI helper script |
| `HF_CACHE_DIR` | No | `~/.cache/huggingface` | HuggingFace model cache (used in docker-compose.yml) |

## Database migrations

For existing databases that predate schema changes, two migration helpers are available:

```bash
# Add embedded_at column to notes (one-time)
python3 -c "from core.db import migrate_notes_embedded_at; migrate_notes_embedded_at()"

# Add 'investigacion' to tipo CHECK constraint (one-time, recreates notes and chunks tables)
python3 -c "from core.db import migrate_tipo_check; migrate_tipo_check()"
```

Both are idempotent — they check whether the migration is needed before running.
