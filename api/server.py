"""
api/server.py — FastAPI application.

Mounts all routers and warms up the HuggingFace embeddings model on startup
so it's ready for the first batch request without cold-start delay.

Run:
	uvicorn api.server:app --host 0.0.0.0 --port 8000 --reload
"""

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from api.routers import answer, classify, generate_chunks, generate_embeddings
from api.routers import generate_md, import_run, inbox, ingest_url, libros, media, projects, prompts, query, review, search, todos
from core.db import init_db
from core.logger import get_logger

access_log = get_logger("access")


@asynccontextmanager
async def lifespan(app: FastAPI):
	from core.config import settings
	settings.validate_runtime()
	init_db()
	from core.embeddings import get_embeddings
	get_embeddings()
	yield


app = FastAPI(
	title="PKM API",
	description="vault-generator — Ingesta, procesamiento, chunking, embeddings y RAG.",
	version="1.0.0",
	lifespan=lifespan,
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
	start = time.perf_counter()
	response = await call_next(request)
	ms = round((time.perf_counter() - start) * 1000)
	access_log.info(f"{request.method} {request.url.path} → {response.status_code} ({ms}ms)")
	return response


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

# Inbox + notes management (Workflows 1 & 2)
app.include_router(inbox.router, tags=["inbox"])

# Processing pipeline (Workflow 2)
app.include_router(classify.router, prefix="/classify", tags=["classify"])
app.include_router(generate_md.router, prefix="/generate-md", tags=["generate"])

# Chunking + embedding pipeline (Workflow 3)
app.include_router(generate_chunks.router, prefix="/generate-chunks", tags=["chunks"])
app.include_router(generate_embeddings.router, prefix="/generate-embeddings", tags=["embeddings"])

# Review management
app.include_router(review.router, prefix="/review", tags=["review"])

# Import pipeline (_import/ → classify → generate-md → _review/)
app.include_router(import_run.router, prefix="/import", tags=["import"])

# URL ingestion (YouTube → transcript → classify → generate-md)
app.include_router(ingest_url.router, prefix="/ingest-url", tags=["ingest"])

# Projects — list, add tasks, pending actions
app.include_router(projects.router, prefix="/projects", tags=["projects"])
app.include_router(projects.pending_router, prefix="/pending-actions", tags=["projects"])

# ToDo management
app.include_router(todos.router, prefix="/todo", tags=["todo"])

# Media (series y películas) management
app.include_router(media.router, prefix="/media", tags=["media"])

# Libros management
app.include_router(libros.router, prefix="/libros", tags=["libros"])

# RAG query pipeline (Workflow 4)
app.include_router(search.router, prefix="/search", tags=["rag"])
app.include_router(answer.router, prefix="/answer", tags=["rag"])
app.include_router(query.router, prefix="/query", tags=["rag"])


# Prompt templates
app.include_router(prompts.router, prefix="/prompt", tags=["prompts"])


@app.get("/health")
def health() -> dict:
	return {"status": "ok", "version": "1.0.0"}
