"""
api/routers/prompts.py — GET /prompt/{name}

Returns the content of a prompt template file from prompts/.
Used by Telegram commands to fetch templates without hardcoding them.
"""

from pathlib import Path

from fastapi import APIRouter, HTTPException

router = APIRouter()

PROMPTS_DIR = Path(__file__).parent.parent.parent / "prompts"

_ALLOWED = {
	"chat-import": "chat_import_template.txt",
}


@router.get("/{name}")
def get_prompt(name: str) -> dict:
	filename = _ALLOWED.get(name)
	if not filename:
		raise HTTPException(status_code=404, detail=f"Prompt '{name}' no encontrado")
	path = PROMPTS_DIR / filename
	if not path.exists():
		raise HTTPException(status_code=404, detail=f"Archivo de prompt no encontrado: {filename}")
	return {"name": name, "content": path.read_text(encoding="utf-8")}
