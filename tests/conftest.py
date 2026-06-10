"""Shared fixtures for all test modules."""

import pytest
from unittest.mock import patch


@pytest.fixture
def client():
	"""FastAPI TestClient with startup side-effects suppressed."""
	with patch("core.embeddings.get_embeddings"), \
		 patch("core.db.init_db"), \
		 patch("core.config.Settings.validate_runtime"):
		from api.server import app
		from fastapi.testclient import TestClient
		return TestClient(app, raise_server_exceptions=False)
