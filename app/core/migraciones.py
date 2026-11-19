from app.repositories.base_repo import BaseRepository
from app.repositories.notificacion_repo import NotificacionRepository

# Módulos nuevos del parcial: (nombre, descripción, roles que los ven)
MODULOS_NUEVOS = [
    ("Chat", "Chat en tiempo real entre usuarios conectados", ("Administrador", "Vendedor", "Comprador")),
    ("Notificaciones", "Seguimiento de los correos enviados por la plataforma", ("Administrador",)),
]


def preparar_base():
    """Idempotente: crea la tabla de notificaciones y registra los módulos Chat y Notificaciones."""
    NotificacionRepository().asegurar_tabla()
    b = BaseRepository()
    for nombre, descripcion, roles in MODULOS_NUEVOS:
        b._modificar(
            "INSERT INTO modulo (nombre, descripcion) VALUES (%s, %s) ON CONFLICT (nombre) DO NOTHING RETURNING id;",
            (nombre, descripcion))
        for rol in roles:
            b._modificar(
                """
                INSERT INTO modulo_x_rol (id_rol, id_modulo)
                SELECT r.id, m.id FROM rol r, modulo m WHERE r.nombre = %s AND m.nombre = %s
                ON CONFLICT (id_rol, id_modulo) DO NOTHING
                RETURNING id;
                """, (rol, nombre))
