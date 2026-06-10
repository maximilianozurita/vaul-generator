"""
api/routers/review.py — /review endpoints

GET  /review/pending  — list .md files in review/, grouped by area
POST /review/approve  — approve a note: move review/ → vault, update DB
"""

import shutil
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from core.config import settings
from core.db import get_conn
from core.logger import get_logger

log = get_logger("review")

REVIEW_PATH = settings.REVIEW_PATH
VAULT_PATH = settings.VAULT_PATH

router = APIRouter()


class ReviewFile(BaseModel):
	nombre: str
	area: str
	path: str
	is_append: bool


class ReviewPendingResponse(BaseModel):
	total: int
	files: list[ReviewFile]


class ApproveRequest(BaseModel):
	nombre: str   # stem of the file, e.g. "Transformers"


class ApproveResponse(BaseModel):
	ok: bool
	vault_path: str
	message: str


@router.get("/pending", response_model=ReviewPendingResponse)
def get_pending_review() -> ReviewPendingResponse:
	files: list[ReviewFile] = []

	if not REVIEW_PATH.exists():
		return ReviewPendingResponse(total=0, files=[])

	for md_file in sorted(REVIEW_PATH.rglob("*.md")):
		relative = md_file.relative_to(REVIEW_PATH)
		area = str(relative.parent) if str(relative.parent) != "." else "raiz"
		files.append(ReviewFile(
			nombre=md_file.stem,
			area=area,
			path=str(md_file),
			is_append=md_file.stem.endswith("_append"),
		))

	return ReviewPendingResponse(total=len(files), files=files)


@router.post("/approve", response_model=ApproveResponse)
def approve_note(req: ApproveRequest) -> ApproveResponse:
	if not REVIEW_PATH.exists():
		raise HTTPException(status_code=404, detail="review/ folder not found")

	matches = [f for f in REVIEW_PATH.rglob("*.md") if f.stem == req.nombre]

	if not matches:
		raise HTTPException(status_code=404, detail=f"No note named '{req.nombre}' in review/")

	if len(matches) > 1:
		paths = ", ".join(str(m.relative_to(REVIEW_PATH)) for m in matches)
		raise HTTPException(
			status_code=409,
			detail=f"Multiple matches for '{req.nombre}': {paths}. Be more specific.",
		)

	review_file = matches[0]
	rel = review_file.relative_to(REVIEW_PATH)
	dest = VAULT_PATH / rel
	dest.parent.mkdir(parents=True, exist_ok=True)

	shutil.copy2(review_file, dest)

	vault_relative = str(dest.relative_to(VAULT_PATH))
	_update_db(review_file, vault_relative)

	review_file.unlink()

	return ApproveResponse(ok=True, vault_path=vault_relative, message=f"✓ '{req.nombre}' movida al vault.")


def _update_db(review_path: Path, vault_relative: str) -> None:
	review_str = str(review_path.resolve())
	with get_conn() as conn:
		row = conn.execute(
			"SELECT id FROM notes WHERE review_path = ?", (review_str,)
		).fetchone()
		if row:
			conn.execute(
				"UPDATE notes SET vault_path = ? WHERE id = ?",
				(vault_relative, row["id"]),
			)
