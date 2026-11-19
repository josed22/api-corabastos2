import os
import smtplib
from email.message import EmailMessage
from typing import Optional

from dotenv import load_dotenv

load_dotenv()


def correo_configurado() -> bool:
    return bool(os.getenv("SMTP_HOST") and os.getenv("SMTP_USER") and os.getenv("SMTP_PASSWORD"))


def enviar_correo(destinatario: str, asunto: str, cuerpo: str,
                  adjunto: Optional[tuple[str, bytes, str]] = None) -> None:
    """Envía un correo por SMTP seguro (STARTTLS o SSL). adjunto = (nombre, bytes, 'tipo/subtipo').
    Lanza una excepción si falla, para que quien lo llama registre el estado."""
    if not correo_configurado():
        raise RuntimeError("El correo no está configurado (faltan SMTP_HOST, SMTP_USER o SMTP_PASSWORD en el .env)")

    host = os.environ["SMTP_HOST"]
    puerto = int(os.getenv("SMTP_PORT", "587"))
    usuario = os.environ["SMTP_USER"]

    msg = EmailMessage()
    msg["From"] = os.getenv("SMTP_FROM", usuario)
    msg["To"] = destinatario
    msg["Subject"] = asunto
    msg.set_content(cuerpo)
    if adjunto:
        nombre, datos, mime = adjunto
        tipo, subtipo = mime.split("/", 1)
        msg.add_attachment(datos, maintype=tipo, subtype=subtipo, filename=nombre)

    if puerto == 465:
        with smtplib.SMTP_SSL(host, puerto, timeout=20) as s:
            s.login(usuario, os.environ["SMTP_PASSWORD"])
            s.send_message(msg)
    else:
        with smtplib.SMTP(host, puerto, timeout=20) as s:
            s.starttls()
            s.login(usuario, os.environ["SMTP_PASSWORD"])
            s.send_message(msg)
