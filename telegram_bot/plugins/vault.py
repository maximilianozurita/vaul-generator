"""
plugins/vault.py — Vault Generator plugin.

Proxies all commands to the vault-generator REST API.
All state (pending actions, todos, libros, etc.) lives server-side.

Backend: http://vault-generator:8000 (configurable via VAULT_API_URL)
"""

import html
import logging
from pathlib import Path
from typing import Any

import httpx
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters

from plugins import BotPlugin

log = logging.getLogger(__name__)


def _esc(text: str) -> str:
    return html.escape(str(text))


def _truncate(text: str, max_len: int = 3800) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len] + "\n\n... (truncado)"


class VaultPlugin(BotPlugin):

    def __init__(self, api_url: str) -> None:
        self._base = api_url

    @property
    def name(self) -> str:
        return "vault"

    # ── HTTP helpers ──────────────────────────────────────────────────────────

    async def _get(self, path: str, params: dict | None = None) -> Any:
        async with httpx.AsyncClient(base_url=self._base, timeout=30) as c:
            r = await c.get(path, params=params)
            r.raise_for_status()
            return r.json()

    async def _post(self, path: str, body: dict | None = None) -> Any:
        async with httpx.AsyncClient(base_url=self._base, timeout=120) as c:
            r = await c.post(path, json=body or {})
            r.raise_for_status()
            return r.json()

    async def _delete(self, path: str) -> None:
        async with httpx.AsyncClient(base_url=self._base) as c:
            await c.delete(path)

    # ── Registration ──────────────────────────────────────────────────────────

    def register(self, app: Application, allowed: filters.BaseFilter) -> None:
        cmds = [
            ("comandos",  self.cmd_comandos),
            ("yt",        self.cmd_yt),
            ("review",    self.cmd_review),
            ("aprobar",   self.cmd_aprobar),
            ("proyecto",  self.cmd_proyecto),
            ("tarea",     self.cmd_tarea),
            ("proyectos", self.cmd_proyectos),
            ("todos",     self.cmd_todos),
            ("todo",      self.cmd_todo),
            ("done",      self.cmd_done),
            ("media",     self.cmd_media),
            ("medias",    self.cmd_medias),
            ("mediadone", self.cmd_mediadone),
            ("libro",     self.cmd_libro),
            ("libros",    self.cmd_libros),
            ("librodone", self.cmd_librodone),
            ("prompt",    self.cmd_prompt),
            ("import",    self.cmd_import),
            ("buscar",    self.cmd_buscar),
            ("tareas",    self.cmd_tareas),
        ]
        for cmd, handler in cmds:
            app.add_handler(CommandHandler(cmd, handler, filters=allowed))

        # Free-text → inbox (also handles pending-action numeric replies).
        # NOTE: if a claudio plugin is enabled and handles free text, disable
        # this handler or gate it behind a mode switch.
        app.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND & allowed, self.handle_message)
        )

    # ── Command handlers ──────────────────────────────────────────────────────

    async def cmd_comandos(self, update: Update, context) -> None:
        text = (
            "<b>Comandos vault:</b>\n"
            "/comandos — esta ayuda\n"
            "/review — notas pendientes de revisión\n"
            "/aprobar &lt;nombre&gt; — aprobar nota\n"
            "/yt &lt;url&gt; — ingestar video de YouTube\n"
            "/proyecto &lt;descripción&gt; — crear nota de proyecto\n"
            "/tarea &lt;proyecto | tarea&gt; — agregar tarea\n"
            "/proyectos — listar proyectos\n"
            "/todos — todos pendientes\n"
            "/todo &lt;texto&gt; — agregar todo\n"
            "/done &lt;índice&gt; — marcar todo como hecho\n"
            "/media &lt;texto&gt; — agregar serie/película\n"
            "/medias — media pendiente\n"
            "/mediadone &lt;índice&gt; — marcar media como vista\n"
            "/libro &lt;texto&gt; — agregar libro\n"
            "/libros — libros pendientes\n"
            "/librodone &lt;índice&gt; — marcar libro como leído\n"
            "/prompt — plantilla de importación\n"
            "/import — procesar archivos en _import/\n"
            "/buscar &lt;query&gt; — búsqueda semántica RAG\n"
            "/tareas — tareas de proyectos\n"
            "\n<i>Cualquier mensaje sin comando se guarda en el inbox.</i>"
        )
        await update.message.reply_text(text, parse_mode="HTML")

    async def cmd_yt(self, update: Update, context) -> None:
        args = context.args
        if not args:
            await update.message.reply_text(
                "Uso: /yt &lt;url de YouTube&gt;", parse_mode="HTML"
            )
            return
        url = args[0].strip()
        if not url.startswith("http"):
            await update.message.reply_text("La URL no parece válida.", parse_mode="HTML")
            return

        import re
        yt_re = re.compile(r"^https?://(www\.)?(youtube\.com/watch|youtu\.be/|youtube\.com/shorts/)")
        if not yt_re.match(url):
            await update.message.reply_text(
                "Solo se aceptan URLs de YouTube.", parse_mode="HTML"
            )
            return

        msg = await update.message.reply_text("Extrayendo transcripción...")
        try:
            data = await self._post("/ingest-url/", {"url": url, "fuente": "telegram"})
            action, nombre, tipo = data.get("action"), data.get("nombre", "?"), data.get("tipo", "?")
            if action == "created":
                text = f"✓ Nota <b>{_esc(nombre)}</b> ({_esc(tipo)}) lista para revisión."
            elif action == "appended":
                text = f"✓ Información agregada a <b>{_esc(nombre)}</b>."
            elif action == "exists":
                text = f"ℹ️ Ya existe una investigación para <b>{_esc(nombre)}</b>."
            else:
                text = f"✓ {_esc(action)}"
            await msg.edit_text(text, parse_mode="HTML")
        except httpx.HTTPStatusError as e:
            detail = _http_detail(e)
            await msg.edit_text(f"Error: {_esc(detail)}", parse_mode="HTML")

    async def cmd_review(self, update: Update, context) -> None:
        data = await self._get("/review/pending")
        files = data.get("files", [])
        if not files:
            await update.message.reply_text("No hay notas pendientes de revisión.")
            return
        by_area: dict[str, list] = {}
        for f in files:
            by_area.setdefault(f["area"], []).append(f)
        lines = ["<b>Notas pendientes:</b>"]
        for area, items in sorted(by_area.items()):
            lines.append(f"\n<b>{_esc(area)}</b>")
            for it in items:
                tag = " (append)" if it["is_append"] else ""
                lines.append(f"  • <code>{_esc(it['nombre'])}</code>{tag}")
        await update.message.reply_text(_truncate("\n".join(lines)), parse_mode="HTML")

    async def cmd_aprobar(self, update: Update, context) -> None:
        if not context.args:
            await update.message.reply_text("Uso: /aprobar &lt;nombre&gt;", parse_mode="HTML")
            return
        nombre = " ".join(context.args)
        try:
            data = await self._post("/review/approve", {"nombre": nombre})
            await update.message.reply_text(f"✓ {_esc(data['message'])}", parse_mode="HTML")
        except httpx.HTTPStatusError as e:
            await update.message.reply_text(f"Error: {_esc(_http_detail(e))}", parse_mode="HTML")

    async def cmd_proyecto(self, update: Update, context) -> None:
        if not context.args:
            await update.message.reply_text(
                "Uso: /proyecto &lt;descripción&gt;", parse_mode="HTML"
            )
            return
        texto = "/proyecto " + " ".join(context.args)
        chat_id = str(update.effective_chat.id)
        try:
            user = update.effective_user
            inbox_resp = await self._post("/inbox", {
                "content": texto, "source": "telegram",
                "metadata": _user_meta(chat_id, user),
            })
            inbox_id = inbox_resp["inbox_id"]
            classify = await self._post("/classify/", {"content": texto, "source": "telegram"})
            md = await self._post("/generate-md/", {"classify_result": classify, "inbox_id": inbox_id})
            await self._post(f"/inbox/{inbox_id}/mark-processed")
            await update.message.reply_text(_action_msg(md), parse_mode="HTML")
        except httpx.HTTPStatusError as e:
            await update.message.reply_text(f"Error: {_esc(_http_detail(e))}", parse_mode="HTML")

    async def cmd_tarea(self, update: Update, context) -> None:
        chat_id = str(update.effective_chat.id)
        text = " ".join(context.args)
        if not text:
            await _list_projects_for_selection(self, update, chat_id, "add_task")
            return
        if "|" not in text:
            await update.message.reply_text(
                "Formato: /tarea Proyecto | descripción", parse_mode="HTML"
            )
            return
        proyecto_nombre, _, tarea = text.partition("|")
        proyecto_nombre, tarea = proyecto_nombre.strip(), tarea.strip()
        if not tarea:
            await update.message.reply_text("Falta la descripción de la tarea.", parse_mode="HTML")
            return
        proyectos = await self._get("/projects")
        match = _find_project(proyectos, proyecto_nombre)
        if match:
            try:
                await self._post("/projects/tasks/add", {"project_path": match["path"], "task": tarea})
                await update.message.reply_text(
                    f"✓ Tarea agregada a <b>{_esc(match['nombre'])}</b>", parse_mode="HTML"
                )
            except httpx.HTTPStatusError as e:
                await update.message.reply_text(f"Error: {_esc(_http_detail(e))}", parse_mode="HTML")
        else:
            await _save_pending_and_list(self, update, chat_id, "add_task", {
                "task": tarea, "query": proyecto_nombre,
            })

    async def cmd_proyectos(self, update: Update, context) -> None:
        try:
            proyectos = await self._get("/projects")
        except Exception as e:
            await update.message.reply_text(f"Error: {_esc(str(e))}", parse_mode="HTML")
            return
        if not proyectos:
            await update.message.reply_text("No hay proyectos.")
            return
        lines = ["<b>Proyectos:</b>"]
        for i, p in enumerate(proyectos, 1):
            lines.append(f"{i}. <code>{_esc(p['nombre'])}</code> [{_esc(p['area'])}]")
        await update.message.reply_text(_truncate("\n".join(lines)), parse_mode="HTML")

    async def cmd_todos(self, update: Update, context) -> None:
        data = await self._get("/todo")
        todos = data.get("todos", [])
        if not todos:
            await update.message.reply_text("No hay todos pendientes.")
            return
        lines = ["<b>Todos pendientes:</b>"]
        for t in todos:
            lines.append(f"{t['index']}. {_esc(t['text'])}")
        await update.message.reply_text(_truncate("\n".join(lines)), parse_mode="HTML")

    async def cmd_todo(self, update: Update, context) -> None:
        text = " ".join(context.args)
        if not text:
            await update.message.reply_text("Uso: /todo &lt;texto&gt;", parse_mode="HTML")
            return
        await self._post("/todo", {"text": text})
        await update.message.reply_text("✓ Todo agregado.")

    async def cmd_done(self, update: Update, context) -> None:
        if not context.args or not context.args[0].isdigit():
            await update.message.reply_text("Uso: /done &lt;índice&gt;", parse_mode="HTML")
            return
        await self._post("/todo/done", {"index": int(context.args[0])})
        await update.message.reply_text("✓ Todo completado.")

    async def cmd_media(self, update: Update, context) -> None:
        text = " ".join(context.args)
        if not text:
            await update.message.reply_text("Uso: /media &lt;texto&gt;", parse_mode="HTML")
            return
        await self._post("/media", {"text": text})
        await update.message.reply_text("✓ Agregado a Media.")

    async def cmd_medias(self, update: Update, context) -> None:
        data = await self._get("/media")
        items = data.get("items", [])
        if not items:
            await update.message.reply_text("No hay media pendiente.")
            return
        lines = ["<b>Media pendiente:</b>"]
        for m in items:
            lines.append(f"{m['index']}. {_esc(m['text'])}")
        await update.message.reply_text(_truncate("\n".join(lines)), parse_mode="HTML")

    async def cmd_mediadone(self, update: Update, context) -> None:
        if not context.args or not context.args[0].isdigit():
            await update.message.reply_text("Uso: /mediadone &lt;índice&gt;", parse_mode="HTML")
            return
        await self._post("/media/done", {"index": int(context.args[0])})
        await update.message.reply_text("✓ Media marcada como vista.")

    async def cmd_libro(self, update: Update, context) -> None:
        text = " ".join(context.args)
        if not text:
            await update.message.reply_text("Uso: /libro &lt;texto&gt;", parse_mode="HTML")
            return
        await self._post("/libros", {"text": text})
        await update.message.reply_text("✓ Agregado a Libros.")

    async def cmd_libros(self, update: Update, context) -> None:
        data = await self._get("/libros")
        items = data.get("items", [])
        if not items:
            await update.message.reply_text("No hay libros pendientes.")
            return
        lines = ["<b>Libros pendientes:</b>"]
        for b in items:
            lines.append(f"{b['index']}. {_esc(b['text'])}")
        await update.message.reply_text(_truncate("\n".join(lines)), parse_mode="HTML")

    async def cmd_librodone(self, update: Update, context) -> None:
        if not context.args or not context.args[0].isdigit():
            await update.message.reply_text("Uso: /librodone &lt;índice&gt;", parse_mode="HTML")
            return
        await self._post("/libros/done", {"index": int(context.args[0])})
        await update.message.reply_text("✓ Libro marcado como leído.")

    async def cmd_prompt(self, update: Update, context) -> None:
        data = await self._get("/prompt/chat-import")
        content = data.get("content", "")
        if not content:
            await update.message.reply_text("No se encontró la plantilla.")
            return
        await update.message.reply_text(_truncate(content))

    async def cmd_import(self, update: Update, context) -> None:
        msg = await update.message.reply_text("Procesando importación...")
        try:
            data = await self._post("/import/run")
            results = data.get("results", [])
            lines = [f"<b>Importación ({len(results)} archivos):</b>"]
            for r in results:
                lines.append(f"• {_esc(r.get('file', '?'))} → {_esc(r.get('action', '?'))}")
            await msg.edit_text(_truncate("\n".join(lines)), parse_mode="HTML")
        except httpx.HTTPStatusError as e:
            await msg.edit_text(f"Error: {_esc(_http_detail(e))}", parse_mode="HTML")

    async def cmd_buscar(self, update: Update, context) -> None:
        if not context.args:
            await update.message.reply_text("Uso: /buscar &lt;query&gt;", parse_mode="HTML")
            return
        solo, filter_tipo, cleaned = False, None, []
        for part in context.args:
            if part.lower() == "solo":
                solo = True
            elif part.startswith("tipo:"):
                filter_tipo = part[5:]
            else:
                cleaned.append(part)
        query = " ".join(cleaned)
        if not query:
            await update.message.reply_text("Uso: /buscar &lt;query&gt;", parse_mode="HTML")
            return
        if solo:
            data = await self._post("/search/", {"query": query, "top_k": 10, "filter_tipo": filter_tipo})
            chunks = data.get("chunks", [])
            if not chunks:
                await update.message.reply_text("No se encontraron resultados.")
                return
            lines = [f"<b>Búsqueda: {_esc(query)}</b>"]
            for c in chunks[:5]:
                nota = _esc(c.get("metadata", {}).get("note_nombre", "?"))
                seccion = _esc(c.get("metadata", {}).get("seccion", ""))
                texto = _esc(c.get("text", "")[:200])
                lines.append(f"\n<b>{nota}</b> / {seccion}\n{texto}...")
            await update.message.reply_text(_truncate("\n".join(lines)), parse_mode="HTML")
        else:
            data = await self._post("/query/", {"query": query, "top_k": 10, "filter_tipo": filter_tipo})
            answer = data.get("answer", "")
            sources = data.get("sources", [])
            text = f"<b>Respuesta:</b>\n{_esc(answer)}"
            if sources:
                text += "\n\n<b>Fuentes:</b>\n" + "\n".join(f"• {_esc(s)}" for s in sources[:5])
            await update.message.reply_text(_truncate(text), parse_mode="HTML")

    async def cmd_tareas(self, update: Update, context) -> None:
        chat_id = str(update.effective_chat.id)
        if not context.args:
            await _list_projects_for_selection(self, update, chat_id, "list_tasks")
            return
        proyecto_nombre = " ".join(context.args)
        proyectos = await self._get("/projects")
        match = _find_project(proyectos, proyecto_nombre)
        if match:
            data = await self._get("/projects/tasks", params={"project_path": match["path"]})
            tasks = data.get("tasks", [])
            if not tasks:
                await update.message.reply_text(
                    f"No hay tareas en <b>{_esc(match['nombre'])}</b>", parse_mode="HTML"
                )
                return
            lines = [f"<b>Tareas en {_esc(match['nombre'])}:</b>"]
            for t in tasks:
                lines.append(f"  • {_esc(t)}")
            await update.message.reply_text(_truncate("\n".join(lines)), parse_mode="HTML")
        else:
            await _save_pending_and_list(self, update, chat_id, "list_tasks", {"query": proyecto_nombre})

    # ── Message handler (inbox + pending actions) ─────────────────────────────

    async def handle_message(self, update: Update, context) -> None:
        chat_id_int = update.effective_chat.id
        chat_id = str(chat_id_int)
        text = update.message.text

        # Numeric reply → pending action
        if text.strip().isdigit():
            try:
                await self._get(f"/pending-actions/{chat_id}")
                await self._handle_pending_action(update, chat_id, int(text.strip()) - 1)
                return
            except httpx.HTTPStatusError:
                pass  # no pending action, fall through to inbox

        # Free text → inbox
        user = update.effective_user
        try:
            inbox = await self._post("/inbox", {
                "content": text, "source": "telegram",
                "metadata": _user_meta(chat_id, user),
            })
            inbox_id = inbox["inbox_id"]
            classify = await self._post("/classify/", {"content": text, "source": "telegram"})
            md = await self._post("/generate-md/", {"classify_result": classify, "inbox_id": inbox_id})
            await self._post(f"/inbox/{inbox_id}/mark-processed")
            await update.message.reply_text(_action_msg(md), parse_mode="HTML")
        except httpx.HTTPStatusError as e:
            log.error("vault inbox error: %s", e)
            await update.message.reply_text("Error procesando el mensaje.", parse_mode="HTML")
        except Exception as e:
            log.error("vault unexpected error: %s", e, exc_info=True)
            await update.message.reply_text("Error inesperado.", parse_mode="HTML")

    async def _handle_pending_action(self, update: Update, chat_id: str, idx: int) -> None:
        action_data = await self._get(f"/pending-actions/{chat_id}")
        action_type = action_data["action_type"]
        payload = action_data["payload"]
        options = payload.get("options", [])

        if idx < 0 or idx >= len(options):
            await update.message.reply_text(
                f"Selección inválida. Elige entre 1 y {len(options)}."
            )
            return

        await self._delete(f"/pending-actions/{chat_id}")
        selected_path = options[idx]
        nombre = Path(selected_path).stem

        if action_type == "add_task":
            task = payload.get("task", "")
            try:
                await self._post("/projects/tasks/add", {"project_path": selected_path, "task": task})
                await update.message.reply_text(
                    f"✓ Tarea agregada a <b>{_esc(nombre)}</b>", parse_mode="HTML"
                )
            except httpx.HTTPStatusError as e:
                await update.message.reply_text(f"Error: {_esc(_http_detail(e))}", parse_mode="HTML")

        elif action_type == "list_tasks":
            data = await self._get("/projects/tasks", params={"project_path": selected_path})
            tasks = data.get("tasks", [])
            if not tasks:
                await update.message.reply_text(
                    f"No hay tareas en <b>{_esc(nombre)}</b>", parse_mode="HTML"
                )
                return
            lines = [f"<b>Tareas en {_esc(nombre)}:</b>"]
            for t in tasks:
                lines.append(f"  • {_esc(t)}")
            await update.message.reply_text(_truncate("\n".join(lines)), parse_mode="HTML")

        else:
            await update.message.reply_text("Error: tipo de acción desconocido.")


# ── Module-level helpers (not plugin state) ───────────────────────────────────

def _http_detail(e: httpx.HTTPStatusError) -> str:
    try:
        return e.response.json().get("detail", str(e))
    except Exception:
        return str(e)


def _user_meta(chat_id: str, user) -> dict:
    return {
        "chat_id": chat_id,
        "username": user.username or "" if user else "",
        "first_name": user.first_name or "" if user else "",
        "last_name": user.last_name or "" if user else "",
    }


def _action_msg(md: dict) -> str:
    action = md.get("action", "?")
    nombre = _esc(md.get("nombre", "?"))
    tipo = _esc(md.get("tipo", ""))
    if action == "created":
        return f"✓ Nota <b>{nombre}</b> ({tipo}) lista para revisión."
    if action == "appended":
        return f"✓ Información agregada a <b>{nombre}</b>."
    if action == "exists":
        return f"ℹ️ Ya existe una investigación para <b>{nombre}</b>."
    return f"✓ {action}"


def _find_project(proyectos: list, query: str) -> dict | None:
    q = query.lower()
    matches = [p for p in proyectos if q in p["nombre"].lower()]
    return matches[0] if len(matches) == 1 else None


async def _list_projects_for_selection(plugin: VaultPlugin, update: Update, chat_id: str, action_type: str) -> None:
    proyectos = await plugin._get("/projects")
    if not proyectos:
        await update.message.reply_text("No hay proyectos.")
        return
    lines = ["<b>Selecciona un proyecto (responde con el número):</b>"]
    for i, p in enumerate(proyectos, 1):
        lines.append(f"{i}. <code>{_esc(p['nombre'])}</code> [{_esc(p['area'])}]")
    await plugin._post("/pending-actions", {
        "chat_id": chat_id, "action_type": action_type,
        "payload": {"options": [p["path"] for p in proyectos]},
    })
    await update.message.reply_text(_truncate("\n".join(lines)), parse_mode="HTML")


async def _save_pending_and_list(plugin: VaultPlugin, update: Update, chat_id: str, action_type: str, payload: dict) -> None:
    proyectos = await plugin._get("/projects")
    if not proyectos:
        await update.message.reply_text("No hay proyectos.")
        return
    lines = ["<b>Proyecto no encontrado. Selecciona uno:</b>"]
    for i, p in enumerate(proyectos, 1):
        lines.append(f"{i}. <code>{_esc(p['nombre'])}</code> [{_esc(p['area'])}]")
    payload["options"] = [p["path"] for p in proyectos]
    await plugin._post("/pending-actions", {
        "chat_id": chat_id, "action_type": action_type, "payload": payload,
    })
    await update.message.reply_text(_truncate("\n".join(lines)), parse_mode="HTML")
