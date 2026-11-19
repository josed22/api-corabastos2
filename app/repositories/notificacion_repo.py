from app.repositories.base_repo import BaseRepository


class NotificacionRepository(BaseRepository):
    """Bitácora de correos: cada envío queda registrado con su estado (Enviado / Fallido)."""
    tabla = "notificacion"
    columnas = ["id_usuario", "destinatario", "evento", "asunto", "estado_envio", "detalle_error"]

    def asegurar_tabla(self):
        self._modificar(
            """
            CREATE TABLE IF NOT EXISTS notificacion (
              id SERIAL PRIMARY KEY,
              id_usuario INTEGER REFERENCES usuario(id),
              destinatario VARCHAR(150) NOT NULL,
              evento VARCHAR(60) NOT NULL,
              asunto VARCHAR(200) NOT NULL,
              estado_envio VARCHAR(20) NOT NULL,
              detalle_error TEXT,
              estado BOOLEAN NOT NULL DEFAULT TRUE,
              creado TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            SELECT 1 AS ok;  -- _modificar necesita una fila de respuesta
            """, ())

    def listar(self, limite: int = 200):
        return self._consultar(
            "SELECT id, id_usuario, destinatario, evento, asunto, estado_envio, detalle_error, creado "
            "FROM notificacion ORDER BY id DESC LIMIT %s;", (limite,))
