"""
core/logger.py — Shared logger factory.

Creates named loggers that write to logs/<name>.log and stdout.
Works both inside Docker (logs/ mounted as volume) and as cron scripts.

Log files:
  logs/access.log     — HTTP requests (FastAPI middleware)
  logs/pipeline.log   — classify + md_generator
  logs/embeddings.log — chunking + embedding operations
  logs/vault_sync.log — vault sync git operations
  logs/rag.log        — RAG search + answer queries
"""

import logging
import sys
from functools import lru_cache
from pathlib import Path

LOGS_DIR = Path(__file__).parent.parent / "logs"

_FMT = logging.Formatter(
	"%(asctime)s [%(levelname)s] %(name)s — %(message)s",
	datefmt="%Y-%m-%d %H:%M:%S",
)


@lru_cache(maxsize=None)
def get_logger(name: str) -> logging.Logger:
	"""
	Return a cached logger that writes to logs/{name}.log and stdout.
	Safe to call multiple times — handlers are added only once.
	"""
	LOGS_DIR.mkdir(parents=True, exist_ok=True)

	logger = logging.getLogger(f"pkm.{name}")
	if logger.handlers:
		return logger

	logger.setLevel(logging.DEBUG)

	fh = logging.FileHandler(LOGS_DIR / f"{name}.log", encoding="utf-8")
	fh.setFormatter(_FMT)
	logger.addHandler(fh)

	ch = logging.StreamHandler(sys.stdout)
	ch.setFormatter(_FMT)
	logger.addHandler(ch)

	logger.propagate = False
	return logger
