"""Genera docs/Informe_FarmaVoz.pdf (Laboratorio 2: segundo avance). Ejecutar: python scripts/generar_informe.py

Edite INTEGRANTES para completar los carnets y vuelva a ejecutar el script.
"""
from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUT = DOCS / "Informe_FarmaVoz.pdf"

INTEGRANTES = [("Kevin Alberto Portillo Chávez", "SMSS023125"), ("Fernando Vladimir Obispo Gómez", "Pendiente")]
DOCENTE = "Wilian Montes"
GRUPO = "A2"
FECHA = date(2026, 11, 29).strftime("%d/%m/%Y")

TEAL = colors.HexColor("#0F766E")
ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["Normal"], fontSize=11, leading=16, alignment=TA_JUSTIFY, spaceAfter=8)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], textColor=TEAL, fontSize=18, spaceAfter=10)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=TEAL, fontSize=13, spaceBefore=8)
CENTER = ParagraphStyle("c", parent=BODY, alignment=TA_CENTER)
CAPTION = ParagraphStyle("cap", parent=ss["Italic"], fontSize=9, alignment=TA_CENTER, textColor=colors.HexColor("#475569"))
BULLET = ParagraphStyle("b", parent=BODY, leftIndent=14, bulletIndent=4, spaceAfter=4)


class Doc(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ("h1", "h2"):
            self.notify("TOCEntry", (0 if flowable.style.name == "h1" else 1, flowable.getPlainText(), self.page))


def bullets(items):
    return [Paragraph(t, BULLET, bulletText="•") for t in items]


def table(rows, widths):
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CBD5E1")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F0FDFA")]),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def cover():
    s = [Spacer(1, 1 * cm)]
    if (DOCS / "ugb_logo.png").exists():
        s.append(Image(str(DOCS / "ugb_logo.png"), width=4.2 * cm, height=4.2 * cm))
    big = ParagraphStyle("big", parent=CENTER, fontSize=26, leading=32, textColor=TEAL, fontName="Helvetica-Bold")
    s += [Spacer(1, 0.8 * cm), Paragraph("Universidad Gerardo Barrios", ParagraphStyle("u", parent=CENTER, fontSize=16)),
          Spacer(1, 1 * cm)]
    rows = [["Facultad:", "Ciencias y Tecnologías"], ["Materia:", "Programación Computacional III"],
            ["Actividad:", "Laboratorio 2 — Segundo avance del proyecto"], ["Docente:", DOCENTE], ["Grupo:", GRUPO]]
    t = Table(rows, colWidths=[4 * cm, 10 * cm])
    t.setStyle(TableStyle([("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 12),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    s += [t, Spacer(1, 1 * cm), Paragraph("Proyecto", CENTER), Paragraph("FarmaVoz", big),
          Paragraph("Sistema de gestión para farmacias con asistente de voz", CENTER), Spacer(1, 1 * cm)]
    s.append(table([["Integrante", "Carnet"]] + [list(i) for i in INTEGRANTES], [10 * cm, 4 * cm]))
    s += [Spacer(1, 1.2 * cm), Paragraph(f"Fecha de entrega: {FECHA}", CENTER), PageBreak()]
    return s


def build():
    story = cover()
    toc = TableOfContents()
    toc.levelStyles = [ParagraphStyle("t0", fontSize=12, leading=20, fontName="Helvetica-Bold"),
                       ParagraphStyle("t1", fontSize=10.5, leading=16, leftIndent=18)]
    story += [Paragraph("Índice", ParagraphStyle("idx", parent=H1)), toc, PageBreak()]

    story += [Paragraph("1. Introducción", H1), Paragraph(
        "FarmaVoz es una aplicación web desarrollada en Python para administrar una farmacia: medicamentos, lotes y "
        "fechas de vencimiento, ventas con control de recetas, clientes, proveedores, indicadores de negocio, "
        "pronóstico de demanda y reportes. Su característica principal es un asistente de voz: el usuario pulsa el "
        "micrófono, dice lo que necesita y la aplicación busca la información al instante en toda la base de datos.", BODY),
        Paragraph("Este documento describe las funcionalidades implementadas para el segundo avance, cómo instalar y "
                  "usar el sistema, y presenta en los anexos capturas de pantalla de sus funciones principales.", BODY)]

    story += [Paragraph("2. Problemática", H1), Paragraph(
        "En la mayoría de empresas, y en particular en las farmacias, el personal tiene que escribir y buscar "
        "manualmente lo que necesita: revisar en cuadernos u hojas de cálculo cuántas unidades quedan de un "
        "medicamento, qué lotes están por vencer, el precio de un producto o cuánto se vendió en el día. Esto genera "
        "demoras en la atención al cliente, errores de captura, pérdidas por medicamentos que se vencen sin venderse "
        "y ventas de medicamentos controlados sin registrar la receta.", BODY), Paragraph(
        "Con FarmaVoz la persona solo tiene que presionar el micrófono y decir lo que necesita. La aplicación "
        "interpreta la petición, busca entre todo lo que tiene registrado (inventario, lotes, ventas, clientes y "
        "proveedores) y entrega la respuesta en segundos, en pantalla y en voz alta, sin necesidad de escribir.", BODY),
        Paragraph("Delimitación", H2), *bullets([
            "Una farmacia local con un punto de venta y usuarios con rol de administrador o cajero.",
            "Consultas por voz en español sobre los datos propios de la farmacia (no da diagnósticos médicos).",
            "Persistencia local en SQLite; el reconocimiento de voz requiere conexión a internet."]),
        Paragraph("Verificación", H2), *bullets([
            "24 pruebas automáticas (unittest) verifican cada regla de negocio y 16 frases del asistente.",
            "Indicadores medibles: tiempo de respuesta de una consulta, ventas sin receta rechazadas, lotes vencidos detectados."])]

    story += [Paragraph("3. Funcionalidades implementadas en el segundo avance", H1)]
    feats = [
        ("Inicio de sesión y roles", "Pantalla de acceso con animación de entrada. Usuarios administrador y cajero; las "
         "contraseñas se guardan cifradas (PBKDF2-SHA256 con sal). El cajero solo ve las secciones de atención."),
        ("Micrófono permanente", "Se activa solo al iniciar sesión y escucha de forma continua (Web Speech API del navegador). Permite moverse por la app con comandos como «abrir inventario» o «ir a ventas» y enviar preguntas al asistente sin tocar nada. Ignora lo que escucha mientras la app lee una respuesta."),
        ("Asistente de voz", "Graba la voz con el micrófono, la convierte en texto (SpeechRecognition) e identifica la "
         "intención: existencias, precio, lotes y vencimientos de un medicamento, productos por vencer o vencidos, ventas "
         "de hoy, ayer, la semana o el mes, más vendidos, stock bajo, medicamentos por síntoma, con receta, clientes y "
         "proveedores; además registra clientes nuevos dictando nombre, teléfono y correo. Reconoce nombres mal pronunciados o mal escritos, responde en pantalla y en voz alta, y guarda "
         "cada consulta en la base de datos."),
        ("Inventario por lotes", "Catálogo de 36 medicamentos con principio activo, presentación, indicación y "
         "proveedor. Las existencias se calculan sumando lotes no vencidos. Alertas de lotes por vencer (60 días), "
         "vencidos (con baja automática) y stock bajo. Registro de entradas de lote y de nuevos medicamentos."),
        ("Punto de venta", "Ticket en pantalla, cliente opcional, despacho FEFO (primero el lote que vence antes) y "
         "número de receta obligatorio para medicamentos controlados. Cada venta es una transacción atómica."),
        ("Clientes y proveedores", "Registro con validación de teléfono y correo, historial de compras y gasto por cliente."),
        ("Panel de indicadores", "Ingresos, utilidad, margen, ventas con receta, medicamentos estrella, ventas por "
         "categoría y mapa de horas pico."),
        ("Pronóstico de demanda", "Modelo de machine learning (regresión Ridge) que predice los ingresos de los próximos "
         "días con banda de confianza, publica su error (MAE y MAPE) y sugiere una orden de compra descargable."),
        ("Reportes PDF y base de datos", "Reporte de gestión generado automáticamente y explorador de la base SQLite con "
         "consultas de solo lectura."),
    ]
    story.append(table([["Funcionalidad", "Descripción"]] + [[Paragraph(f"<b>{a}</b>", BODY), Paragraph(b, BODY)]
                                                             for a, b in feats], [4.2 * cm, 12.3 * cm]))

    story += [Paragraph("4. Tecnologías y librerías", H1), table([["Librería", "Versión", "Uso"]] + [
        ["Python", "3.12+", "Lenguaje principal"], ["streamlit", "1.67.0", "Interfaz web y micrófono"],
        ["pandas", "3.1.1", "Análisis de datos"], ["numpy", "2.5.5", "Cálculo numérico"],
        ["scikit-learn", "1.9.1", "Pronóstico (machine learning)"], ["plotly", "7.2.0", "Gráficas interactivas"],
        ["reportlab", "5.1.2", "Reportes PDF"], ["SpeechRecognition", "3.18.0", "Voz a texto"],
        ["segno", "1.6.6", "Códigos QR"], ["sqlite3", "estándar", "Base de datos"]], [4.5 * cm, 3 * cm, 9 * cm])]

    story += [Paragraph("5. Instalación", H1), *bullets([
        "Instalar Python 3.12 o superior y Git.",
        "Clonar el repositorio: <font face='Courier'>git clone https://github.com/kalberto279-lgtm/FarmaVoz.git</font>",
        "Crear el entorno virtual: <font face='Courier'>python -m venv .venv</font> y activarlo "
        "(<font face='Courier'>.venv\\Scripts\\activate</font> en Windows).",
        "Instalar dependencias: <font face='Courier'>pip install -r requirements.txt</font>",
        "Ejecutar: <font face='Courier'>streamlit run ui/streamlit_app.py</font> (o doble clic en Iniciar_FarmaVoz.bat) y abrir http://localhost:8501",
        "Ingresar con lappland / texas (administrador) o cajero / cajero123 (cajero)."])]

    story += [Paragraph("6. Uso", H1), *bullets([
        "<b>Asistente de voz:</b> pulsar el micrófono, decir la petición (por ejemplo «¿cuánto acetaminofén queda?») y "
        "volver a pulsar. La respuesta aparece y se lee en voz alta.",
        "<b>Vender:</b> en Ventas elegir cliente, medicamento y cantidad, agregar al ticket, escribir la receta si se "
        "pide y pulsar Cobrar venta.",
        "<b>Recibir mercadería:</b> en Inventario → Ingresar lote, registrar lote, vencimiento y unidades.",
        "<b>Revisar alertas:</b> en Inicio o Inventario → Lotes y vencimientos.",
        "<b>Reportes:</b> en Reportes elegir el periodo y descargar el PDF."]),
        Paragraph("El manual completo está en docs/MANUAL_USUARIO.md del repositorio.", BODY)]

    story += [PageBreak(), Paragraph("Anexos: capturas de pantalla", H1)]
    shots = [("00_intro", "Animación de entrada"), ("01_login", "Inicio de sesión"), ("02_inicio", "Inicio con indicadores y alertas"),
             ("03_asistente", "Asistente de voz registrando un cliente dictado"), ("04_inventario", "Inventario de medicamentos"),
             ("05_ventas", "Punto de venta"), ("06_clientes", "Clientes"), ("07_panel", "Panel de ventas"),
             ("08_pronostico", "Pronóstico de demanda"), ("09_base_datos", "Explorador de la base de datos")]
    for n, (name, caption) in enumerate(shots, 1):
        path = DOCS / "capturas" / f"{name}.jpg"
        if path.exists():
            story.append(KeepTogether([Paragraph(f"Anexo {n}. {caption}", H2),
                                       Image(str(path), width=16.5 * cm, height=16.5 * cm * 1000 / 1440),
                                       Paragraph(caption, CAPTION), Spacer(1, 10)]))

    def footer(canvas, doc):
        if doc.page > 1:
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(colors.HexColor("#64748B"))
            canvas.drawString(2 * cm, 1.2 * cm, "FarmaVoz · Programación Computacional III · UGB")
            canvas.drawRightString(letter[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")

    Doc(str(OUT), pagesize=letter, leftMargin=2.2 * cm, rightMargin=2.2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
        title="Informe FarmaVoz — Segundo avance", author="Grupo A2").multiBuild(story, onLaterPages=footer)
    print("Informe generado:", OUT)


if __name__ == "__main__":
    build()
