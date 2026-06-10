"""
api/routers/import_run.py — POST /import/run

Processes all .md files in VAULT_PATH/_import/, running each through the
classify → generate-md pipeline, then archives to _import/_done/.
"""

import shutil
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel

from core.config import settings
from core.logger import get_logger

log = get_logger("import_run")

IMPORT_DIR = settings.VAULT_PATH / "_import"
DONE_DIR = IMPORT_DIR / "_done"

router = APIRouter()


class ImportResult(BaseModel):
	file: str
	action: str  # created | appended | duplicate | error
	note_path: str | None = None
	error: str | None = None


class ImportRunResponse(BaseModel):
	processed: int
	results: list[ImportResult]


@router.post("/run", response_model=ImportRunResponse)
def run_import() -> ImportRunResponse:
	from core.classify import ClassifyService
	from core.md_generator import MDGeneratorService
	import core.db as db

	IMPORT_DIR.mkdir(parents=True, exist_ok=True)
	DONE_DIR.mkdir(parents=True, exist_ok=True)

	pending = sorted(f for f in IMPORT_DIR.glob("*.md") if f.is_file())
	results: list[ImportResult] = []

	for file_path in pending:
		try:
			content = file_path.read_text(encoding="utf-8").strip()
			if not content:
				results.append(ImportResult(file=file_path.name, action="error", error="archivo vacío"))
				continue

			classify_result = ClassifyService().classify(content, source="api")
			inbox_id = db.insert_inbox(content, source="api", metadata={"import_file": file_path.name})
			db.mark_processed(inbox_id)

			_, review_path, _, action, existing_path = MDGeneratorService().generate(classify_result, inbox_id)

			stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
			dest = DONE_DIR / f"{file_path.stem}_{stamp}{file_path.suffix}"
			shutil.move(str(file_path), dest)

			results.append(ImportResult(
				file=file_path.name,
				action=action,
				note_path=str(review_path or existing_path),
			))
			log.info(f"import/run — {file_path.name} → {action}")

		except Exception as e:
			log.error(f"import/run — error procesando {file_path.name}: {e}", exc_info=True)
			results.append(ImportResult(file=file_path.name, action="error", error=str(e)))

	return ImportRunResponse(processed=len(pending), results=results)
