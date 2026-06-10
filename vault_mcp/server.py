"""
vault_mcp/server.py — FastMCP tool definitions.

All 19 tools are thin proxies to the vault-generator FastAPI server.
They read FASTAPI_URL from settings at call time so the value is resolved
after the container starts (not at import time).

Naming convention: Spanish names to match the vault's Spanish-language domain.
"""

import json

import httpx
from mcp.server.fastmcp import FastMCP

from core.config import settings

mcp = FastMCP("Vault Generator")

_TIMEOUT = 60  # LLM calls can be slow


def _api(path: str) -> str:
	return f"{settings.FASTAPI_URL}{path}"


# ---------------------------------------------------------------------------
# Search & RAG
# ---------------------------------------------------------------------------

@mcp.tool()
async def buscar(query: str, top_k: int = 5, filter_tipo: str = "") -> str:
	"""Búsqueda semántica en el vault con respuesta RAG generada por LLM.

	Retorna una respuesta sintetizada junto con las fuentes.
	filter_tipo puede ser: concepto, journal, proyecto, investigacion (o vacío para todos).
	"""
	payload: dict = {"query": query, "top_k": top_k}
	if filter_tipo:
		payload["filter_tipo"] = filter_tipo
	async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
		r = await client.post(_api("/query/"), json=payload)
		r.raise_for_status()
	data = r.json()
	lines = [f"**Respuesta:** {data['answer']}", ""]
	if data.get("sources"):
		lines.append("**Fuentes:**")
		for src in data["sources"]:
			lines.append(f"- {src}")
	return "\n".join(lines)


@mcp.tool()
async def buscar_chunks(query: str, top_k: int = 5, filter_tipo: str = "") -> str:
	"""Retorna los chunks más similares sin generar respuesta LLM.

	Útil para inspeccionar qué notas existen sobre un tema.
	filter_tipo puede ser: concepto, journal, proyecto, investigacion (o vacío).
	"""
	payload: dict = {"query": query, "top_k": top_k}
	if filter_tipo:
		payload["filter_tipo"] = filter_tipo
	async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
		r = await client.post(_api("/search/"), json=payload)
		r.raise_for_status()
	chunks = r.json().get("chunks", [])
	if not chunks:
		return "No se encontraron resultados."
	lines = []
	for i, c in enumerate(chunks, 1):
		lines.append(f"**[{i}] {c['concepto']} › {c['seccion']}** (score: {c.get('score', 0):.3f})")
		lines.append(f"Fuente: `{c['fuente']}`")
		lines.append(c["texto"][:400] + ("..." if len(c["texto"]) > 400 else ""))
		lines.append("")
	return "\n".join(lines)


# ---------------------------------------------------------------------------
# Inbox & notes pipeline
# ---------------------------------------------------------------------------

@mcp.tool()
async def agregar_mensaje(content: str) -> str:
	"""Procesa un mensaje por el pipeline completo: inbox → clasificar → generar nota en _review/.

	La nota queda pendiente de aprobación humana (usar aprobar_nota para moverla al vault).
	"""
	async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
		# 1. Save to inbox
		r = await client.post(_api("/inbox"), json={"content": content, "source": "api"})
		r.raise_for_status()
		inbox_id = r.json()["inbox_id"]

		# 2. Classify
		r = await client.post(_api("/classify/"), json={"content": content, "source": "api"})
		r.raise_for_status()
		classify_result = r.json()

		# 3. Generate markdown
		r = await client.post(_api("/generate-md/"), json={
			"classify_result": classify_result,
			"inbox_id": inbox_id,
		})
		r.raise_for_status()
	data = r.json()
	action = data.get("action", "unknown")
	nombre = data.get("nombre", "")
	tipo = classify_result.get("tipo", "")
	area = classify_result.get("area", "")

	if action == "created":
		return f"✓ Nota creada: **{nombre}** ({tipo}, área: {area})\nPendiente de revisión en `_review/`. Usá `aprobar_nota` para moverla al vault."
	if action == "appended":
		return f"✓ Patch de actualización generado para: **{nombre}** ({tipo})\nRevisá `_review/` para aprobar el append."
	if action == "exists":
		return f"La nota **{nombre}** ya existe en el vault (no se creó duplicado).\nRuta existente: `{data.get('existing_path', '')}`"
	return f"Procesado (action={action}): {nombre}"


@mcp.tool()
async def listar_pendientes_revision() -> str:
	"""Lista todas las notas en _review/ que esperan aprobación humana.

	Retorna nombre, área y tipo de archivo (nota nueva o append).
	"""
	async with httpx.AsyncClient(timeout=30) as client:
		r = await client.get(_api("/review/pending"))
		r.raise_for_status()
	data = r.json()
	total = data.get("total", 0)
	files = data.get("files", [])
	if not files:
		return "No hay notas pendientes de revisión."
	lines = [f"**{total} nota(s) pendiente(s) de revisión:**", ""]
	for f in files:
		tag = " [APPEND]" if f.get("is_append") else ""
		lines.append(f"- **{f['nombre']}**{tag} — área: {f.get('area', '?')}")
	lines.append("\nUsá `aprobar_nota(nombre)` para mover una nota al vault.")
	return "\n".join(lines)


@mcp.tool()
async def aprobar_nota(nombre: str) -> str:
	"""Aprueba una nota pendiente en _review/ y la mueve al vault de Obsidian.

	Dispara automáticamente el pipeline de chunking y embedding.
	El parámetro 'nombre' es el nombre de la nota sin extensión (ej: 'LangChain').
	"""
	async with httpx.AsyncClient(timeout=60) as client:
		r = await client.post(_api("/review/approve"), json={"nombre": nombre})
		r.raise_for_status()
	data = r.json()
	if data.get("ok"):
		return f"✓ Nota **{nombre}** aprobada y movida al vault.\nRuta: `{data.get('vault_path', '')}`\n{data.get('message', '')}"
	return f"Error al aprobar {nombre}: {data}"


# ---------------------------------------------------------------------------
# Todo management
# ---------------------------------------------------------------------------

@mcp.tool()
async def agregar_todo(text: str) -> str:
	"""Agrega un ítem a la lista de todos pendientes en ToDo.md del vault."""
	async with httpx.AsyncClient(timeout=15) as client:
		r = await client.post(_api("/todo"), json={"text": text})
		r.raise_for_status()
	return f"✓ Todo agregado: {text}"


@mcp.tool()
async def listar_todos() -> str:
	"""Lista todos los ítems pendientes en ToDo.md con sus índices."""
	async with httpx.AsyncClient(timeout=15) as client:
		r = await client.get(_api("/todo"))
		r.raise_for_status()
	data = r.json()
	todos = data.get("todos", [])
	if not todos:
		return "No hay todos pendientes."
	lines = [f"**{data.get('total', len(todos))} todo(s) pendiente(s):**", ""]
	for t in todos:
		lines.append(f"{t['index']}. {t['text']}")
	return "\n".join(lines)


@mcp.tool()
async def completar_todo(index: int) -> str:
	"""Marca un todo como completado dado su índice (1-based).

	Usá listar_todos() para ver los índices actuales.
	"""
	async with httpx.AsyncClient(timeout=15) as client:
		r = await client.post(_api("/todo/done"), json={"index": index})
		r.raise_for_status()
	data = r.json()
	if data.get("ok"):
		return f"✓ Todo #{index} marcado como completado."
	return f"No se encontró el todo #{index}."


# ---------------------------------------------------------------------------
# Media management (series y películas)
# ---------------------------------------------------------------------------

@mcp.tool()
async def agregar_media(text: str) -> str:
	"""Agrega una serie o película a la lista de media pendiente en Media.md."""
	async with httpx.AsyncClient(timeout=15) as client:
		r = await client.post(_api("/media"), json={"text": text})
		r.raise_for_status()
	return f"✓ Media agregada: {text}"


@mcp.tool()
async def listar_media() -> str:
	"""Lista todas las series/películas pendientes de ver."""
	async with httpx.AsyncClient(timeout=15) as client:
		r = await client.get(_api("/media"))
		r.raise_for_status()
	data = r.json()
	items = data.get("items", [])
	if not items:
		return "No hay media pendiente."
	lines = [f"**{data.get('total', len(items))} ítem(s) pendiente(s):**", ""]
	for item in items:
		lines.append(f"{item['index']}. {item['text']}")
	return "\n".join(lines)


@mcp.tool()
async def completar_media(index: int) -> str:
	"""Marca una serie/película como vista dado su índice (1-based).

	Usá listar_media() para ver los índices actuales.
	"""
	async with httpx.AsyncClient(timeout=15) as client:
		r = await client.post(_api("/media/done"), json={"index": index})
		r.raise_for_status()
	data = r.json()
	if data.get("ok"):
		return f"✓ Media #{index} marcada como vista."
	return f"No se encontró el ítem #{index}."


# ---------------------------------------------------------------------------
# Books management
# ---------------------------------------------------------------------------

@mcp.tool()
async def agregar_libro(text: str) -> str:
	"""Agrega un libro a la lista de lectura pendiente en Libros.md."""
	async with httpx.AsyncClient(timeout=15) as client:
		r = await client.post(_api("/libros"), json={"text": text})
		r.raise_for_status()
	return f"✓ Libro agregado: {text}"


@mcp.tool()
async def listar_libros() -> str:
	"""Lista todos los libros pendientes de leer."""
	async with httpx.AsyncClient(timeout=15) as client:
		r = await client.get(_api("/libros"))
		r.raise_for_status()
	data = r.json()
	items = data.get("items", [])
	if not items:
		return "No hay libros pendientes."
	lines = [f"**{data.get('total', len(items))} libro(s) pendiente(s):**", ""]
	for item in items:
		lines.append(f"{item['index']}. {item['text']}")
	return "\n".join(lines)


@mcp.tool()
async def completar_libro(index: int) -> str:
	"""Marca un libro como leído dado su índice (1-based).

	Usá listar_libros() para ver los índices actuales.
	"""
	async with httpx.AsyncClient(timeout=15) as client:
		r = await client.post(_api("/libros/done"), json={"index": index})
		r.raise_for_status()
	data = r.json()
	if data.get("ok"):
		return f"✓ Libro #{index} marcado como leído."
	return f"No se encontró el libro #{index}."


# ---------------------------------------------------------------------------
# Projects management
# ---------------------------------------------------------------------------

@mcp.tool()
async def listar_proyectos() -> str:
	"""Lista todos los proyectos del vault (notas de tipo 'proyecto')."""
	async with httpx.AsyncClient(timeout=15) as client:
		r = await client.get(_api("/projects"))
		r.raise_for_status()
	projects = r.json()
	if not projects:
		return "No hay proyectos en el vault."
	lines = [f"**{len(projects)} proyecto(s):**", ""]
	for p in projects:
		source_tag = " [en revisión]" if p.get("source") == "review" else ""
		lines.append(f"- **{p['nombre']}**{source_tag} — área: {p.get('area', '?')}")
		lines.append(f"  `{p['path']}`")
	return "\n".join(lines)


@mcp.tool()
async def tareas_proyecto(project_path: str) -> str:
	"""Retorna las tareas pendientes de un proyecto dado su path en el vault.

	Usá listar_proyectos() para obtener los paths disponibles.
	"""
	async with httpx.AsyncClient(timeout=15) as client:
		r = await client.get(_api("/projects/tasks"), params={"project_path": project_path})
		r.raise_for_status()
	data = r.json()
	tasks = data.get("tasks", [])
	if not tasks:
		return f"No hay tareas pendientes en `{project_path}`."
	lines = [f"**Tareas de `{project_path}`:**", ""]
	for task in tasks:
		lines.append(f"- {task}")
	return "\n".join(lines)


@mcp.tool()
async def agregar_tarea(project_path: str, task: str) -> str:
	"""Agrega una tarea pendiente a un proyecto.

	Usá listar_proyectos() para obtener los paths disponibles.
	"""
	async with httpx.AsyncClient(timeout=15) as client:
		r = await client.post(_api("/projects/tasks/add"), json={
			"project_path": project_path,
			"task": task,
		})
		r.raise_for_status()
	data = r.json()
	if data.get("ok"):
		return f"✓ Tarea agregada a `{project_path}`: {task}"
	return f"Error: {data.get('message', str(data))}"


# ---------------------------------------------------------------------------
# URL ingestion
# ---------------------------------------------------------------------------

@mcp.tool()
async def ingestar_youtube(url: str) -> str:
	"""Ingesta un video de YouTube y genera una nota de investigación en _review/.

	Extrae el transcript y lo clasifica como 'investigacion'. Requiere subtítulos disponibles.
	"""
	async with httpx.AsyncClient(timeout=120) as client:
		r = await client.post(_api("/ingest-url/"), json={"url": url, "fuente": "api"})
		r.raise_for_status()
	data = r.json()
	action = data.get("action", "unknown")
	nombre = data.get("nombre", "")
	if action == "created":
		return f"✓ Nota creada desde YouTube: **{nombre}**\nÁrea: {data.get('area', '?')}\nPendiente de revisión. Usá `aprobar_nota` para moverla al vault."
	if action == "appended":
		return f"✓ Append generado para nota existente: **{nombre}**"
	if action == "exists":
		return f"Ya existe una nota para este video: **{nombre}**\nRuta: `{data.get('existing_path', '')}`"
	return f"Procesado (action={action}): {nombre}"


# ---------------------------------------------------------------------------
# Classification preview
# ---------------------------------------------------------------------------

@mcp.tool()
async def clasificar(content: str) -> str:
	"""Clasifica un texto con LLM sin generar la nota.

	Útil para ver cómo el sistema interpretaría un mensaje antes de procesarlo.
	Retorna: tipo, nombre, área, tags, resumen.
	"""
	async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
		r = await client.post(_api("/classify/"), json={"content": content, "source": "api"})
		r.raise_for_status()
	data = r.json()
	lines = [
		f"**Tipo:** {data.get('tipo')}",
		f"**Nombre:** {data.get('nombre')}",
		f"**Área:** {data.get('area')}",
		f"**Tags:** {', '.join(data.get('tags', []))}",
		f"**Resumen:** {data.get('resumen')}",
	]
	if data.get("related"):
		lines.append(f"**Relacionado con:** {', '.join(data['related'])}")
	return "\n".join(lines)
