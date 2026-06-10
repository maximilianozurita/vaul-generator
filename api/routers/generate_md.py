"""
api/routers/generate_md.py — POST /generate-md

Receives a ClassifyResult + inbox_id, generates the .md note (or an append
patch if similar content already exists), writes it to /review, inserts a
notes row, returns the review path and action taken.
"""

from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from core.classify import ClassifyResult
from core.md_generator import MDGeneratorService

router = APIRouter()
_service = MDGeneratorService()


class GenerateMdRequest(BaseModel):
	classify_result: dict  # ClassifyResult serialized
	inbox_id: int


class GenerateMdResponse(BaseModel):
	review_path: str
	note_id: int
	nombre: str
	tipo: str
	action: str          # "created" | "appended" | "exists"
	existing_path: str | None = None  # set when action == "appended" or "exists"


@router.post("/", response_model=GenerateMdResponse)
def generate_md(req: GenerateMdRequest) -> GenerateMdResponse:
	try:
		classify_result = ClassifyResult(**req.classify_result)
		_, file_path, note_id, action, existing_path = _service.generate(
			classify_result, req.inbox_id
		)
		return GenerateMdResponse(
			review_path=str(file_path) if file_path else "",
			note_id=note_id,
			nombre=classify_result["nombre"],
			tipo=classify_result["tipo"],
			action=action,
			existing_path=existing_path,
		)
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))
