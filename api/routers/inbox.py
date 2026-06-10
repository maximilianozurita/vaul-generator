"""
api/routers/inbox.py — Inbox and notes management endpoints.

Endpoints:
  POST /inbox                        — insert raw message
  GET  /inbox/unprocessed            — list unprocessed items
  POST /inbox/{id}/mark-processed    — mark item processed
  POST /inbox/{id}/mark-error        — mark item with error
  GET  /notes/pending-embedding      — notes approved but not embedded
  POST /notes/{id}/mark-embedded     — mark note embedded (no-op, tracked via chunks)
"""

import json

from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel

import core.db as db

router = APIRouter()


# ---------------------------------------------------------------------------
# Inbox
# ---------------------------------------------------------------------------

class InboxCreateRequest(BaseModel):
	content: str
	source: str = "telegram"
	metadata: dict = {}


class InboxCreateResponse(BaseModel):
	inbox_id: int


@router.post("/inbox", response_model=InboxCreateResponse)
def create_inbox(req: InboxCreateRequest) -> InboxCreateResponse:
	if req.source not in ("telegram", "api"):
		raise HTTPException(status_code=422, detail=f"Invalid source: {req.source!r}")
	inbox_id = db.insert_inbox(req.content, req.source, req.metadata)
	return InboxCreateResponse(inbox_id=inbox_id)


@router.get("/inbox/unprocessed")
def get_unprocessed(limit: int = 20) -> dict:
	items = db.get_unprocessed_inbox(limit)
	# Parse metadata_json for convenience
	for item in items:
		item["metadata"] = json.loads(item.get("metadata_json", "{}"))
	return {"items": items}


@router.post("/inbox/{inbox_id}/mark-processed")
def mark_processed(inbox_id: int = Path(...)) -> dict:
	db.mark_processed(inbox_id)
	return {"ok": True}


@router.post("/inbox/{inbox_id}/mark-error")
def mark_error(inbox_id: int = Path(...), detail: str = "") -> dict:
	db.mark_processed(inbox_id, error=detail)
	return {"ok": True}


# ---------------------------------------------------------------------------
# Notes
# ---------------------------------------------------------------------------

@router.get("/notes/pending-embedding")
def get_pending_embedding() -> dict:
	items = db.get_notes_pending_embedding()
	return {"items": items}


@router.post("/notes/{note_id}/mark-embedded")
def mark_embedded(note_id: int = Path(...)) -> dict:
	db.mark_note_embedded(note_id)
	return {"ok": True}


@router.post("/notes/{note_id}/set-vault-path")
def set_vault_path(note_id: int = Path(...), vault_path: str = "") -> dict:
	"""Called by approve_note.py after moving a file from /review to vault."""
	if not vault_path:
		raise HTTPException(status_code=422, detail="vault_path is required")
	db.set_note_vault_path(note_id, vault_path)
	return {"ok": True}
