"""
api/routers/todos.py — ToDo management endpoints.

POST /todo       — add an item to ToDo.md
GET  /todo       — list pending items
POST /todo/done  — mark an item as done
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

import core.todo as todo_svc
from core.logger import get_logger

log = get_logger("pipeline")
router = APIRouter()


class AddTodoRequest(BaseModel):
	text: str


class AddTodoResponse(BaseModel):
	ok: bool
	message: str


class TodoItem(BaseModel):
	index: int
	text: str


class ListTodosResponse(BaseModel):
	todos: list[TodoItem]
	total: int


class DoneTodoRequest(BaseModel):
	index: int


class DoneTodoResponse(BaseModel):
	ok: bool
	message: str


@router.post("", response_model=AddTodoResponse)
def add_todo(req: AddTodoRequest) -> AddTodoResponse:
	text = req.text.strip()
	if not text:
		raise HTTPException(status_code=422, detail="El texto del todo no puede estar vacío.")
	todo_svc.add_item(text)
	log.info(f"todo added: {text!r}")
	return AddTodoResponse(ok=True, message="✓ Todo agregado.")


@router.get("", response_model=ListTodosResponse)
def list_todos() -> ListTodosResponse:
	items = todo_svc.get_pending()
	return ListTodosResponse(
		todos=[TodoItem(index=i["index"], text=i["text"]) for i in items],
		total=len(items),
	)


@router.post("/done", response_model=DoneTodoResponse)
def mark_done(req: DoneTodoRequest) -> DoneTodoResponse:
	ok = todo_svc.mark_done(req.index)
	if not ok:
		raise HTTPException(status_code=404, detail=f"No existe un todo pendiente en la posición {req.index}.")
	log.info(f"todo done index={req.index}")
	return DoneTodoResponse(ok=True, message="✓ Todo completado.")
