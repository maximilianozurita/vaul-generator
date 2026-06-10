"""
api/routers/generate_chunks.py — POST /generate-chunks

Receives a vault_file (relative path from vault root),
returns the list of chunks ready for embedding.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from core.chunker import Chunk, ChunkerService
from core.config import settings

router = APIRouter()
_service = ChunkerService()

VAULT_PATH = settings.VAULT_PATH


class GenerateChunksRequest(BaseModel):
	vault_file: str   # relative to vault root, e.g. "Tech/IA/Transformers.md"
	note_id: int = 0  # if provided, fills chunk.note_id


class GenerateChunksResponse(BaseModel):
	chunks: list[dict]
	count: int


@router.post("/", response_model=GenerateChunksResponse)
def generate_chunks(req: GenerateChunksRequest) -> GenerateChunksResponse:
	file_path = (VAULT_PATH / req.vault_file).resolve()
	if not file_path.is_relative_to(VAULT_PATH.resolve()):
		raise HTTPException(status_code=400, detail="Invalid file path")
	if not file_path.exists():
		raise HTTPException(status_code=404, detail=f"File not found: {req.vault_file}")
	try:
		chunks = _service.chunk_file(file_path, VAULT_PATH)
		# Inject note_id if provided
		if req.note_id:
			for c in chunks:
				c["note_id"] = req.note_id
		return GenerateChunksResponse(chunks=[dict(c) for c in chunks], count=len(chunks))
	except Exception as e:
		raise HTTPException(status_code=500, detail=str(e))
