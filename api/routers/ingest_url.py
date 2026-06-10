"""
api/routers/ingest_url.py — POST /ingest-url

Extracts content from a YouTube URL, runs it through the full
classify → generate-md pipeline, and returns the result.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from core.logger import get_logger

log = get_logger("ingest_url")

router = APIRouter()


class IngestURLRequest(BaseModel):
	url: str
	fuente: str = "telegram"


class IngestURLResponse(BaseModel):
	action: str  # created | appended | exists
	review_path: str
	note_id: int
	nombre: str
	tipo: str
	area: str
	url: str
	existing_path: str | None = None


@router.post("/", response_model=IngestURLResponse)
def ingest_url(req: IngestURLRequest) -> IngestURLResponse:
	from core.url_loader import URLLoaderService
	from core.classify import ClassifyService
	from core.md_generator import MDGeneratorService
	import core.db as db

	try:
		formatted_text = URLLoaderService().load(req.url)
	except ValueError as e:
		raise HTTPException(status_code=422, detail=str(e))
	except RuntimeError as e:
		log.error(f"ingest_url — error de red: {e}")
		raise HTTPException(status_code=500, detail=str(e))

	inbox_id = db.insert_inbox(formatted_text, source=req.fuente, metadata={"url": req.url})
	db.mark_processed(inbox_id)

	try:
		classify_result = ClassifyService().classify(formatted_text, req.fuente)
		_, review_path, note_id, action, existing_path = MDGeneratorService().generate(
			classify_result, inbox_id
		)
	except Exception as e:
		log.error(f"ingest_url — error en pipeline: {e}", exc_info=True)
		raise HTTPException(status_code=500, detail=f"Error procesando el video: {e}")

	log.info(f"ingest_url — {req.url} → {action} ({classify_result['nombre']})")

	return IngestURLResponse(
		action=action,
		review_path=str(review_path),
		note_id=note_id,
		nombre=classify_result["nombre"],
		tipo=classify_result["tipo"],
		area=classify_result["area"],
		url=req.url,
		existing_path=str(existing_path) if existing_path else None,
	)
