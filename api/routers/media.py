"""
api/routers/media.py — Media (series y películas) management endpoints.

POST /media       — add an item to Media.md
GET  /media       — list pending items
POST /media/done  — mark an item as watched
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

import core.media as media_svc
from core.logger import get_logger

log = get_logger("pipeline")
router = APIRouter()


class AddMediaRequest(BaseModel):
	text: str


class AddMediaResponse(BaseModel):
	ok: bool
	message: str


class MediaItem(BaseModel):
	index: int
	text: str


class ListMediaResponse(BaseModel):
	items: list[MediaItem]
	total: int


class DoneMediaRequest(BaseModel):
	index: int


class DoneMediaResponse(BaseModel):
	ok: bool
	message: str


@router.post("", response_model=AddMediaResponse)
def add_media(req: AddMediaRequest) -> AddMediaResponse:
	text = req.text.strip()
	if not text:
		raise HTTPException(status_code=422, detail="El texto no puede estar vacío.")
	media_svc.add_item(text)
	log.info(f"media added: {text!r}")
	return AddMediaResponse(ok=True, message="✓ Agregado a Media.")


@router.get("", response_model=ListMediaResponse)
def list_media() -> ListMediaResponse:
	items = media_svc.get_pending()
	return ListMediaResponse(
		items=[MediaItem(index=i["index"], text=i["text"]) for i in items],
		total=len(items),
	)


@router.post("/done", response_model=DoneMediaResponse)
def mark_done(req: DoneMediaRequest) -> DoneMediaResponse:
	ok = media_svc.mark_done(req.index)
	if not ok:
		raise HTTPException(status_code=404, detail=f"No existe un ítem pendiente en la posición {req.index}.")
	log.info(f"media done index={req.index}")
	return DoneMediaResponse(ok=True, message="✓ Marcado como visto.")
