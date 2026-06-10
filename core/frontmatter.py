"""
core/frontmatter.py — YAML frontmatter parsing utilities.
"""

import re


def extract_frontmatter_tags(content: str) -> list[str]:
	"""Extract tags list from YAML frontmatter. Returns [] on parse failure."""
	match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
	if not match:
		return []
	frontmatter = match.group(1)

	inline = re.search(r"^tags:\s*\[([^\]]*)\]", frontmatter, re.MULTILINE)
	if inline:
		raw = inline.group(1)
		return [t.strip().strip('"').strip("'") for t in raw.split(",") if t.strip()]

	block_match = re.search(r"^tags:\s*\n((?:\s+-\s+\S.*\n?)+)", frontmatter, re.MULTILINE)
	if block_match:
		return [re.sub(r"^\s+-\s+", "", line).strip() for line in block_match.group(1).splitlines() if line.strip()]

	return []


def has_frontmatter(content: str) -> bool:
	"""Return True if content starts with a YAML frontmatter block."""
	return content.startswith("---")
