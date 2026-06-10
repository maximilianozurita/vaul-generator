# Testing

## Running tests

```bash
# Full suite
pytest tests/ -v

# Single file
pytest tests/test_classify.py -v

# Single test
pytest tests/test_classify.py::TestExtractPrefix::test_concepto_prefix -v
```

## Test coverage by file

| File | What it tests |
|---|---|
| `test_classify.py` | `_extract_prefix()` — all prefixes, case insensitivity, unknown prefixes; `VALID_TIPOS` contents; `ClassifyResult` key set |
| `test_chunker.py` | `ChunkerService.chunk_file()` — single and multiple sections, empty section skipping, large-section paragraph splitting, WikiLink extraction, vault-relative `fuente` path, tipo inference from path and frontmatter |
| `test_markdown_list.py` | `MarkdownChecklist` — add, list, mark-done, edge cases (empty file, out-of-range index, already-done items) |
| `test_todo.py` / `test_media.py` / `test_libros.py` | Per-module behavior; patches `core.<module>._checklist._file` to redirect I/O to `tmp_path` |
| `test_db.py` | All SQLite functions via a real temp database: `insert_inbox`, `get_unprocessed_inbox`, `mark_processed`, `insert_note`, `set_note_vault_path`, `get_notes_pending_embedding`, `insert_chunk`, `delete_chunks_by_file` |
| `test_frontmatter.py` | `extract_frontmatter_tags()` and `has_frontmatter()` — valid frontmatter, missing frontmatter, malformed YAML |
| `test_rag.py` | `RAGService.search()` and `.answer()` with mocked ChromaDB; verifies chunk shape, no-results handling, source deduplication |
| `test_md_generator_helpers.py` | Pure helpers: `_strip_fences()` (code fence removal, preamble stripping), `_normalize()`, `_get_note_path()` for all four tipos |
| `test_approve_note.py` | Merge logic: `_merge_sections()`, `_split_sections()`, `_join_sections()` |
| `test_api_inbox.py` | `POST /inbox`, `GET /inbox/unprocessed`, mark-processed, mark-error via `TestClient` |
| `test_api_todos.py` | `GET /todo`, `POST /todo`, `POST /todo/done` via `TestClient` |
| `test_api_media.py` | Same pattern for `/media` endpoints |
| `test_api_libros.py` | Same pattern for `/libros` endpoints |
| `test_api_projects.py` | `GET /projects`, task endpoints via `TestClient` |
| `test_api_validation.py` | Request validation edge cases: invalid `source`, missing required fields |

## Testing strategy

**Real SQLite, no database mocking.** `test_db.py` and all API tests create a real SQLite database in pytest's `tmp_path`. This verifies actual SQL, constraints, and WAL behavior rather than mock call signatures.

**Checklist tests use file redirection, not mocking.** `test_todo.py`, `test_media.py`, and `test_libros.py` patch `_checklist._file` to point to a temp path. This tests actual file read/write without touching the real vault.

**No LLM or ChromaDB calls in unit tests.** `test_rag.py` mocks ChromaDB. `test_classify.py` and `test_chunker.py` test pure functions and parsing logic that do not require LLM calls. Live LLM calls are too slow and non-deterministic for unit tests.

**API tests suppress startup side effects.** The `client` fixture in `conftest.py` patches `get_embeddings`, `init_db`, and `Settings.validate_runtime` so `TestClient` can construct the FastAPI app without a real vault path or API key:

```python
@pytest.fixture
def client():
    with patch("core.embeddings.get_embeddings"), \
         patch("core.db.init_db"), \
         patch("core.config.Settings.validate_runtime"):
        from api.server import app
        from fastapi.testclient import TestClient
        return TestClient(app, raise_server_exceptions=False)
```

## Known issues

The `test_api_*` files may fail with import or compatibility errors if the installed FastAPI or Pydantic version has API changes. This is a pre-existing issue unrelated to the project's own code — check `requirements.txt` version pins if you see unexpected failures in API tests after a dependency upgrade.
