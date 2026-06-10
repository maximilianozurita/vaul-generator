"""
vault_mcp/app.py — FastMCP over Streamable HTTP, sin auth (acceso por red privada).

Wraps FastMCP's app para reemplazar el Host header por localhost,
evitando la validación anti-DNS-rebinding que bloquea requests HTTP remotos.

Run:
  uvicorn vault_mcp.app:app --host 0.0.0.0 --port 8001
"""

from vault_mcp.server import mcp

_mcp_app = mcp.streamable_http_app()


class App:
	async def __call__(self, scope, receive, send):
		if scope["type"] == "http":
			headers = [(k, v) for k, v in scope.get("headers", []) if k.lower() != b"host"]
			headers.append((b"host", b"localhost:8014"))
			scope = {**scope, "headers": headers, "server": ("localhost", 8014)}
		await _mcp_app(scope, receive, send)


app = App()
