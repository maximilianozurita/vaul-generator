"""
core/libros.py — Manage the single Libros.md file in the vault.

Tracks books to read. All operations read and write the file
directly; no DB table is involved.
"""

from core.config import settings
from core.markdown_list import MarkdownChecklist

_HEADER = """\
---
tipo: libros
updated: {updated}
---

# Libros

## Por Leer

## Leídos
"""

_checklist = MarkdownChecklist(
	file_path=settings.VAULT_PATH / "ToDos" / "Libros.md",
	header_template=_HEADER,
	pending_section="Por Leer",
	done_section="Leídos",
)

add_item = _checklist.add_item
get_pending = _checklist.get_pending
mark_done = _checklist.mark_done
