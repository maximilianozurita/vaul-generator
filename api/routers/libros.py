"""
api/routers/libros.py — Libros management endpoints.

POST /libros       — add a book to Libros.md
GET  /libros       — list pending books
POST /libros/done  — mark a book as read
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

import core.libros as libros_svc
from core.logger import get_logger

log = get_logger("pipeline")
router = APIRouter()


class AddLibroRequest(BaseModel):
	text: str


class AddLibroResponse(BaseModel):
	ok: bool
	message: str


class LibroItem(BaseModel):
	index: int
	text: str


class ListLibrosResponse(BaseModel):
	items: list[LibroItem]
	total: int


class DoneLibroRequest(BaseModel):
	index: int


class DoneLibroResponse(BaseModel):
	ok: bool
	message: str


@router.post("", response_model=AddLibroResponse)
def add_libro(req: AddLibroRequest) -> AddLibroResponse:
	text = req.text.strip()
	if not text:
		raise HTTPException(status_code=422, detail="El texto no puede estar vacío.")
	libros_svc.add_item(text)
	log.info(f"libro added: {text!r}")
	return AddLibroResponse(ok=True, message="✓ Agregado a Libros.")


@router.get("", response_model=ListLibrosResponse)
def list_libros() -> ListLibrosResponse:
	items = libros_svc.get_pending()
	return ListLibrosResponse(
		items=[LibroItem(index=i["index"], text=i["text"]) for i in items],
		total=len(items),
	)


@router.post("/done", response_model=DoneLibroResponse)
def mark_done(req: DoneLibroRequest) -> DoneLibroResponse:
	ok = libros_svc.mark_done(req.index)
	if not ok:
		raise HTTPException(status_code=404, detail=f"No existe un libro pendiente en la posición {req.index}.")
	log.info(f"libro done index={req.index}")
	return DoneLibroResponse(ok=True, message="✓ Marcado como leído.")
