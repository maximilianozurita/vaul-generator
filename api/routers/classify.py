"""
api/routers/classify.py — POST /classify

Receives raw text + source, returns classification result.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from core.classify import ClassifyResult, ClassifyService

router = APIRouter()
_service = ClassifyService()


class ClassifyRequest(BaseModel):
	content: str
	source: str = "telegram"


class ClassifyResponse(BaseModel):
	tipo: str
	nombre: str
	area: str
	tags: list[str]
	related: list[str]
	resumen: str
	fuente: str
	raw_input: str


@router.post("/", response_model=ClassifyResponse)
def classify(req: ClassifyRequest) -> ClassifyResponse:
	try:
		result = _service.classify(req.content, req.source)
		return ClassifyResponse(**result)
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))
