"""
api/routers/generate_embeddings.py — POST /generate-embeddings

Receives a list of chunks + note_id, embeds them into ChromaDB,
inserts metadata into SQLite.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from core.embeddings import EmbeddingsService

router = APIRouter()
_service = EmbeddingsService()


class GenerateEmbeddingsRequest(BaseModel):
	chunks: list[dict]
	note_id: int


class GenerateEmbeddingsResponse(BaseModel):
	embedded_count: int
	chunk_ids: list[str]


@router.post("/", response_model=GenerateEmbeddingsResponse)
def generate_embeddings(req: GenerateEmbeddingsRequest) -> GenerateEmbeddingsResponse:
	try:
		count = _service.embed_chunks(req.chunks, req.note_id)
		chunk_ids = [c["id"] for c in req.chunks]
		return GenerateEmbeddingsResponse(embedded_count=count, chunk_ids=chunk_ids)
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))
