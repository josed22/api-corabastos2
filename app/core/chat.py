import json
from collections import deque
from datetime import datetime, timezone

from fastapi import WebSocket


class GestorChat:
    """Mantiene los WebSockets conectados y reparte cada mensaje a todos los usuarios."""

    def __init__(self, maximo_historial: int = 50):
        self.conexiones: dict[WebSocket, dict] = {}          # socket -> datos del usuario
        self.historial: deque = deque(maxlen=maximo_historial)

    # ---------- utilidades ----------
    @staticmethod
    def _ahora() -> str:
        return datetime.now(timezone.utc).isoformat()

    def usuarios_conectados(self) -> list[dict]:
        """Un usuario con varias pestañas abiertas aparece una sola vez."""
        vistos: dict[int, dict] = {}
        for u in self.conexiones.values():
            vistos[u["id"]] = {"id": u["id"], "nombre": u["nombre"], "rol": u["rol"]}
        return list(vistos.values())

    async def _enviar(self, ws: WebSocket, evento: dict):
        await ws.send_text(json.dumps(evento, ensure_ascii=False))

    async def difundir(self, evento: dict):
        """Envía el evento a todos; las conexiones rotas se descartan."""
        caidas = []
        for ws in list(self.conexiones):
            try:
                await self._enviar(ws, evento)
            except Exception:
                caidas.append(ws)
        for ws in caidas:
            self.conexiones.pop(ws, None)

    # ---------- ciclo de vida ----------
    async def conectar(self, ws: WebSocket, usuario: dict):
        await ws.accept()
        ya_estaba = any(u["id"] == usuario["id"] for u in self.conexiones.values())
        self.conexiones[ws] = usuario
        await self._enviar(ws, {"tipo": "historial", "mensajes": list(self.historial)})
        if not ya_estaba:
            await self.difundir({"tipo": "sistema", "texto": f"{usuario['nombre']} se conectó", "fecha": self._ahora()})
        await self.difundir({"tipo": "usuarios", "usuarios": self.usuarios_conectados()})

    async def desconectar(self, ws: WebSocket):
        usuario = self.conexiones.pop(ws, None)
        if not usuario:
            return
        sigue = any(u["id"] == usuario["id"] for u in self.conexiones.values())
        if not sigue:
            await self.difundir({"tipo": "sistema", "texto": f"{usuario['nombre']} se desconectó", "fecha": self._ahora()})
        await self.difundir({"tipo": "usuarios", "usuarios": self.usuarios_conectados()})

    async def publicar(self, usuario: dict, texto: str):
        mensaje = {"tipo": "mensaje", "idUsuario": usuario["id"], "autor": usuario["nombre"],
                   "rol": usuario["rol"], "texto": texto, "fecha": self._ahora()}
        self.historial.append(mensaje)
        await self.difundir(mensaje)


gestor_chat = GestorChat()
