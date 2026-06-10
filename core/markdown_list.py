"""
core/markdown_list.py — Shared base for Markdown checklist files.

Implements the two-section pattern used by ToDo.md, Media.md, and Libros.md:
one section for pending items ('- [ ] text') and one for done items ('- [x] text').
"""

import re
from datetime import datetime
from pathlib import Path


class MarkdownChecklist:
	"""
	Manages a single Markdown file with a pending section and a done section.

	Callers wrap this with module-level functions to preserve the existing API.
	"""

	def __init__(
		self,
		file_path: Path,
		header_template: str,
		pending_section: str,
		done_section: str,
	) -> None:
		self._file = file_path
		self._header = header_template
		self._pending = pending_section
		self._done = done_section

	def _init_file(self) -> None:
		if not self._file.exists():
			self._file.parent.mkdir(parents=True, exist_ok=True)
			self._file.write_text(
				self._header.format(updated=datetime.now().strftime("%Y-%m-%d %H:%M")),
				encoding="utf-8",
			)

	def _read(self) -> str:
		self._init_file()
		return self._file.read_text(encoding="utf-8")

	def _write(self, content: str) -> None:
		self._file.write_text(content, encoding="utf-8")

	def _update_timestamp(self, content: str) -> str:
		now = datetime.now().strftime("%Y-%m-%d %H:%M")
		return re.sub(r"^updated:.*$", f"updated: {now}", content, flags=re.MULTILINE)

	def _parse_pending(self, content: str) -> list[str]:
		in_section = False
		items: list[str] = []
		for line in content.splitlines():
			if re.match(rf"^## {re.escape(self._pending)}\s*$", line):
				in_section = True
				continue
			if in_section and re.match(r"^## ", line):
				break
			if in_section and line.startswith("- [ ] "):
				items.append(line[6:])
		return items

	def _find_insert_position(self, lines: list[str], section: str) -> int:
		"""Return the line index at which to insert a new item in `section`."""
		section_idx = next(
			(i for i, l in enumerate(lines) if re.match(rf"^## {re.escape(section)}\s*$", l)),
			None,
		)
		if section_idx is None:
			raise ValueError(f"{self._file.name} is missing '## {section}' section")
		insert_at = section_idx + 1
		for i in range(section_idx + 1, len(lines)):
			if re.match(r"^## ", lines[i]):
				insert_at = i
				break
			if lines[i].startswith("- [ ] ") or lines[i].startswith("- [x] "):
				insert_at = i + 1
			elif lines[i].strip() == "":
				insert_at = i + 1
		return insert_at

	def add_item(self, text: str) -> None:
		"""Append a new pending item."""
		content = self._read()
		lines = content.splitlines()
		insert_at = self._find_insert_position(lines, self._pending)
		lines.insert(insert_at, f"- [ ] {text.strip()}")
		new_content = self._update_timestamp("\n".join(lines))
		self._write(new_content.rstrip() + "\n")

	def get_pending(self) -> list[dict]:
		"""Return pending items as [{"index": 1, "text": "..."}, ...]."""
		content = self._read()
		items = self._parse_pending(content)
		return [{"index": i + 1, "text": t} for i, t in enumerate(items)]

	def mark_done(self, index: int) -> bool:
		"""
		Mark the N-th pending item (1-based) as done.
		Returns True if the item was found and moved to the done section.
		"""
		content = self._read()
		items = self._parse_pending(content)
		if index < 1 or index > len(items):
			return False
		target_text = items[index - 1]
		lines = content.splitlines()
		try:
			lines.remove(f"- [ ] {target_text}")
		except ValueError:
			return False
		insert_at = self._find_insert_position(lines, self._done)
		lines.insert(insert_at, f"- [x] {target_text}")
		new_content = self._update_timestamp("\n".join(lines))
		self._write(new_content.rstrip() + "\n")
		return True
