"""
api/routers/projects.py — /projects and /pending-actions endpoints

GET  /projects                  — list all proyecto notes (vault + review)
POST /tasks/add                 — append "- [ ] task" to ## Plan de acción
GET  /pending-actions/{chat_id} — get pending action for a Telegram chat
POST /pending-actions           — save pending action
DELETE /pending-actions/{chat_id} — clear pending action
"""

import json
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from core.config import settings
from core.db import get_conn
from core.frontmatter import extract_frontmatter_tags

VAULT_PATH = settings.VAULT_PATH
REVIEW_PATH = settings.REVIEW_PATH

router = APIRouter()


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class ProjectItem(BaseModel):
	nombre: str
	path: str
	area: str
	source: str  # "vault" or "review"


class AddTaskRequest(BaseModel):
	project_path: str
	task: str


class AddTaskResponse(BaseModel):
	ok: bool
	message: str


class PendingTasksResponse(BaseModel):
	project_path: str
	tasks: list[str]


class PendingActionRequest(BaseModel):
	chat_id: str
	action_type: str
	payload: dict


class PendingActionResponse(BaseModel):
	ok: bool


class PendingActionData(BaseModel):
	chat_id: str
	action_type: str
	payload: dict


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _is_proyecto(md_file: Path) -> bool:
	"""Return True if the .md file is a proyecto note based on its frontmatter tags."""
	try:
		text = md_file.read_text(encoding="utf-8")
	except Exception:
		return False
	tags = extract_frontmatter_tags(text)
	return "proyecto" in [t.lower() for t in tags]


def _scan_projects(base: Path, source: str) -> list[ProjectItem]:
	if not base.exists():
		return []
	results = []
	for md_file in sorted(base.rglob("*.md")):
		if md_file.stem.endswith("_append"):
			continue
		if not _is_proyecto(md_file):
			continue
		relative = md_file.relative_to(base)
		area = str(relative.parent) if str(relative.parent) != "." else "raiz"
		results.append(ProjectItem(
			nombre=md_file.stem,
			path=str(md_file.resolve()),
			area=area,
			source=source,
		))
	return results


def _get_pending_tasks(md_path: Path) -> list[str]:
	"""Return text of all '- [ ]' items in ## Plan de acción section."""
	lines = md_path.read_text(encoding="utf-8").splitlines()
	in_plan = False
	tasks: list[str] = []
	for line in lines:
		stripped = line.strip()
		if stripped == "## Plan de acción":
			in_plan = True
			continue
		if in_plan:
			if stripped.startswith("## "):
				break
			if stripped.startswith("- [ ] "):
				tasks.append(stripped[6:])
	return tasks


def _add_task_to_plan(md_path: Path, task: str) -> None:
	"""Insert '- [ ] task' at end of ## Plan de acción section."""
	lines = md_path.read_text(encoding="utf-8").splitlines(keepends=True)

	in_plan = False
	insert_at = None

	for i, line in enumerate(lines):
		stripped = line.strip()
		if stripped == "## Plan de acción":
			in_plan = True
			continue
		if in_plan:
			if stripped.startswith("## "):  # next section starts
				insert_at = i
				break
			if stripped.startswith("- ["):  # task item — keep advancing
				insert_at = i + 1

	if insert_at is None and in_plan:
		# Section found but no tasks yet, or section runs to EOF
		insert_at = len(lines)

	if insert_at is None:
		raise ValueError("Sección '## Plan de acción' no encontrada en el archivo")

	task_line = f"- [ ] {task}\n"
	lines.insert(insert_at, task_line)
	md_path.write_text("".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# /projects
# ---------------------------------------------------------------------------

@router.get("", response_model=list[ProjectItem])
def list_projects() -> list[ProjectItem]:
	"""Return all proyecto notes from vault and review folders."""
	projects = _scan_projects(VAULT_PATH / "Proyectos", "vault") + _scan_projects(REVIEW_PATH, "review")
	return projects


# ---------------------------------------------------------------------------
# /tasks/add
# ---------------------------------------------------------------------------

@router.get("/tasks", response_model=PendingTasksResponse)
def get_pending_tasks(project_path: str) -> PendingTasksResponse:
	md_path = Path(project_path).resolve()
	vault_root = VAULT_PATH.resolve()
	review_root = REVIEW_PATH.resolve()
	if not (md_path.is_relative_to(vault_root) or md_path.is_relative_to(review_root)):
		raise HTTPException(status_code=400, detail="Ruta de archivo inválida")
	if not md_path.exists():
		raise HTTPException(status_code=404, detail=f"Archivo no encontrado: {project_path}")
	return PendingTasksResponse(project_path=str(md_path), tasks=_get_pending_tasks(md_path))


@router.post("/tasks/add", response_model=AddTaskResponse)
def add_task(req: AddTaskRequest) -> AddTaskResponse:
	md_path = Path(req.project_path).resolve()
	vault_root = VAULT_PATH.resolve()
	review_root = REVIEW_PATH.resolve()
	if not (md_path.is_relative_to(vault_root) or md_path.is_relative_to(review_root)):
		raise HTTPException(status_code=400, detail="Ruta de archivo inválida")
	if not md_path.exists():
		raise HTTPException(status_code=404, detail=f"Archivo no encontrado: {req.project_path}")

	try:
		_add_task_to_plan(md_path, req.task.strip())
	except ValueError as exc:
		raise HTTPException(status_code=422, detail=str(exc))

	return AddTaskResponse(ok=True, message=f"✓ Tarea agregada a {md_path.stem}")


# ---------------------------------------------------------------------------
# /pending-actions
# ---------------------------------------------------------------------------

pending_router = APIRouter()


@pending_router.get("/{chat_id}", response_model=PendingActionData)
def get_pending_action(chat_id: str) -> PendingActionData:
	with get_conn() as conn:
		row = conn.execute(
			"SELECT * FROM pending_actions WHERE chat_id = ?", (chat_id,)
		).fetchone()
	if not row:
		raise HTTPException(status_code=404, detail="No pending action for this chat")
	return PendingActionData(
		chat_id=row["chat_id"],
		action_type=row["action_type"],
		payload=json.loads(row["payload_json"]),
	)


@pending_router.post("", response_model=PendingActionResponse)
def save_pending_action(req: PendingActionRequest) -> PendingActionResponse:
	with get_conn() as conn:
		conn.execute(
			"""INSERT OR REPLACE INTO pending_actions (chat_id, action_type, payload_json)
			   VALUES (?, ?, ?)""",
			(req.chat_id, req.action_type, json.dumps(req.payload, ensure_ascii=False)),
		)
	return PendingActionResponse(ok=True)


@pending_router.delete("/{chat_id}", response_model=PendingActionResponse)
def delete_pending_action(chat_id: str) -> PendingActionResponse:
	with get_conn() as conn:
		conn.execute("DELETE FROM pending_actions WHERE chat_id = ?", (chat_id,))
	return PendingActionResponse(ok=True)
