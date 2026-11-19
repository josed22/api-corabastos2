from datetime import date, datetime
from typing import Literal, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import Response

from app.api.dependencias import requiere_roles
from app.core.notificaciones import notificar
from app.core.reportes import MIME, TITULOS, generar
from app.repositories.reporte_repo import ReporteRepository

router = APIRouter(prefix="/reportes", tags=["Reportes"])
repo = ReporteRepository()
Tipo = Literal["reservas", "precios", "inventario"]
Formato = Literal["xlsx", "pdf"]
PUEDEN_GENERAR = ("Administrador", "Vendedor")


def _construir(tipo: str, formato: str, actual: dict, estado, desde, hasta, fecha, id_tienda):
    """Consulta con los filtros y devuelve (bytes, nombre de archivo)."""
    if tipo == "reservas":
        filas = repo.reservas(actual, estado, desde, hasta)
        partes = [f"Estado: {estado or 'todos'}", f"Desde: {desde or '—'}", f"Hasta: {hasta or '—'}"]
    elif tipo == "precios":
        filas = repo.precios(fecha)
        partes = [f"Fecha: {fecha or date.today()}"]
    else:
        filas = repo.inventario(actual, id_tienda)
        partes = [f"Tienda: {id_tienda or 'todas'}"]
    resumen = f"{' · '.join(partes)} · {len(filas)} registros · Generado {datetime.now():%Y-%m-%d %H:%M} por {actual['nombre']} {actual['apellido']}"
    archivo = f"reporte_{tipo}_{datetime.now():%Y%m%d_%H%M%S}.{formato}"
    return generar(formato, tipo, filas, resumen), archivo


@router.get("/{tipo}")
def descargar_reporte(
    tipo: Tipo, tareas: BackgroundTasks, formato: Formato = "xlsx", estado: Optional[str] = None,
    desde: Optional[date] = None, hasta: Optional[date] = None,
    fecha: Optional[date] = None, id_tienda: Optional[int] = None,
    actual: dict = Depends(requiere_roles(*PUEDEN_GENERAR)),
):
    """Genera el reporte en Excel o PDF según los filtros y lo descarga."""
    contenido, archivo = _construir(tipo, formato, actual, estado, desde, hasta, fecha, id_tienda)
    tareas.add_task(notificar, "reporte_generado", actual["correo"], f"Generaste el {TITULOS[tipo].lower()}",
                    f"Hola {actual['nombre']}, generaste y descargaste «{archivo}» desde Corabastos Conecta.",
                    actual["id"])
    return Response(content=contenido, media_type=MIME[formato],
                    headers={"Content-Disposition": f'attachment; filename="{archivo}"',
                             "Access-Control-Expose-Headers": "Content-Disposition"})


@router.post("/{tipo}/enviar")
def enviar_reporte_por_correo(
    tipo: Tipo, formato: Formato = "xlsx", estado: Optional[str] = None,
    desde: Optional[date] = None, hasta: Optional[date] = None,
    fecha: Optional[date] = None, id_tienda: Optional[int] = None,
    actual: dict = Depends(requiere_roles(*PUEDEN_GENERAR)),
):
    """Genera el reporte y lo manda al correo del usuario que lo pide (el archivo vive solo en memoria)."""
    contenido, archivo = _construir(tipo, formato, actual, estado, desde, hasta, fecha, id_tienda)
    ok = notificar("reporte_enviado", actual["correo"], f"{TITULOS[tipo]} - Corabastos Conecta",
                   f"Hola {actual['nombre']}, adjuntamos el {TITULOS[tipo].lower()} que solicitaste.",
                   actual["id"], adjunto=(archivo, contenido, MIME[formato]))
    if not ok:
        raise HTTPException(status_code=502, detail="No se pudo enviar el correo. Revisa la configuración SMTP; el intento quedó registrado en Notificaciones.")
    return {"mensaje": f"Reporte enviado a {actual['correo']}"}
