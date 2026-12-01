"""Genera docs/Guia_Instalacion_Penguin_Logistics.pdf: la problemática que resuelve la app y cómo instalarla.

Ejecutar: python scripts/generar_guia_instalacion.py
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "Guia_Instalacion_Penguin_Logistics.pdf"
LOGO = ROOT / "ui" / "assets" / "logo.jpg"
REPO = "https://github.com/kalberto279-lgtm/FarmaVoz"

BLUE = colors.HexColor("#1456DC")
SOFT = colors.HexColor("#EAF2FF")
INK = colors.HexColor("#1B2A44")
ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["Normal"], fontSize=11, leading=16, alignment=TA_JUSTIFY, spaceAfter=8,
                      textColor=INK)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], textColor=BLUE, fontSize=18, spaceBefore=6, spaceAfter=10)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=BLUE, fontSize=13, spaceBefore=8, spaceAfter=6)
CENTER = ParagraphStyle("c", parent=BODY, alignment=TA_CENTER)
BULLET = ParagraphStyle("b", parent=BODY, leftIndent=16, bulletIndent=4, spaceAfter=4)
CODE = ParagraphStyle("code", fontName="Courier", fontSize=9.5, leading=13, textColor=colors.white)
NOTE = ParagraphStyle("note", parent=BODY, backColor=SOFT, borderColor=BLUE, borderWidth=0.8,
                      borderPadding=(7, 9, 7, 9), leftIndent=9, rightIndent=9, spaceBefore=14, spaceAfter=14)


def bullets(items):
    return [Paragraph(t, BULLET, bulletText="•") for t in items]


def code(text):
    """Bloque de comandos: fondo oscuro y letra monoespaciada."""
    t = Table([[Preformatted(text, CODE)]], colWidths=[16.2 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0A1630")),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 7),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    t.spaceAfter = 10
    return t


def table(rows, widths):
    t = Table([[Paragraph(str(c), ParagraphStyle("tc", parent=BODY, fontSize=9.5, leading=12.5, alignment=0,
                                                   spaceAfter=0, textColor=colors.white if i == 0 else INK,
                                                   fontName="Helvetica-Bold" if i == 0 else "Helvetica"))
                for c in row] for i, row in enumerate(rows)], colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLUE), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SOFT]),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def step(n, title, *content):
    # El título no queda solo al final de una página: va junto a lo primero que explica.
    return KeepTogether([Paragraph(f"Paso {n}. {title}", H2), content[0]]), *content[1:]


def cover():
    s = [Spacer(1, 1.2 * cm)]
    if LOGO.exists():
        s += [Image(str(LOGO), width=6.5 * cm, height=6.5 * cm), Spacer(1, 0.8 * cm)]
    big = ParagraphStyle("big", parent=CENTER, fontSize=26, leading=32, textColor=BLUE, fontName="Helvetica-Bold")
    s += [Paragraph("Penguin Logistics", big),
          Paragraph("Farmacia con asistente de voz", ParagraphStyle("st", parent=CENTER, fontSize=14)),
          Spacer(1, 0.6 * cm),
          Paragraph("<b>Problemática y guía de instalación</b>", ParagraphStyle("gt", parent=CENTER, fontSize=16,
                                                                               leading=20)),
          Spacer(1, 1.6 * cm)]
    rows = [["Universidad:", "Universidad Gerardo Barrios"], ["Materia:", "Programación Computacional III"],
            ["Grupo:", "A2"], ["Docente:", "Wilian Montes"],
            ["Estudiante:", "Kevin Alberto Portillo Chávez (SMSS023125)"], ["Repositorio:", REPO]]
    t = Table(rows, colWidths=[3.4 * cm, 11 * cm])
    t.setStyle(TableStyle([("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 11),
                           ("TEXTCOLOR", (0, 0), (-1, -1), INK), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return s + [t, PageBreak()]


def problem():
    return [
        Paragraph("1. La problemática", H1),
        Paragraph(
            "En una farmacia de barrio, tanto el cliente como el personal pierden tiempo buscando información a mano. "
            "El cliente llega al mostrador y pregunta cuánto cuesta un medicamento, si hay, cómo se toma o si existe "
            "uno más barato. Para eso hace fila, aunque solo quiera una respuesta. Muchas personas, sobre todo adultos "
            "mayores o quienes no se llevan bien con la tecnología, no saben buscar en una página o se les dificulta "
            "escribir el nombre de un medicamento.", BODY),
        Paragraph(
            "Del otro lado del mostrador, el cajero escribe nombres en un sistema o revisa los estantes para saber "
            "cuánto queda, qué lote vence primero o dónde está un producto. Mientras tanto, la fila crece.", BODY),
        Paragraph("Consecuencias más comunes", H2),
        *bullets([
            "<b>Filas y esperas largas</b> por preguntas sencillas de precio o disponibilidad.",
            "<b>Venta de lotes vencidos</b> porque no se despacha primero el que vence antes.",
            "<b>Medicamentos controlados vendidos sin receta</b> por descuido.",
            "<b>Quedarse sin existencias</b> de lo que más se vende, por no ver a tiempo lo que se está acabando.",
            "<b>Clientes que se van sin comprar</b> porque no encontraron lo que buscaban o no supieron preguntarlo.",
        ]),
        Paragraph("2. Cómo la resuelve Penguin Logistics", H1),
        Paragraph(
            "La idea central es <b>consultar la farmacia sin escribir</b>: la persona pregunta en voz alta y el "
            "asistente, Pingüi, le responde con voz y en pantalla. La aplicación tiene dos caras:", BODY),
        table([
            ["Cara", "Para quién", "Qué puede hacer"],
            ["Tienda", "Clientes (sin iniciar sesión)",
             "Preguntar por voz «algo para la tos» o «¿tienen loratadina?»; ver precio, si hay, en qué pasillo está, "
             "cómo se toma y sus equivalentes más baratos; agregar al pedido por voz («agrega dos loratadina de "
             "10 mg»); apartar el pedido y recogerlo en caja con un número de turno."],
            ["Panel del personal", "Cajeros y administradores (con usuario)",
             "Cobrar pedidos y registrar ventas; el sistema despacha primero el lote que vence antes (FEFO) y exige "
             "receta en los medicamentos controlados; inventario por lotes, alertas de vencimiento y de existencias "
             "bajas, clientes, pronóstico de demanda y reportes en PDF."],
        ], [3 * cm, 3.6 * cm, 9.4 * cm]),
        Spacer(1, 10),
        Paragraph("Beneficios", H2),
        *bullets([
            "El cliente resuelve sus dudas solo, sin hacer fila, y llega a caja con su pedido listo.",
            "Personas que no saben o no pueden escribir también pueden buscar sus medicamentos.",
            "El cliente nunca ve costos, utilidades ni existencias exactas: solo lo que necesita.",
            "Se evitan ventas de lotes vencidos y de medicamentos controlados sin receta.",
            "El personal ve a tiempo qué se está acabando y qué está por vencer.",
        ]),
        Paragraph("La aplicación orienta, pero no sustituye al médico ni al farmacéutico: siempre recomienda "
                  "consultar a un profesional de la salud.", NOTE),
    ]


def install():
    return [
        Paragraph("3. Requisitos", H1),
        table([
            ["Requisito", "Detalle"],
            ["Sistema operativo", "Windows 10/11, macOS o Linux"],
            ["Python", "Versión 3.12 o superior (python.org/downloads)"],
            ["Git", "Para descargar el proyecto (git-scm.com/downloads). También puede descargarse como ZIP."],
            ["Navegador", "Google Chrome o Microsoft Edge (el micrófono y la voz funcionan mejor ahí)"],
            ["Micrófono y bocinas", "Para hablar con el asistente y escuchar sus respuestas"],
            ["Internet", "Necesario solo para el reconocimiento de voz; las búsquedas funcionan sin conexión"],
        ], [4.2 * cm, 11.8 * cm]),
        Spacer(1, 6),
        Paragraph("4. Instalación paso a paso", H1),
        Paragraph("Los comandos se escriben en una terminal: en Windows, <b>PowerShell</b> o <b>Símbolo del "
                  "sistema</b>; en macOS o Linux, la <b>Terminal</b>.", BODY),
        *step(1, "Instalar Python y Git",
             Paragraph("Descarga e instala Python 3.12 o superior. En Windows, en la primera pantalla del instalador "
                       "marca la casilla <b>«Add python.exe to PATH»</b>. Luego instala Git con las opciones "
                       "predeterminadas. Para comprobar que quedaron instalados:", BODY),
             code("python --version\ngit --version")),
        *step(2, "Descargar el proyecto",
             code(f"git clone {REPO}.git\ncd FarmaVoz"),
             Paragraph("Sin Git: en la página del repositorio pulsa <b>Code → Download ZIP</b>, descomprime la "
                       "carpeta y abre la terminal dentro de ella.", BODY)),
        *step(3, "Crear y activar el entorno virtual",
             Paragraph("El entorno virtual guarda las librerías del proyecto sin mezclarlas con las del sistema.", BODY),
             code("python -m venv .venv\n\n"
                  "# Windows\n.venv\\Scripts\\activate\n\n"
                  "# macOS / Linux\nsource .venv/bin/activate"),
             Paragraph("Al activarlo, la terminal muestra <b>(.venv)</b> al inicio de la línea.", BODY)),
        *step(4, "Instalar las dependencias",
             code("pip install -r requirements.txt"),
             Paragraph("Instala Streamlit, pandas, Plotly, ReportLab y las demás librerías del proyecto. Tarda unos "
                       "minutos la primera vez.", BODY)),
        *step(5, "Ejecutar la aplicación",
             code("streamlit run ui/streamlit_app.py"),
             Paragraph("Se abre sola en el navegador en <b>http://localhost:8501</b>. En Windows también se puede "
                       "abrir con doble clic en <b>Iniciar_FarmaVoz.bat</b>. Para detenerla, presiona "
                       "<b>Ctrl + C</b> en la terminal.", BODY)),
        Paragraph("La base de datos <b>data/farmavoz.db</b> ya viene incluida con 1500 medicamentos de demostración, "
                  "lotes, clientes y ventas. No hay que configurar ningún servidor.", NOTE),
        Paragraph("5. Primer uso", H1),
        Paragraph("Tienda para clientes", H2),
        *bullets([
            "Al abrir la app aparece la tienda y Pingüi saluda: «Pregunta lo que necesitas, sin necesidad de escribir».",
            "La primera vez, el navegador pide permiso para usar el micrófono: pulsa <b>Permitir</b>.",
            "Habla con naturalidad: «algo para el dolor», «¿tienen amoxicilina?», «agrega dos ibuprofeno de 400».",
            "Abre <b>Mi pedido</b>, escribe tu nombre y pulsa <b>Apartar y recoger en caja</b> para recibir tu turno.",
        ]),
        Paragraph("Panel del personal", H2),
        Paragraph("Pulsa <b>Personal</b> en la parte superior e ingresa con uno de estos usuarios de demostración:",
                  BODY),
        table([
            ["Usuario", "Contraseña", "Rol"],
            ["lappland", "texas", "Administrador (todas las secciones)"],
            ["admin", "admin123", "Administrador de demostración"],
            ["cajero", "cajero123", "Cajero: inicio, asistente, inventario, ventas, pedidos y clientes"],
        ], [3.4 * cm, 3.4 * cm, 9.2 * cm]),
        Spacer(1, 8),
        Paragraph("6. Solución de problemas", H1),
        table([
            ["Problema", "Solución"],
            ["«python» no se reconoce como comando",
             "Reinstala Python marcando «Add python.exe to PATH», o usa <b>py</b> en lugar de <b>python</b>."],
            ["El micrófono no responde",
             "Usa Chrome o Edge, revisa que el permiso del micrófono esté en «Permitir» (ícono del candado junto a la "
             "dirección) y que haya internet."],
            ["No se escucha la voz del asistente",
             "Sube el volumen. Algunos navegadores no dejan hablar hasta que tocas la página una vez."],
            ["Error al activar el entorno en PowerShell",
             "Ejecuta una vez: <b>Set-ExecutionPolicy -Scope CurrentUser RemoteSigned</b> y vuelve a activarlo."],
            ["El puerto 8501 está ocupado",
             "Cierra la otra ventana de la app o usa: <b>streamlit run ui/streamlit_app.py --server.port 8502</b>."],
        ], [5.2 * cm, 10.8 * cm]),
        Spacer(1, 8),
        Paragraph("Para verificar que todo funciona, se pueden correr las pruebas automáticas del proyecto:", BODY),
        code("python -m unittest discover -s tests -v"),
    ]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(2 * cm, 1.2 * cm, "Penguin Logistics · Problemática y guía de instalación")
    canvas.drawRightString(letter[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")
    canvas.restoreState()


def build() -> Path:
    doc = SimpleDocTemplate(str(OUT), pagesize=letter, leftMargin=2.3 * cm, rightMargin=2.3 * cm, topMargin=2 * cm,
                            bottomMargin=2 * cm, title="Penguin Logistics: problemática y guía de instalación",
                            author="Kevin Alberto Portillo Chávez")
    doc.build(cover() + problem() + install(), onLaterPages=footer)
    return OUT


if __name__ == "__main__":
    print(build())
