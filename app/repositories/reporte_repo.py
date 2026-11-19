from app.repositories.base_repo import BaseRepository


class ReporteRepository(BaseRepository):
    """Consultas consolidadas para los reportes. `actual` filtra lo que cada rol puede ver."""

    def _alcance_reservas(self, actual: dict):
        if actual["rol"] == "Comprador":
            return "AND r.id_usuario = %s", [actual["id"]]
        if actual["rol"] == "Vendedor":
            return "AND ti.id_usuario = %s", [actual["id"]]
        return "", []

    def reservas(self, actual: dict, estado=None, desde=None, hasta=None):
        alcance, params = self._alcance_reservas(actual)
        filtros = ""
        if estado:
            filtros += " AND er.nombre = %s"; params.append(estado)
        if desde:
            filtros += " AND r.fecha_retiro >= %s"; params.append(desde)
        if hasta:
            filtros += " AND r.fecha_retiro <= %s"; params.append(hasta)
        return self._consultar(
            f"""
            SELECT r.codigo AS "Código", u.nombre || ' ' || u.apellido AS "Comprador", ti.nombre AS "Tienda",
                   er.nombre AS "Estado", r.fecha_retiro AS "Fecha de retiro",
                   COUNT(d.id) AS "Productos", COALESCE(SUM(d.cantidad * d.precio_unitario), 0) AS "Total"
            FROM reserva r
            JOIN usuario u ON u.id = r.id_usuario
            JOIN tienda ti ON ti.id = r.id_tienda
            JOIN estado_reserva er ON er.id = r.id_estado_reserva
            LEFT JOIN detalle_reserva d ON d.id_reserva = r.id AND d.estado
            WHERE r.estado {alcance} {filtros}
            GROUP BY r.id, u.nombre, u.apellido, ti.nombre, er.nombre
            ORDER BY r.fecha_retiro DESC, r.codigo;
            """, params)

    def precios(self, fecha=None):
        return self._consultar(
            """
            SELECT codigo AS "Código", producto AS "Producto", categoria AS "Categoría", unidad_medida AS "Unidad",
                   precio_anterior AS "Precio anterior", precio AS "Precio", variacion_pct AS "Variación %%",
                   tendencia AS "Tendencia"
            FROM v_variacion_precio WHERE fecha = COALESCE(%s, CURRENT_DATE)
            ORDER BY variacion_pct DESC NULLS LAST;
            """, (fecha,))

    def inventario(self, actual: dict, id_tienda=None):
        filtros, params = "", []
        if actual["rol"] == "Vendedor":
            filtros += " AND ti.id_usuario = %s"; params.append(actual["id"])
        if id_tienda:
            filtros += " AND ti.id = %s"; params.append(id_tienda)
        return self._consultar(
            f"""
            SELECT ti.nombre AS "Tienda", pa.nombre AS "Pabellón", p.codigo AS "Código", p.nombre AS "Producto",
                   p.unidad_medida AS "Unidad", i.cantidad_disponible AS "Disponible"
            FROM inventario i
            JOIN tienda ti ON ti.id = i.id_tienda
            JOIN pabellon pa ON pa.id = ti.id_pabellon
            JOIN producto p ON p.id = i.id_producto
            WHERE i.estado AND ti.estado {filtros}
            ORDER BY ti.nombre, p.nombre;
            """, params)
