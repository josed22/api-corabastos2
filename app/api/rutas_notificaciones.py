from fastapi import APIRouter, Depends

from app.api.dependencias import requiere_roles
from app.repositories.notificacion_repo import NotificacionRepository

router = APIRouter(prefix="/notificaciones", tags=["Notificaciones"])
repo = NotificacionRepository()


@router.get("/")
def listar_notificaciones(actual: dict = Depends(requiere_roles("Administrador"))):
    """Seguimiento de los correos enviados (los administradores ven el estado de cada uno)."""
    return repo.listar()
