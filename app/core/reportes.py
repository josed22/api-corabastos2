import io
from datetime import date, datetime
from decimal import Decimal

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

TITULOS = {"reservas": "Reporte de reservas", "precios": "Reporte de precios del día", "inventario": "Reporte de inventario"}
MIME = {"xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "pdf": "application/pdf"}
COLUMNAS_DINERO = {"Total", "Precio", "Precio anterior"}


def _valor(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, (date, datetime)):
        return v.isoformat()[:10]
    return "" if v is None else v


def _texto(columna, v):
    v = _valor(v)
    if isinstance(v, float):
        return f"${v:,.0f}" if columna in COLUMNAS_DINERO else f"{v:,.2f}"
    return str(v)


def generar_xlsx(tipo: str, filas: list[dict], resumen: str) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = TITULOS[tipo][:31]
    columnas = list(filas[0].keys()) if filas else ["Sin datos"]
    ws.append([TITULOS[tipo]]); ws["A1"].font = Font(bold=True, size=14)
    ws.append([resumen])
    ws.append([])
    ws.append(columnas)
    for c in range(1, len(columnas) + 1):
        celda = ws.cell(row=4, column=c)
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor="2E75B6")
        celda.alignment = Alignment(horizontal="center")
    for fila in filas:
        ws.append([_valor(fila[c]) for c in columnas])
    for i, c in enumerate(columnas, start=1):
        ancho = max([len(str(c))] + [len(str(_valor(f[c]))) for f in filas]) if filas else len(c)
        ws.column_dimensions[get_column_letter(i)].width = min(ancho + 3, 45)
        if c in COLUMNAS_DINERO:
            for r in range(5, 5 + len(filas)):
                ws.cell(row=r, column=i).number_format = '"$"#,##0'
    ws.freeze_panes = "A5"
    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()


def generar_pdf(tipo: str, filas: list[dict], resumen: str) -> bytes:
    salida = io.BytesIO()
    doc = SimpleDocTemplate(salida, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=28, bottomMargin=28,
                            title=TITULOS[tipo])
    estilos = getSampleStyleSheet()
    partes = [Paragraph(TITULOS[tipo], estilos["Title"]), Paragraph(resumen, estilos["Normal"]), Spacer(1, 12)]
    if filas:
        columnas = list(filas[0].keys())
        datos = [columnas] + [[_texto(c, f[c]) for c in columnas] for f in filas]
        tabla = Table(datos, repeatRows=1)
        tabla.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E75B6")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6FA")]),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#C8D3DF")),
        ]))
        partes.append(tabla)
    else:
        partes.append(Paragraph("No hay datos para los filtros seleccionados.", estilos["Normal"]))
    doc.build(partes)
    return salida.getvalue()


def generar(formato: str, tipo: str, filas: list[dict], resumen: str) -> bytes:
    return generar_xlsx(tipo, filas, resumen) if formato == "xlsx" else generar_pdf(tipo, filas, resumen)
