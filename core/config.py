"""
core/config.py — Centralized settings via Pydantic BaseSettings.

All required env vars are declared here. Missing required vars raise an
error at import time (startup), not silently at the first request.
"""

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_FILE = Path(__file__).parent.parent / ".env"


class Settings(BaseSettings):
	model_config = SettingsConfigDict(
		env_file=_ENV_FILE,
		env_file_encoding="utf-8",
		extra="ignore",
	)

	# LLM
	LLM_PROVIDER: str = "gemini"
	LLM_MODEL: str = "gemini-2.5-flash"
	GOOGLE_API_KEY: str = ""
	OPENROUTER_API_KEY: str = ""

	# Paths
	VAULT_PATH: Path
	GIT_ROOT: Path | None = None
	REVIEW_PATH: Path | None = None
	CHROMA_DB_PATH: Path = Path(__file__).parent.parent / "data" / "chroma_db"
	SQLITE_DB_PATH: Path = Path(__file__).parent.parent / "data" / "inbox.db"

	# Telegram
	TELEGRAM_BOT_TOKEN: str = ""
	TELEGRAM_CHAT_ID: str = ""

	# API base URL (override when bot runs in a separate container)
	API_BASE_URL: str = "http://localhost:8000"

	# Dropbox CLI
	DROPBOX_PY: str | None = None

	# MCP Server
	FASTAPI_URL: str = "http://vault-generator:8000"
	MCP_PORT: int = 8014

	@field_validator("REVIEW_PATH", mode="before")
	@classmethod
	def default_review_path(cls, v, info):
		if v is None:
			vault = info.data.get("VAULT_PATH")
			if vault:
				return Path(vault) / "_review"
		return v

	@field_validator("GIT_ROOT", mode="before")
	@classmethod
	def default_git_root(cls, v, info):
		if v is None:
			return info.data.get("VAULT_PATH")
		return v

	def validate_runtime(self) -> None:
		"""Call at startup to assert required credentials are set."""
		errors: list[str] = []
		if not self.VAULT_PATH.exists():
			errors.append(f"VAULT_PATH does not exist: {self.VAULT_PATH}")
		if self.LLM_PROVIDER == "gemini" and not self.GOOGLE_API_KEY:
			errors.append("GOOGLE_API_KEY is required when LLM_PROVIDER=gemini")
		if self.LLM_PROVIDER == "openrouter" and not self.OPENROUTER_API_KEY:
			errors.append("OPENROUTER_API_KEY is required when LLM_PROVIDER=openrouter")
		if errors:
			raise RuntimeError("Config errors:\n" + "\n".join(f"  • {e}" for e in errors))


settings = Settings()
