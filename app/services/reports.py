"""Generación automática del reporte de gestión en PDF (ReportLab)."""
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app import config
from app.services import analytics, inventory

TEAL, LIGHT = colors.HexColor("#1456DC"), colors.HexColor("#EAF2FF")  # azul Penguin Logistics


def _table(data, widths=None):
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")), ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def generate_pdf_report(conn, path, start, end) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    cur = config.CURRENCY
    k = analytics.kpis(conn, start, end)
    top = analytics.top_products(conn, start, end, limit=10)
    low = inventory.low_stock(conn)
    soon = inventory.expiring(conn)

    ss = getSampleStyleSheet()
    title = ParagraphStyle("t", parent=ss["Title"], textColor=TEAL, alignment=0, fontSize=22)
    h2 = ParagraphStyle("h", parent=ss["Heading2"], textColor=TEAL, spaceBefore=14)
    none = lambda msg: Paragraph(msg, ss["Normal"])  # noqa: E731
    story = [
        Paragraph("Reporte de gestión de farmacia", title),
        Paragraph(f"{config.BUSINESS_NAME} · {start} a {end} · generado {datetime.now():%d/%m/%Y %H:%M}", ss["Normal"]),
        Spacer(1, 14), Paragraph("Indicadores clave", h2),
        _table([["Indicador", "Valor"], ["Ingresos", f"{cur}{k['revenue']:,.2f}"], ["Utilidad bruta", f"{cur}{k['profit']:,.2f}"],
                ["Margen", f"{k['margin_pct']:.1f} %"], ["Tickets", f"{k['tickets']:,}"],
                ["Ventas con receta", f"{k['prescriptions']:,}"], ["Ticket promedio", f"{cur}{k['avg_ticket']:,.2f}"]],
               [8 * cm, 5 * cm]),
        Paragraph("Medicamentos más vendidos", h2),
    ]
    rows = [["Medicamento", "Unidades", "Ingresos", "Utilidad"]] + [
        [r.product, f"{int(r.units):,}", f"{cur}{r.revenue:,.2f}", f"{cur}{r.profit:,.2f}"] for r in top.itertuples()]
    story.append(_table(rows, [7 * cm, 2.5 * cm, 3.5 * cm, 3.5 * cm]) if len(rows) > 1 else none("Sin ventas en el periodo."))
    story.append(Paragraph("Lotes por vencer (próximos 60 días)", h2))
    rows = [["Medicamento", "Lote", "Vence", "Días", "Unidades"]] + [
        [r.name, r.lot, r.expiry_date, str(r.days_left), str(r.quantity)] for r in soon.itertuples()]
    story.append(_table(rows, [6 * cm, 2.2 * cm, 3 * cm, 2 * cm, 2.3 * cm]) if len(rows) > 1 else none("Sin lotes por vencer."))
    story.append(Paragraph("Stock bajo", h2))
    rows = [["Medicamento", "Stock", "Mínimo"]] + [[r.name, str(int(r.stock)), str(r.min_stock)] for r in low.itertuples()]
    story.append(_table(rows, [9 * cm, 3 * cm, 3 * cm]) if len(rows) > 1 else none("Sin alertas de stock."))
    SimpleDocTemplate(str(path), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                      title="Reporte Penguin Logistics", author=config.APP_NAME).build(story)
    return path
