"""
core/media.py — Manage the single Media.md file in the vault.

Tracks series and movies to watch. All operations read and write the file
directly; no DB table is involved.
"""

from core.config import settings
from core.markdown_list import MarkdownChecklist

_HEADER = """\
---
tipo: media
updated: {updated}
---

# Media

## Por Ver

## Visto
"""

_checklist = MarkdownChecklist(
	file_path=settings.VAULT_PATH / "ToDos" / "Media.md",
	header_template=_HEADER,
	pending_section="Por Ver",
	done_section="Visto",
)

add_item = _checklist.add_item
get_pending = _checklist.get_pending
mark_done = _checklist.mark_done
