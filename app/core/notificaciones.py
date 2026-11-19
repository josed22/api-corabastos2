from typing import Optional

from app.core.correo import enviar_correo
from app.repositories.notificacion_repo import NotificacionRepository

repo = NotificacionRepository()


def notificar(evento: str, destinatario: str, asunto: str, cuerpo: str,
              id_usuario: Optional[int] = None, adjunto: Optional[tuple[str, bytes, str]] = None) -> bool:
    """Envía el correo y registra el resultado. Nunca lanza error: una falla de correo
    no debe tumbar la operación que la originó (se usa en tareas en segundo plano)."""
    estado, error = "Enviado", None
    try:
        enviar_correo(destinatario, asunto, cuerpo, adjunto)
    except Exception as e:  # noqa: BLE001
        estado, error = "Fallido", str(e)[:500]
    try:
        repo.crear({"id_usuario": id_usuario, "destinatario": destinatario, "evento": evento,
                    "asunto": asunto, "estado_envio": estado, "detalle_error": error})
    except Exception as e:  # noqa: BLE001
        print(f"No se pudo registrar la notificación: {e}")
    return estado == "Enviado"
