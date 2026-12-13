"""Genera docs/Manual_Usuario_Penguin_Logistics.pdf: portada, índice, introducción y manual con capturas.

Ejecutar: python scripts/generar_manual.py
Las capturas están en docs/capturas/manual/.
"""
from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SHOTS = DOCS / "capturas" / "manual"
OUT = DOCS / "Manual_Usuario_Penguin_Logistics.pdf"

INTEGRANTES = [("Kevin Alberto Portillo Chávez", "SMSS023125")]
PROYECTO = "Penguin Logistics"
DOCENTE = "Wilian Montes"
GRUPO = "A2"

BLUE = colors.HexColor("#1456DC")
SOFT = colors.HexColor("#EAF2FF")
INK = colors.HexColor("#1B2A44")
GREY = colors.HexColor("#5B6B82")
ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["Normal"], fontSize=10.5, leading=15, alignment=TA_JUSTIFY, spaceAfter=6,
                      textColor=INK)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=18, textColor=BLUE, spaceBefore=4, spaceAfter=10)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=13.5, textColor=BLUE, spaceBefore=10, spaceAfter=6)
LABEL = ParagraphStyle("label", parent=BODY, fontName="Helvetica-Bold", spaceBefore=4, spaceAfter=3)
STEP = ParagraphStyle("step", parent=BODY, leftIndent=18, bulletIndent=4, spaceAfter=3)
CAPTION = ParagraphStyle("cap", parent=BODY, fontSize=9, textColor=GREY, alignment=TA_CENTER, spaceBefore=4,
                         spaceAfter=12)
NOTE = ParagraphStyle("note", parent=BODY, backColor=SOFT, borderColor=BLUE, borderWidth=0.7,
                      borderPadding=(6, 8, 6, 8), leftIndent=8, rightIndent=8, spaceBefore=6, spaceAfter=12)
CENTER = ParagraphStyle("c", parent=BODY, alignment=TA_CENTER)

fig = [0]


class Doc(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ("h1", "h2"):
            level = 0 if flowable.style.name == "h1" else 1
            key = f"h{id(flowable)}"
            self.canv.bookmarkPage(key)
            self.notify("TOCEntry", (level, flowable.getPlainText(), self.page, key))


def steps(items):
    return [Paragraph(t, STEP, bulletText=f"{i}.") for i, t in enumerate(items, 1)]


def shot(name, caption, width=16.4 * cm):
    """Captura con borde y pie de figura numerado."""
    fig[0] += 1
    path = SHOTS / f"{name}.jpg"
    img = Image(str(path), width=width, height=width * 900 / 1440)
    frame = Table([[img]], colWidths=[width])
    frame.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#9DB3D6")),
                               ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    return KeepTogether([frame, Paragraph(f"Figura {fig[0]}. {caption}", CAPTION)])


def table(rows, widths):
    t = Table([[Paragraph(str(c), ParagraphStyle("tc", parent=BODY, fontSize=9.5, leading=12.5, alignment=0,
                                                   spaceAfter=0, textColor=colors.white if i == 0 else INK,
                                                   fontName="Helvetica-Bold" if i == 0 else "Helvetica"))
                for c in row] for i, row in enumerate(rows)], colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), BLUE), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CBD5E1")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SOFT]),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def section(title, purpose, step_list, shots_list, extra=None):
    """Una función del sistema: para qué sirve, pasos y capturas."""
    text = [Paragraph(title, H2), Paragraph(f"<b>Para qué sirve:</b> {purpose}", BODY), Paragraph("Pasos:", LABEL),
            *steps(step_list), *(extra or []), Spacer(1, 4)]
    shots = [shot(n, c) for n, c in shots_list]
    # El título, los pasos y la primera captura van juntos en la misma página.
    return [KeepTogether(text + shots[:1]), *shots[1:]]


def cover():
    s = [Spacer(1, 0.6 * cm)]
    if (DOCS / "ugb_logo.png").exists():
        s.append(Image(str(DOCS / "ugb_logo.png"), width=3.6 * cm, height=3.6 * cm))
    s += [Paragraph("Universidad Gerardo Barrios", ParagraphStyle("u", parent=CENTER, fontSize=15, spaceBefore=6)),
          Paragraph("Programación Computacional III · Parcial Tercer Cómputo", CENTER), Spacer(1, 0.9 * cm)]
    logo = ROOT / "ui" / "assets" / "logo.jpg"   # logo de Penguin Logistics
    if logo.exists():
        s.append(Image(str(logo), width=4.2 * cm, height=4.2 * cm))
    big = ParagraphStyle("big", parent=CENTER, fontSize=28, leading=34, textColor=BLUE, fontName="Helvetica-Bold",
                         spaceBefore=10)
    s += [Paragraph(PROYECTO, big), Paragraph("Farmacia con asistente de voz", ParagraphStyle("s", parent=CENTER, fontSize=13)),
          Spacer(1, 0.3 * cm),
          Paragraph("<b>Manual de usuario</b>", ParagraphStyle("m", parent=CENTER, fontSize=17, leading=22)),
          Spacer(1, 0.9 * cm)]
    s.append(table([["Integrante", "Carnet"]] + [list(i) for i in INTEGRANTES], [10 * cm, 4.5 * cm]))
    s.append(Spacer(1, 0.6 * cm))
    info = Table([["Docente:", DOCENTE], ["Grupo:", GRUPO], ["Fecha:", date.today().strftime("%d/%m/%Y")],
                  ["Repositorio:", "github.com/kalberto279-lgtm/FarmaVoz"]], colWidths=[3.2 * cm, 11.3 * cm])
    info.setStyle(TableStyle([("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 10.5),
                              ("TEXTCOLOR", (0, 0), (-1, -1), INK), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return s + [info, PageBreak()]


def index():
    toc = TableOfContents()
    toc.levelStyles = [ParagraphStyle("t0", fontSize=11.5, leading=20, fontName="Helvetica-Bold", textColor=INK),
                       ParagraphStyle("t1", fontSize=10, leading=15, leftIndent=16, textColor=INK)]
    return [Paragraph("Índice", ParagraphStyle("hi", parent=H1)), toc, PageBreak()]


def introduction():
    return [
        Paragraph("1. Introducción", H1),
        Paragraph("Penguin Logistics es un sistema para farmacias que permite <b>consultar la farmacia sin escribir</b>: "
                  "el cliente pregunta en voz alta y el asistente, Pingüi, le responde con voz y en pantalla. "
                  "Resuelve un problema real de las farmacias de barrio: las filas en el mostrador solo para preguntar "
                  "precio o disponibilidad, y errores como vender lotes vencidos o medicamentos controlados sin receta.", BODY),
        Paragraph("El sistema tiene dos partes:", BODY),
        table([["Parte", "Quién la usa", "Qué permite"],
               ["Tienda", "Clientes, sin iniciar sesión",
                "Buscar medicamentos por nombre o síntoma, preguntar por voz, ver la ficha de cada producto, "
                "agregar al pedido y apartarlo para recogerlo en caja."],
               ["Panel del personal", "Cajeros y administradores, con usuario",
                "Cobrar pedidos y ventas (despacho por vencimiento y control de recetas), inventario por lotes, "
                "clientes, proveedores, panel de ventas, pronóstico de demanda, reportes PDF y usuarios."]],
              [3.2 * cm, 4 * cm, 9.2 * cm]),
        Spacer(1, 8),
        Paragraph("Requisitos", H2),
        Paragraph("Computadora con Windows, macOS o Linux, Python 3.12 o superior, navegador Google Chrome o Microsoft Edge, "
                  "micrófono y conexión a internet para el reconocimiento de voz. La base de datos (SQLite) ya viene "
                  "incluida en el proyecto con 1500 medicamentos de demostración.", BODY),
        Paragraph("Cómo abrir el sistema", H2),
        *steps(["Instala las dependencias una sola vez: <font face='Courier'>pip install -r requirements.txt</font>.",
                "Ejecuta <font face='Courier'>streamlit run ui/streamlit_app.py</font>, o en Windows haz doble clic "
                "en <b>Iniciar_FarmaVoz.bat</b>.",
                "El sistema se abre en el navegador en <b>http://localhost:8501</b>.",
                "La primera vez, cuando el navegador pida permiso para usar el micrófono, pulsa <b>Permitir</b>."]),
        Paragraph("La información de salud que muestra el sistema es orientativa: no sustituye la consulta con un médico "
                  "o farmacéutico.", NOTE),
        PageBreak(),
    ]


def store_manual():
    out = [Paragraph("2. Tienda para clientes", H1),
           Paragraph("Es lo primero que se ve al abrir el sistema. No necesita usuario ni contraseña.", BODY)]
    out += section(
        "2.1 Pantalla de entrada",
        "Recibe a las personas mientras el sistema está listo para usarse.",
        ["Abre el sistema; aparece la pantalla de carga de Penguin Logistics.",
         "Espera a que aparezca el botón <b>Ingresar</b> en la parte de abajo.",
         "Pulsa <b>Ingresar</b> para entrar a la tienda. El asistente saluda y el micrófono se activa."],
        [("01_entrada", "Pantalla de entrada con el botón Ingresar.")])
    out += section(
        "2.2 Página principal de la tienda",
        "Muestra el buscador, las categorías, los accesos rápidos por necesidad y los productos más buscados.",
        ["Arriba está el <b>buscador</b>, el botón <b>Sucursal</b>, el botón <b>Mi pedido</b> y el acceso <b>Personal</b>.",
         "Debajo están las <b>categorías</b> (Analgésicos, Antialérgicos, Vitaminas, etc.): pulsa una para filtrar.",
         "En la esquina inferior derecha está el <b>micrófono</b> y el aviso para preguntar con la voz.",
         "En la sección <b>¿Cuál es tu necesidad?</b> pulsa una opción, por ejemplo «Gripe y tos», para ver los "
         "medicamentos recomendados."],
        [("02_tienda", "Página principal de la tienda."),
         ("04_necesidades", "Accesos rápidos por necesidad y productos más buscados.")])
    out += section(
        "2.3 Buscar medicamentos",
        "Encontrar un medicamento por su nombre, su principio activo o lo que sientes.",
        ["Escribe en el buscador, por ejemplo <b>jarabe para la tos</b>, y presiona Enter.",
         "Aparecen las opciones con su imagen, precio y si están disponibles.",
         "Pingüi resume el resultado en la esquina inferior izquierda: cuántas opciones hay, desde qué precio y en qué pasillo."],
        [("05_busqueda", "Resultados de la búsqueda «jarabe para la tos» con el resumen del asistente.")])
    out += section(
        "2.4 Preguntar con la voz",
        "Usar el sistema sin escribir: buscar, preguntar o agregar al pedido hablando.",
        ["Verifica que el botón del micrófono diga que está escuchando; si está desactivado, púlsalo.",
         "Habla con naturalidad. Pingüi responde en pantalla y en voz alta.",
         "Si te muestra varias opciones para agregar, di cuál quieres, por ejemplo «la de 10 miligramos»."],
        [],
        extra=[Spacer(1, 4), table(
            [["Lo que puedes decir", "Lo que hace el sistema"],
             ["«algo para la tos», «tengo fiebre»", "Busca medicamentos para ese síntoma"],
             ["«¿para qué sirve la loratadina?»", "Explica su uso y abre la ficha del producto"],
             ["«¿cómo se toma el ibuprofeno?»", "Dice la dosis recomendada"],
             ["«¿dónde está la amoxicilina?»", "Dice el pasillo, estante y nivel"],
             ["«agrega dos ibuprofeno de 400»", "Lo agrega al pedido con esa cantidad"],
             ["«muéstrame mi pedido»", "Abre tu pedido para apartarlo"],
             ["«¿a qué hora abren?»", "Dice el horario de la farmacia"],
             ["«ver vitaminas», «volver al inicio»", "Lleva a esa sección"]],
            [7 * cm, 9.4 * cm])])
    out += section(
        "2.5 Ficha del producto",
        "Ver toda la información de un medicamento antes de comprarlo.",
        ["En cualquier producto pulsa <b>Ver</b>.",
         "Revisa el precio, la disponibilidad y la ubicación en tienda (pasillo, estante y nivel).",
         "Abre las secciones <b>Fórmula</b>, <b>Beneficios</b>, <b>Formas de uso</b>, <b>Efectos posibles</b>, "
         "<b>Recomendaciones</b> y <b>Descripción</b> para leer el detalle.",
         "Más abajo aparecen los equivalentes con el mismo principio activo, normalmente más baratos.",
         "Pulsa <b>Volver a la tienda</b> para regresar."],
        [("06_ficha", "Ficha del producto con precio, ubicación y galería."),
         ("07_ficha_detalle", "Secciones de fórmula, beneficios y formas de uso.")])
    out += section(
        "2.6 Agregar al pedido",
        "Elegir los medicamentos que vas a recoger.",
        ["En la ficha, elige la <b>Cantidad</b> con los botones + y −.",
         "Pulsa <b>Agregar</b>; aparece el aviso «Agregado a tu pedido».",
         "También puedes pulsar <b>Agregar</b> directamente en las tarjetas de la tienda, o decirlo por voz."],
        [("08_agregado", "Producto agregado al pedido.")])
    out += section(
        "2.7 Apartar el pedido y recogerlo en caja",
        "Reservar los medicamentos y recibir un número de turno para pagar en caja.",
        ["Pulsa <b>Mi pedido</b> en la parte superior.",
         "Revisa los productos y el total; con el ícono de basura puedes quitar uno.",
         "Escribe tu nombre (el teléfono es opcional).",
         "Pulsa <b>Apartar y recoger en caja</b>.",
         "Aparece tu número de turno, por ejemplo <b>PL-0003</b>. Preséntalo en caja para pagar y recoger. "
         "Si tu pedido incluye medicamentos con receta, lleva la receta."],
        [("09_mi_pedido", "Mi pedido con el total y el formulario para apartar."),
         ("10_turno", "Número de turno del pedido apartado.")])
    out += section(
        "2.8 Información de la sucursal",
        "Consultar el horario de atención.",
        ["Pulsa <b>Sucursal</b> en la parte superior.",
         "Se muestra el nombre de la sucursal y el horario de lunes a domingo."],
        [("03_sucursal", "Información de la sucursal.")])
    return out + [PageBreak()]


def staff_manual():
    out = [Paragraph("3. Panel del personal", H1),
           Paragraph("Es la parte del sistema para cajeros y administradores. El administrador ve todas las secciones; "
                     "el cajero ve Inicio, Asistente de voz, Inventario, Ventas, Pedidos y Clientes.", BODY)]
    out += section(
        "3.1 Iniciar sesión",
        "Entrar al panel con un usuario de la farmacia.",
        ["En la tienda pulsa <b>Personal</b> (arriba a la derecha).",
         "Escribe tu <b>Usuario</b> y tu <b>Contraseña</b>.",
         "Pulsa <b>Entrar</b>. Para regresar sin entrar, pulsa <b>Volver a la tienda</b>."],
        [("11_login", "Pantalla de inicio de sesión.")],
        extra=[Spacer(1, 4), table([["Usuario", "Contraseña", "Rol"],
                                    ["lappland", "texas", "Administrador"],
                                    ["admin", "admin123", "Administrador de demostración"],
                                    ["cajero", "cajero123", "Cajero"]], [4 * cm, 4 * cm, 8.4 * cm])])
    out += section(
        "3.2 Inicio",
        "Ver de un vistazo cómo está la farmacia hoy.",
        ["Al entrar se muestra el resumen: ventas de hoy, tickets, lotes por vencer y lotes vencidos.",
         "Usa el <b>menú</b> de la izquierda para ir a cada sección.",
         "Arriba del menú está el <b>micrófono</b>: puedes decir «abrir inventario» o «ir a ventas»."],
        [("12_inicio_personal", "Inicio del panel del personal.")])
    out += section(
        "3.3 Asistente de voz",
        "Hacer preguntas sobre la farmacia hablando o escribiendo.",
        ["Pulsa el micrófono y haz tu pregunta, por ejemplo «¿cuánto acetaminofén queda?».",
         "O escribe la pregunta en el cuadro de texto y pulsa la flecha.",
         "También puedes tocar uno de los <b>ejemplos</b>.",
         "La respuesta aparece en pantalla con sus datos y se lee en voz alta si está activado "
         "<b>Responder en voz alta</b>."],
        [("13_asistente_de_voz", "Asistente de voz del personal.")])
    out += section(
        "3.4 Inventario",
        "Administrar el catálogo, los lotes y los precios.",
        ["Arriba se ven los totales: medicamentos, unidades vigentes, por vencer, vencidos y stock bajo.",
         "<b>Catálogo</b>: busca por nombre, principio activo o código, y filtra por categoría o por receta.",
         "<b>Lotes y vencimientos</b>: revisa qué vence primero y pulsa <b>Dar de baja lotes vencidos</b>.",
         "<b>Ingresar lote</b>: elige el medicamento, escribe lote, vencimiento y cantidad, y pulsa <b>Registrar entrada</b>.",
         "<b>Nuevo medicamento</b>: llena los datos y pulsa <b>Guardar medicamento</b>.",
         "<b>Precios</b> y <b>Ficha y ubicación</b>: cambia el precio o la ubicación de un medicamento."],
        [("14_inventario", "Inventario con totales y catálogo.")])
    out += section(
        "3.5 Ventas (punto de venta)",
        "Vender en mostrador despachando primero el lote que vence antes.",
        ["Elige el <b>Cliente</b> (o «Consumidor final»).",
         "Elige el <b>Medicamento</b> y la <b>Cantidad</b>, y pulsa <b>Agregar al ticket</b>. Repite para cada producto.",
         "Si el ticket tiene un medicamento con receta, escribe el <b>Número de receta médica</b>; sin él no se puede cobrar.",
         "Pulsa <b>Cobrar venta</b>. El sistema descuenta del lote que vence primero.",
         "Abajo aparecen las <b>Últimas ventas</b>."],
        [("15_ventas", "Punto de venta y últimas ventas.")])
    out += section(
        "3.6 Pedidos",
        "Cobrar y entregar los pedidos que los clientes apartaron en la tienda.",
        ["Cada pedido pendiente muestra su turno, el nombre del cliente, los productos y el total.",
         "Si incluye un medicamento con receta, escribe el <b>Número de receta</b>.",
         "Pulsa <b>Cobrar y entregar</b> cuando el cliente pague; se registra como venta.",
         "Si el cliente no lo recoge, pulsa <b>Cancelar pedido</b>.",
         "Abajo está el <b>Historial de pedidos</b>."],
        [("16_pedidos", "Pedidos pendientes y su historial.")])
    out += section(
        "3.7 Clientes",
        "Registrar clientes y ver su historial de compras.",
        ["<b>Cartera</b>: lista de clientes con sus compras y gasto total.",
         "<b>Nuevo cliente</b>: escribe nombre, teléfono y correo, y pulsa <b>Registrar cliente</b>.",
         "<b>Historial</b>: elige un cliente para ver todas sus compras."],
        [("17_clientes", "Cartera de clientes.")])
    out += section(
        "3.8 Proveedores (administrador)",
        "Registrar los laboratorios y distribuidoras.",
        ["Revisa la lista de proveedores y cuántos medicamentos entrega cada uno.",
         "Para agregar uno, llena <b>Nombre</b>, teléfono y correo, y pulsa <b>Guardar proveedor</b>."],
        [("18_proveedores", "Proveedores.")])
    out += section(
        "3.9 Panel de ventas (administrador)",
        "Ver cómo va la farmacia en un periodo.",
        ["Elige el periodo: <b>Hoy</b>, <b>7 días</b>, <b>30 días</b>, <b>90 días</b> o <b>Personalizado</b>.",
         "Revisa ingresos, utilidad, tickets, ventas con receta y unidades despachadas.",
         "Pasa el mouse sobre las gráficas para ver los valores de cada día."],
        [("19_panel", "Panel de ventas.")])
    out += section(
        "3.10 Pronóstico de demanda (administrador)",
        "Anticipar las ventas de los próximos días con machine learning.",
        ["Mueve la barra <b>Días a pronosticar</b> (de 7 a 60).",
         "Revisa los ingresos previstos, el promedio diario y la precisión del modelo.",
         "En la gráfica, la línea azul es el histórico y la naranja el pronóstico, con su rango probable."],
        [("20_pronostico", "Pronóstico de demanda.")])
    out += section(
        "3.11 Reportes (administrador)",
        "Generar un reporte de gestión en PDF.",
        ["Elige el periodo del reporte.",
         "Pulsa <b>Generar reporte PDF</b>.",
         "Descarga el archivo con el botón que aparece."],
        [("21_reportes", "Generación de reportes PDF.")])
    out += section(
        "3.12 Base de datos (administrador)",
        "Consultar la información guardada, solo para lectura.",
        ["Arriba se ve cuántos registros tiene cada tabla.",
         "<b>Tablas</b>: elige una tabla para ver sus datos.",
         "<b>Consulta SQL</b>: escribe una consulta o elige un ejemplo y pulsa <b>Ejecutar consulta</b>. "
         "Solo se permiten consultas de lectura."],
        [("22_base_de_datos", "Explorador de la base de datos.")])
    out += section(
        "3.13 Usuarios (administrador)",
        "Crear las cuentas del personal.",
        ["Revisa la lista de usuarios y su rol.",
         "Llena <b>Usuario</b>, <b>Nombre completo</b> y <b>Contraseña</b> (mínimo 6 caracteres).",
         "Elige el <b>Rol</b> (administrador o cajero) y pulsa <b>Crear usuario</b>."],
        [("23_usuarios", "Administración de usuarios.")])
    out += [PageBreak(), Paragraph("4. Solución de problemas", H1),
            table([["Problema", "Solución"],
                   ["El micrófono no responde",
                    "Usa Chrome o Edge, revisa que el permiso del micrófono esté en «Permitir» (candado junto a la "
                    "dirección) y que haya internet."],
                   ["No se escucha la voz del asistente", "Sube el volumen. El navegador habla después del primer toque en la página."],
                   ["Un medicamento no se puede cobrar", "Si requiere receta, escribe el número de receta. Revisa que haya existencias vigentes."],
                   ["No veo algunas secciones del menú", "Esas secciones son solo para el administrador."],
                   ["El puerto 8501 está ocupado", "Cierra la otra ventana del sistema o usa otro puerto: "
                    "<font face='Courier'>--server.port 8502</font>."]],
                  [5.4 * cm, 11 * cm])]
    return out


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(GREY)
    canvas.drawString(2 * cm, 1.2 * cm, f"{PROYECTO} · Manual de usuario")
    canvas.drawRightString(letter[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")
    canvas.restoreState()


def build() -> Path:
    doc = Doc(str(OUT), pagesize=letter, leftMargin=2.2 * cm, rightMargin=2.2 * cm, topMargin=1.9 * cm,
              bottomMargin=1.9 * cm, title=f"{PROYECTO}: manual de usuario", author=", ".join(n for n, _ in INTEGRANTES))
    story = cover() + index() + introduction() + store_manual() + staff_manual()
    doc.multiBuild(story, onLaterPages=footer)
    return OUT


if __name__ == "__main__":
    print(build())
