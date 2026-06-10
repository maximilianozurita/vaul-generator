"""
api/routers/answer.py — POST /answer

Receives a query + pre-retrieved chunks, generates an LLM answer with citations.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from core.rag import RAGService

router = APIRouter()
_service = RAGService()


class AnswerRequest(BaseModel):
	query: str
	chunks: list[dict]


class AnswerResponse(BaseModel):
	answer: str
	sources: list[str]


@router.post("/", response_model=AnswerResponse)
def answer(req: AnswerRequest) -> AnswerResponse:
	try:
		answer_text, sources = _service.answer(req.query, req.chunks)
		return AnswerResponse(answer=answer_text, sources=sources)
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))
