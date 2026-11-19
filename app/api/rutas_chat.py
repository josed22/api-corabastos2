import json

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect

from app.api.dependencias import obtener_usuario_actual
from app.core.chat import gestor_chat
from app.core.security import TokenError, decodificar_token
from app.repositories.usuario_repo import UsuarioRepository

router = APIRouter(prefix="/chat", tags=["Chat"])
usuario_repo = UsuarioRepository()
MAX_CARACTERES = 500


@router.get("/conectados")
def usuarios_conectados(actual: dict = Depends(obtener_usuario_actual)):
    return gestor_chat.usuarios_conectados()


@router.websocket("/ws")
async def chat_websocket(ws: WebSocket, token: str = Query(...)):
    """Chat en tiempo real. El navegador no puede enviar cabeceras en un WebSocket,
    por eso el JWT llega como parámetro ?token=..."""
    try:
        usuario_id = int(decodificar_token(token)["sub"])
        usuario = usuario_repo.obtener_activo_con_rol(usuario_id)
    except (TokenError, KeyError, ValueError):
        usuario = None
    if not usuario:
        await ws.close(code=4401)   # 4401 = no autenticado
        return

    datos = {"id": usuario["id"], "nombre": f"{usuario['nombre']} {usuario['apellido']}", "rol": usuario["rol"]}
    await gestor_chat.conectar(ws, datos)
    try:
        while True:
            crudo = await ws.receive_text()
            try:
                texto = str(json.loads(crudo).get("texto", "")).strip()
            except (json.JSONDecodeError, AttributeError):
                texto = crudo.strip()
            if texto:
                await gestor_chat.publicar(datos, texto[:MAX_CARACTERES])
    except WebSocketDisconnect:
        pass
    finally:
        await gestor_chat.desconectar(ws)
