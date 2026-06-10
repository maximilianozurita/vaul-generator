"""
core/todo.py — Manage the single ToDo.md file in the vault.

All operations read and write the file directly; no DB table is involved.
"""

from core.config import settings
from core.markdown_list import MarkdownChecklist

_HEADER = """\
---
tipo: todo
updated: {updated}
---

# ToDo

## Pendientes

## Completados
"""

_checklist = MarkdownChecklist(
	file_path=settings.VAULT_PATH / "ToDos" / "ToDo.md",
	header_template=_HEADER,
	pending_section="Pendientes",
	done_section="Completados",
)

add_item = _checklist.add_item
get_pending = _checklist.get_pending
mark_done = _checklist.mark_done
