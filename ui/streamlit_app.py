"""Interfaz web de Penguin Logistics (Streamlit). Ejecutar: streamlit run ui/streamlit_app.py"""
import hashlib
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app import config
from app.db import get_connection
from app.exceptions import FarmaVozError
from app.logging_config import setup_logging
from app.services import (analytics, assistant, auth, customers, explorer, forecast, inventory, reports, sales, seed,
                          speech, store)
from ui import storefront, theme, voice
from ui.theme import PALETTE, SEQUENTIAL

st.set_page_config(page_title=config.APP_NAME, page_icon=":material/medication:", layout="wide",
                   initial_sidebar_state="expanded")
setup_logging()
theme.inject()
theme.loading_indicator()
st.markdown("<style>.brand .logo img{width:100%;height:100%;object-fit:cover}</style>", unsafe_allow_html=True)
if st.query_params.get("noanim"):  # capturas de pantalla: muestra todo sin animaciones
    st.markdown("<style>*,*::before,*::after{animation:none!important;transition:none!important}</style>",
                unsafe_allow_html=True)

WALK_IN = "Consumidor final"
YES_NO = {1: "Sí", 0: "No"}


@st.cache_resource
def get_db():
    conn = get_connection()
    if not auth.has_users(conn):  # primera ejecución: base vacía → carga la demostración
        seed.load_demo_data(conn)
    return conn


def money(value: float) -> str:
    return f"{config.CURRENCY}{value:,.2f}"


def user() -> dict | None:
    return st.session_state.get("user")


def is_admin() -> bool:
    return bool(user()) and user()["role"] == "admin"


def glass(key: str):
    return st.container(key=f"glass_{key}")


def show_chart(fig, key: str, height: int = 340):
    fig.update_layout(height=height)
    st.plotly_chart(fig, key=key, config={"displayModeBar": False, "locale": "es"})


def period(key: str, default: str = "30 días"):
    presets = {"Hoy": 1, "7 días": 7, "30 días": 30, "90 días": 90, "Personalizado": None}
    today = date.today()
    c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
    choice = c1.segmented_control("Periodo", list(presets), default=default, key=f"{key}_preset") or default
    if presets[choice]:
        start, end = today - timedelta(days=presets[choice] - 1), today
        c2.caption(f"{start:%d/%m/%Y} — {end:%d/%m/%Y}")
        return start, end
    picked = c2.date_input("Rango", (today - timedelta(days=29), today), max_value=today, key=f"{key}_range",
                           format="DD/MM/YYYY")
    if len(picked) != 2:
        st.info("Selecciona la fecha final del rango.")
        st.stop()
    return picked


def product_columns(**extra):
    cfg = {"code": "Código", "name": "Medicamento", "active_ingredient": "Principio activo", "presentation": "Presentación",
           "category": "Categoría", "indication": "Indicación", "supplier": "Proveedor",
           "price": st.column_config.NumberColumn("Precio", format="$%.2f"),
           "cost": st.column_config.NumberColumn("Costo", format="$%.2f"),
           "stock": "Existencias", "min_stock": "Mínimo", "next_expiry": "Próx. vencimiento",
           "requires_prescription": "Receta", "lot": "Lote", "expiry_date": "Vence", "quantity": "Unidades",
           "days_left": "Días restantes", "location": "Ubicación"}
    cfg.update(extra)
    return cfg


def run_safely(action, success: str | None = None):
    """Ejecuta una acción de negocio y traduce los errores de dominio a mensajes amigables."""
    try:
        result = action()
        if success:
            st.session_state.flash = success.format(result=result)
            st.rerun()
        return result
    except FarmaVozError as exc:
        st.error(str(exc), icon=":material/error:")
    return None


# ───────────────────────────── Inicio de sesión ─────────────────────────────
def page_login(db):
    st.button("Volver a la tienda", icon=":material/arrow_back:", on_click=lambda: st.session_state.pop("staff_login", None))
    left, right = st.columns([1.25, 1], gap="large", vertical_alignment="center")
    with left:
        theme.login_art(config.APP_NAME, config.TAGLINE)
    with right, st.form("login"):
        st.markdown('<div class="login-card"><h2>Iniciar sesión</h2><p>Ingresa con tu usuario de la farmacia.</p></div>',
                    unsafe_allow_html=True)
        username = st.text_input("Usuario", placeholder="lappland", autocomplete="username")
        password = st.text_input("Contraseña", type="password", placeholder="••••••••", autocomplete="current-password")
        if st.form_submit_button("Entrar", type="primary", icon=":material/login:", width="stretch"):
            try:
                st.session_state.user = auth.authenticate(db, username, password)
                st.session_state.flash = f"Bienvenido, {st.session_state.user['full_name'].split()[0]}"
                st.rerun()
            except FarmaVozError as exc:
                st.error(str(exc), icon=":material/lock:")
        st.markdown('<div class="hint"><b>Usuarios</b><br>Administrador: lappland / texas<br>'
                    'Cajero: cajero / cajero123</div>', unsafe_allow_html=True)


# ───────────────────────────── Inicio ─────────────────────────────
def page_home(db):
    u = user()
    theme.hero('Revisa tus datos <span class="grad">sin la necesidad de escribir</span>',
               badge=config.APP_NAME,
               chips=("Asistente de voz", "Lotes y vencimientos", "Control de recetas", "Pronóstico ML"))
    today = date.today()
    k_today, k30 = analytics.kpis(db, today, today), analytics.kpis(db, today - timedelta(days=29), today)
    low, soon, gone = inventory.low_stock(db), inventory.expiring(db), inventory.expired(db)
    top = analytics.top_products(db, today - timedelta(days=6), today, 1)
    theme.ticker([
        f"Ventas de hoy <b>{money(k_today['revenue'])}</b>", f"Tickets de hoy <b>{k_today['tickets']:,}</b>",
        f"Más vendido de la semana <b>{top.iloc[0]['product'] if len(top) else '—'}</b>",
        f"Por vencer (60 días) <span class='warn'>{len(soon)} lotes</span>",
        f"Lotes vencidos <span class='warn'>{len(gone)}</span>", f"Stock bajo <span class='warn'>{len(low)} medicamentos</span>",
        f"Margen 30 días <span class='up'>{k30['margin_pct']:.1f} %</span>",
        f"Pedidos por entregar <span class='warn'>{len(store.list_orders(db))}</span>",
    ])
    theme.section("Tu farmacia hoy", "Resumen de los últimos 30 días", eyebrow="En vivo")
    theme.kpi_row([("Ingresos", money(k30["revenue"]), "últimos 30 días"),
                   ("Utilidad bruta", money(k30["profit"]), f"{k30['margin_pct']:.1f} % de margen"),
                   ("Ventas con receta", f"{k30['prescriptions']:,}", f"de {k30['tickets']:,} tickets"),
                   ("Ticket promedio", money(k30["avg_ticket"]), "por venta")])
    theme.section("Alertas", "Lo que necesita tu atención", eyebrow="Notificaciones")
    feed = [("low", f"{r.name} está por vencer", f"Lote {r.lot} · vence el {r.expiry_date} ({r.days_left} días) · {r.quantity} u.")
            for r in soon.head(3).itertuples()]
    feed += [("order", f"Reabastecer: {r.name}", f"Quedan {int(r.stock)} u. (mínimo {r.min_stock})") for r in low.head(2).itertuples()]
    feed += [("sale", f"{r.customer} compró {int(r.units)} producto(s)", f"{money(r.total)} · {r.sold_at}")
             for r in sales.recent_sales(db, 2).itertuples()]
    theme.activity_feed(feed or [("sale", "Todo en orden", "No hay alertas pendientes")])
    if len(gone):
        st.warning(f"Hay {len(gone)} lote(s) vencidos en bodega. Retíralos desde Inventario → Lotes.", icon=":material/warning:")
    theme.section("Módulos", "Toca «Abrir» para entrar", eyebrow="Penguin Logistics")
    modules = [m for m in MODULES if m[1] in allowed_pages()]
    for start in range(0, len(modules), 4):
        cols = st.columns(4)
        for col, (i, (ico, title, text)) in zip(cols, enumerate(modules[start:start + 4], start)):
            with col:
                theme.feature_card(i, ico, title, text)
                st.button(f"Abrir {title}", key=f"open_{i}", icon=":material/arrow_forward:", width="stretch",
                          on_click=go_to, args=(title,))


# ───────────────────────────── Asistente de voz ─────────────────────────────
def handle_query(db, text: str, source: str):
    answer = assistant.ask(db, text, user()["id"])
    st.session_state.setdefault("chat", []).insert(0, (datetime.now().strftime("%H:%M"), source, text, answer))
    st.session_state.chat = st.session_state.chat[:8]


speak = voice.speak


FICHA_CSS = """<style>
.store { display:grid; grid-template-columns:repeat(9,1fr); gap:6px; padding:14px; border-radius:18px;
  background:#050B18; border:1px solid rgba(76,155,255,.2); }
.store .ais { height:92px; border-radius:8px; background:rgba(143,166,198,.10); display:flex; align-items:flex-end;
  justify-content:center; font-size:.7rem; font-weight:700; color:#8FA6C6; padding-bottom:6px; }
.store .ais.on { background:linear-gradient(180deg,#2276E9,#1456DC); color:#fff; box-shadow:0 0 22px rgba(34,118,233,.9);
  animation:aisle 1.6s ease-in-out infinite; }
.store .door { grid-column:1 / -1; text-align:center; font-size:.72rem; color:#8FA6C6; letter-spacing:.14em; }
@keyframes aisle { 0%,100% { transform:scale(1) } 50% { transform:scale(1.06) } }
@media (prefers-reduced-motion: reduce) { .store .ais.on { animation:none; } }
.ficha-loc { font-size:1.05rem; font-weight:800; color:#EAF2FF; margin-top:10px; }
.ficha-loc span { color:#4C9BFF; }
</style>"""


def open_in_inventory(name: str, pid: int) -> None:
    """Callback: lleva al Inventario con el medicamento buscado y su ficha seleccionada."""
    st.session_state.inv_search = name.split(" · ")[0]
    st.session_state.ficha_pid = pid
    st.session_state.ficha_select = pid
    go_to("Inventario")


def render_ficha(db, pid: int, key: str) -> None:
    """Ficha del medicamento: ubicación en el mapa de la farmacia, precio, existencias e información de uso."""
    p = inventory.get_product(db, pid)
    info = inventory.drug_info(db, p["active_ingredient"]) or {}
    aisle = int(p["location"].split()[1]) if p["location"].startswith("Pasillo") else 0
    st.markdown(FICHA_CSS, unsafe_allow_html=True)
    with glass(f"ficha_{key}"):
        left, right = st.columns([1, 1.35], gap="large")
        with left:
            theme.panel_title("Dónde está", "Mapa de la farmacia (vista desde la entrada)")
            cells = "".join(f'<div class="ais{" on" if i == aisle else ""}">P{i}</div>' for i in range(1, 10))
            st.markdown(f'<div class="store">{cells}<div class="door">▲ ENTRADA · CAJA</div></div>'
                        f'<div class="ficha-loc">Ubicación: <span>{theme._esc(p["location"] or "Sin ubicación")}</span></div>',
                        unsafe_allow_html=True)
        with right:
            theme.panel_title(p["name"], f"{p['active_ingredient']} · {p['presentation']} · {p['category']}")
            c1, c2, c3 = st.columns(3)
            c1.metric("Precio", money(p["price"]))
            c2.metric("Existencias", f"{int(p['stock'])} u.")
            c3.metric("Receta", "Sí" if p["requires_prescription"] else "No")
            st.markdown(f"**Para qué sirve:** {p['indication']}  \n"
                        f"**Cómo tomarlo:** {info.get('how_to_take', '—')}  \n"
                        f"**Efectos posibles:** {info.get('side_effects', '—')}  \n"
                        f"**Recomendaciones:** {info.get('recommendations', '—')}  \n"
                        f"**Uso médico:** {info.get('medical_use', '—')}")
            st.caption(assistant.DISCLAIMER)
        st.markdown("**Equivalentes y alternativas**")
        st.dataframe(inventory.equivalents(db, pid), hide_index=True, width="stretch", height=230,
                     column_config=product_columns(relation="Relación"))
        st.button("Abrir en Inventario", key=f"go_{key}", icon=":material/inventory_2:", type="primary",
                  on_click=open_in_inventory, args=(p["name"], pid))


def page_assistant(db):
    st.markdown(f'<div class="voice-hero"><div class="mic">{theme.icon("mic", "#fff")}</div>'
                '<h2>¿Qué necesitas?</h2><p>Pulsa el micrófono, habla y vuelve a pulsar para terminar. '
                'Penguin Logistics entiende tu petición y busca la respuesta al instante.</p>'
                '<div class="waves">' + "<i></i>" * 7 + '</div></div>', unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 2.2, 1])
    with mid:
        audio = st.audio_input("Micrófono", label_visibility="collapsed", key="mic")
        if audio is not None:
            data = audio.getvalue()
            digest = hashlib.sha1(data).hexdigest()
            if st.session_state.get("last_audio") != digest:
                st.session_state.last_audio = digest
                with st.spinner("Escuchando y buscando…"):
                    try:
                        text = speech.transcribe(data)
                        handle_query(db, text, "voz")
                    except FarmaVozError as exc:
                        st.warning(str(exc), icon=":material/mic_off:")
        if os.getenv("FARMAVOZ_AUTOLOGIN") and (demo_q := st.query_params.get("q")) and not st.session_state.get("chat"):
            handle_query(db, demo_q, "voz")  # solo para capturas automáticas
        if pending := st.session_state.pop("pending_voice", None):
            handle_query(db, pending, "voz")
        typed = st.chat_input("…o escribe tu petición: «¿cuánto acetaminofén queda?»")
        if typed:
            handle_query(db, typed, "texto")
        st.caption("Ejemplos (tócalos para probar):")
        cols = st.columns(2)
        for i, ex in enumerate(assistant.EXAMPLES[:6]):
            if cols[i % 2].button(ex, key=f"ex_{i}", width="stretch"):
                handle_query(db, ex, "ejemplo")

    chat = st.session_state.get("chat", [])
    if not chat:
        theme.empty_state("Aún no hay preguntas", "Usa el micrófono o un ejemplo para empezar.")
        return
    voice_on = st.toggle("Responder en voz alta", value=True, key="tts")
    for n, (hour, source, text, ans) in enumerate(chat):
        st.markdown(f'<div class="bubble me"><small>Tú · {hour} · {source}</small>{theme._esc(text)}</div>'
                    f'<div class="bubble bot"><small>Penguin Logistics</small><b class="t">{theme._esc(ans.title)}</b>'
                    f'{theme._esc(ans.text)}</div>', unsafe_allow_html=True)
        for tip in ans.tips:
            st.markdown(f'<div class="tipline">• {theme._esc(tip)}</div>', unsafe_allow_html=True)
        if n == 0 and ans.product_id:
            render_ficha(db, ans.product_id, key=f"chat_{hour}_{len(chat)}")
        if ans.table is not None and len(ans.table):
            st.dataframe(ans.table, hide_index=True, width="stretch", column_config=product_columns())
        if n == 0 and st.session_state.get("bubble_shown") != (hour, text, len(chat)):
            st.session_state.bubble_shown = (hour, text, len(chat))   # solo con cada respuesta nueva
            theme.speech_bubble(f"{ans.title}. {ans.text}", config.APP_NAME)
        if n == 0 and voice_on:
            speak(ans.text, f"{hour}{text}")
        if n == 0 and len(chat) > 1:
            st.divider()
            st.caption("Consultas anteriores")


# ───────────────────────────── Inventario ─────────────────────────────
def page_inventory(db):
    theme.section("Inventario de medicamentos", "Catálogo, lotes, vencimientos y precios", eyebrow="Bodega")
    products = inventory.list_products(db)
    soon, gone, low = inventory.expiring(db), inventory.expired(db), inventory.low_stock(db)
    theme.kpi_row([("Medicamentos", f"{len(products)}", "en catálogo"),
                   ("Unidades vigentes", f"{int(products['stock'].sum()):,}", "listas para vender"),
                   ("Por vencer", f"{len(soon)}", f"lotes en {config.EXPIRY_WARNING_DAYS} días"),
                   ("Vencidos", f"{len(gone)}", "lotes por retirar"), ("Stock bajo", f"{len(low)}", "medicamentos")])
    st.write("")
    tabs = st.tabs([":material/medication: Catálogo", ":material/event_busy: Lotes y vencimientos",
                    ":material/move_to_inbox: Ingresar lote", ":material/add_box: Nuevo medicamento", ":material/sell: Precios",
                    ":material/info: Ficha y ubicación"])
    with tabs[5]:
        names = dict(zip(products["id"].astype(int), products["name"]))
        ids = list(names)
        default = st.session_state.get("ficha_pid")
        pid = st.selectbox("Medicamento", ids, index=ids.index(default) if default in names else 0,
                           format_func=names.get, key="ficha_select")
        render_ficha(db, pid, key="inv")
    with tabs[0]:
        if st.session_state.get("ficha_pid"):
            st.info("Abriste un medicamento desde el asistente: su ficha y ubicación están en la pestaña «Ficha y ubicación».",
                    icon=":material/info:")
        c1, c2, c3 = st.columns([3, 2, 1.2])
        search = c1.text_input("Buscar", placeholder="Nombre, principio activo o código…", label_visibility="collapsed",
                               key="inv_search")
        cats = c2.multiselect("Categoría", sorted(products["category"].unique()), placeholder="Todas las categorías",
                              label_visibility="collapsed")
        only_rx = c3.toggle("Solo con receta")
        view = products
        if search:
            s = search.lower()
            view = view[view["name"].str.lower().str.contains(s, regex=False)
                        | view["active_ingredient"].str.lower().str.contains(s, regex=False)
                        | view["code"].str.lower().str.contains(s, regex=False)]
        if cats:
            view = view[view["category"].isin(cats)]
        if only_rx:
            view = view[view["requires_prescription"] == 1]
        st.dataframe(view.drop(columns=["id", "cost"]).assign(requires_prescription=view["requires_prescription"].map(YES_NO)),
                     hide_index=True, width="stretch", height=470, column_config=product_columns(
                         stock=st.column_config.ProgressColumn("Existencias", format="%d", min_value=0,
                                                               max_value=max(int(products["stock"].max()), 1))))
        st.caption(f"{len(view)} de {len(products)} medicamentos")
    with tabs[1]:
        c1, c2 = st.columns(2, gap="large")
        with c1:
            theme.panel_title("Por vencer", f"Lotes que vencen en los próximos {config.EXPIRY_WARNING_DAYS} días")
            st.dataframe(soon.drop(columns="id"), hide_index=True, width="stretch", column_config=product_columns(
                days_left=st.column_config.ProgressColumn("Días restantes", format="%d", min_value=0,
                                                          max_value=config.EXPIRY_WARNING_DAYS)))
        with c2:
            theme.panel_title("Vencidos", "No se pueden vender: retíralos del estante")
            st.dataframe(gone.drop(columns="id"), hide_index=True, width="stretch", column_config=product_columns())
            if len(gone) and is_admin():
                if st.button("Dar de baja lotes vencidos", icon=":material/delete_sweep:", type="primary"):
                    run_safely(lambda: inventory.discard_expired(db), "{result} unidades vencidas dadas de baja")
    labels = {int(r.id): f"{r.code} · {r.name}  (stock {int(r.stock)})" for r in products.itertuples()}
    with tabs[2]:
        with st.form("batch", clear_on_submit=True):
            pid = st.selectbox("Medicamento", list(labels), format_func=labels.get)
            c1, c2, c3 = st.columns(3)
            lot = c1.text_input("Número de lote", placeholder="L2026-001")
            expiry = c2.date_input("Fecha de vencimiento", inventory.default_expiry(), min_value=date.today() + timedelta(days=1),
                                   format="DD/MM/YYYY")
            qty = c3.number_input("Unidades", min_value=1, step=1, value=24)
            if st.form_submit_button("Registrar entrada", type="primary", icon=":material/move_to_inbox:"):
                run_safely(lambda: inventory.receive_batch(db, pid, lot, expiry, qty), f"Lote registrado: {int(qty)} unidades")
    with tabs[3]:
        sup = inventory.list_suppliers(db)
        sup_names = {None: "— Sin proveedor —", **dict(zip(sup["id"].astype(int), sup["name"]))}
        with st.form("new_product", clear_on_submit=True):
            c1, c2 = st.columns(2)
            code, name = c1.text_input("Código", placeholder="ANA-010"), c2.text_input("Nombre comercial", placeholder="Paracetamol 750 mg")
            ingredient, presentation = c1.text_input("Principio activo"), c2.text_input("Presentación", placeholder="Caja 20 tabletas")
            category, indication = c1.text_input("Categoría", placeholder="Analgésicos"), c2.text_input("Indicación", placeholder="Dolor y fiebre")
            price = c1.number_input("Precio de venta", min_value=0.0, step=0.05, format="%.2f")
            cost = c2.number_input("Costo", min_value=0.0, step=0.05, format="%.2f")
            min_stock = c1.number_input("Stock mínimo (alerta)", min_value=0, step=1, value=15)
            supplier = c2.selectbox("Proveedor", list(sup_names), format_func=sup_names.get)
            rx = st.toggle("Requiere receta médica")
            if st.form_submit_button("Guardar medicamento", type="primary", icon=":material/save:"):
                run_safely(lambda: inventory.add_product(db, code, name, ingredient, presentation, category, price, cost,
                                                         rx, min_stock, supplier, indication),
                           f"Medicamento «{name.strip()}» creado. Registra su primer lote en «Ingresar lote».")
    with tabs[4]:
        pid = st.selectbox("Medicamento", list(labels), format_func=labels.get, key="price_pid")
        cur = products.set_index("id").loc[pid]
        c1, c2, c3 = st.columns([1.4, 1.4, 1], vertical_alignment="bottom")
        price = c1.number_input("Precio", min_value=0.0, step=0.05, format="%.2f", value=float(cur["price"]), key=f"p_{pid}")
        cost = c2.number_input("Costo", min_value=0.0, step=0.05, format="%.2f", value=float(cur["cost"]), key=f"c_{pid}")
        if c3.button("Guardar", type="primary", icon=":material/save:", width="stretch", disabled=not is_admin()):
            run_safely(lambda: inventory.update_price(db, pid, price, cost), f"Precio de «{cur['name']}» actualizado")
        if price > 0:
            st.caption(f"Margen resultante: {(price - cost) / price * 100:.1f} %" + ("" if is_admin() else " · Solo el administrador puede cambiar precios."))


# ───────────────────────────── Ventas ─────────────────────────────
def page_sales(db):
    theme.section("Punto de venta", "Despacho por lote que vence primero y control de recetas", eyebrow="Caja")
    cart: list = st.session_state.setdefault("cart", [])
    products = inventory.list_products(db)
    products = products[products["stock"] > 0]
    catalog = {int(r.id): r for r in products.itertuples()}
    clients = customers.list_customers(db)
    client_names = {None: WALK_IN, **dict(zip(clients["id"].astype(int), clients["name"]))}
    left, right = st.columns([1.25, 1], gap="large")
    with left, glass("pos"):
        theme.panel_title("Agregar medicamentos")
        cid = st.selectbox("Cliente", list(client_names), format_func=client_names.get, key="sale_customer")
        c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
        pid = c1.selectbox("Medicamento", list(catalog), format_func=lambda i: f"{catalog[i].name} — {money(catalog[i].price)}"
                           f"  ·  stock {int(catalog[i].stock)}" + ("  ·  RECETA" if catalog[i].requires_prescription else ""))
        qty = c2.number_input("Cantidad", min_value=1, step=1, value=1)
        if st.button("Agregar al ticket", icon=":material/add_shopping_cart:", width="stretch"):
            p, in_cart = catalog[pid], sum(r["qty"] for r in cart if r["id"] == pid)
            if in_cart + qty > p.stock:
                st.error(f"Solo hay {int(p.stock)} unidades vigentes de «{p.name}».", icon=":material/error:")
            else:
                line = next((r for r in cart if r["id"] == pid), None)
                if line:
                    line["qty"] += int(qty)
                else:
                    cart.append({"id": pid, "name": p.name, "qty": int(qty), "price": float(p.price), "rx": bool(p.requires_prescription)})
                st.toast(f"{int(qty)} × {p.name} agregado", icon=":material/shopping_cart:")
                st.rerun()
        if cart:
            remove = st.selectbox("Quitar un medicamento", [None] + [r["id"] for r in cart],
                                  format_func=lambda i: "—" if i is None else next(r["name"] for r in cart if r["id"] == i))
            if remove is not None and st.button("Quitar del ticket", icon=":material/remove_shopping_cart:"):
                cart[:] = [r for r in cart if r["id"] != remove]
                st.rerun()
    with right:
        if not cart:
            theme.empty_state("El ticket está vacío", "Agrega medicamentos desde el panel de la izquierda.")
        else:
            total = sum(r["qty"] * r["price"] for r in cart)
            theme.receipt(config.BUSINESS_NAME, f"{datetime.now():%d/%m/%Y %H:%M} · {client_names[cid]} · {user()['full_name']}",
                          [(r["name"] + (" (Rx)" if r["rx"] else ""), r["qty"], money(r["qty"] * r["price"])) for r in cart], money(total))
            st.write("")
            needs_rx = any(r["rx"] for r in cart)
            rx = st.text_input("Número de receta médica", placeholder="RX-12345", disabled=not needs_rx,
                               help="Obligatorio si el ticket incluye medicamentos con receta.")
            b1, b2 = st.columns([2, 1])
            if b1.button("Cobrar venta", type="primary", icon=":material/point_of_sale:", width="stretch"):
                sale_id = run_safely(lambda: sales.register_sale(db, [(r["id"], r["qty"]) for r in cart], cid, user()["id"],
                                                                 rx if needs_rx else None))
                if sale_id:
                    cart.clear()
                    st.session_state.flash = f"Venta #{sale_id} registrada por {money(total)}"
                    st.session_state.celebrate = True
                    st.rerun()
            if b2.button("Vaciar", icon=":material/delete:", width="stretch"):
                cart.clear()
                st.rerun()
    theme.section("Últimas ventas", "Las 15 transacciones más recientes")
    st.dataframe(sales.recent_sales(db), hide_index=True, width="stretch", column_config={
        "id": st.column_config.NumberColumn("Venta", format="#%d"), "sold_at": "Fecha y hora", "customer": "Cliente",
        "units": "Unidades", "total": st.column_config.NumberColumn("Total", format="$%.2f"), "prescription": "Receta"})


# ───────────────────────────── Clientes y proveedores ─────────────────────────────
def page_orders(db):
    theme.section("Pedidos de clientes", "Apartados desde la tienda: cóbralos al entregarlos", eyebrow="Caja")
    pending = store.list_orders(db)
    if pending.empty:
        theme.empty_state("Sin pedidos pendientes", "Cuando un cliente aparte desde la tienda, aparecerá aquí.")
    for r in pending.itertuples():
        with st.expander(f"{r.code} · {r.customer_name} · {money(r.total)}", expanded=True, icon=":material/receipt_long:"):
            st.markdown(f"{r.items}  \nApartado: {r.created_at}" + (f" · Tel. {r.phone}" if r.phone else ""))
            rx = st.text_input("Número de receta", key=f"ord_rx_{r.id}", placeholder="RX-00000") if r.needs_rx else None
            a, b = st.columns(2)
            if a.button("Cobrar y entregar", key=f"ord_ok_{r.id}", type="primary", icon=":material/point_of_sale:",
                        width="stretch"):
                if run_safely(lambda: store.complete_order(db, r.id, user()["id"], rx)) is not None:
                    st.session_state.flash = f"Pedido {r.code} cobrado y entregado"
                    st.rerun()
            if b.button("Cancelar pedido", key=f"ord_x_{r.id}", icon=":material/cancel:", width="stretch"):
                if run_safely(lambda: store.cancel_order(db, r.id) or True) is not None:
                    st.rerun()
    st.markdown("**Historial de pedidos**")
    st.dataframe(store.list_orders(db, status=None, limit=30), hide_index=True, width="stretch",
                 column_order=["code", "customer_name", "created_at", "status", "items", "total"],
                 column_config={"code": "Turno", "customer_name": "Cliente", "created_at": "Fecha", "status": "Estado",
                                "items": "Productos", "total": st.column_config.NumberColumn("Total", format="$%.2f")})


def page_customers(db):
    theme.section("Clientes", "Pacientes frecuentes e historial de compras", eyebrow="Relación")
    df = customers.list_customers(db)
    tab_list, tab_new, tab_hist = st.tabs([":material/groups: Cartera", ":material/person_add: Nuevo cliente",
                                           ":material/receipt_long: Historial"])
    with tab_list:
        st.dataframe(df.drop(columns="id"), hide_index=True, width="stretch", height=420, column_config={
            "name": "Cliente", "phone": "Teléfono", "email": "Correo", "purchases": "Compras", "last_visit": "Última visita",
            "spent": st.column_config.ProgressColumn("Gasto total", format="$%.2f", min_value=0,
                                                     max_value=max(float(df["spent"].max()) if len(df) else 1, 1.0))})
    with tab_new, st.form("new_customer", clear_on_submit=True):
        name = st.text_input("Nombre completo")
        c1, c2 = st.columns(2)
        phone, email = c1.text_input("Teléfono (opcional)", placeholder="7777-8888"), c2.text_input("Correo (opcional)")
        if st.form_submit_button("Registrar cliente", type="primary", icon=":material/person_add:"):
            run_safely(lambda: customers.add_customer(db, name, phone, email), f"Cliente «{name.strip()}» registrado")
    with tab_hist:
        if df.empty:
            theme.empty_state("Sin clientes", "Registra clientes y asócialos a sus ventas.")
            return
        names = dict(zip(df["id"].astype(int), df["name"]))
        cid = st.selectbox("Cliente", list(names), format_func=names.get)
        row = df.set_index("id").loc[cid]
        c1, c2, c3 = st.columns(3)
        c1.metric("Compras", int(row["purchases"]))
        c2.metric("Gasto total", money(row["spent"]))
        c3.metric("Ticket promedio", money(row["spent"] / row["purchases"]) if row["purchases"] else money(0))
        st.dataframe(customers.purchase_history(db, cid), hide_index=True, width="stretch", column_config={
            "sale": st.column_config.NumberColumn("Venta", format="#%d"), "sold_at": "Fecha", "product": "Medicamento",
            "quantity": "Cant.", "unit_price": st.column_config.NumberColumn("Precio", format="$%.2f"),
            "subtotal": st.column_config.NumberColumn("Subtotal", format="$%.2f")})


def page_suppliers(db):
    theme.section("Proveedores", "Laboratorios y distribuidoras que abastecen la farmacia", eyebrow="Compras")
    c1, c2 = st.columns([1.4, 1], gap="large")
    with c1:
        st.dataframe(inventory.list_suppliers(db).drop(columns="id"), hide_index=True, width="stretch", column_config={
            "name": "Proveedor", "phone": "Teléfono", "email": "Correo", "products": "Medicamentos"})
    with c2, st.form("new_supplier", clear_on_submit=True):
        theme.panel_title("Nuevo proveedor")
        name = st.text_input("Nombre")
        phone, email = st.text_input("Teléfono (opcional)"), st.text_input("Correo (opcional)")
        if st.form_submit_button("Guardar proveedor", type="primary", icon=":material/local_shipping:"):
            run_safely(lambda: inventory.add_supplier(db, name, phone, email), f"Proveedor «{name.strip()}» registrado")


# ───────────────────────────── Panel, pronóstico y reportes ─────────────────────────────
def page_dashboard(db):
    theme.section("Panel de ventas", "Cómo va la farmacia en el periodo seleccionado", eyebrow="Analítica")
    start, end = period("dash")
    k = analytics.kpis(db, start, end)
    theme.kpi_row([("Ingresos", money(k["revenue"]), "ventas totales"),
                   ("Utilidad bruta", money(k["profit"]), f"{k['margin_pct']:.1f} % de margen"),
                   ("Tickets", f"{k['tickets']:,}", "ventas registradas"), ("Con receta", f"{k['prescriptions']:,}", "ventas"),
                   ("Unidades", f"{int(k['units']):,}", "despachadas")])
    daily = analytics.daily_sales(db, start, end)
    if daily.empty:
        theme.empty_state("Sin ventas en este periodo", "Elige otro rango.")
        return
    with glass("daily"):
        theme.panel_title("Ingresos diarios")
        daily["ma7"] = daily["revenue"].rolling(7, min_periods=1).mean()
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=daily["date"], y=daily["revenue"], name="Ingreso diario", mode="lines",
                                 line=dict(color=PALETTE[0], width=2, shape="spline", smoothing=0.6), fill="tozeroy",
                                 fillcolor="rgba(51,140,237,.14)", hovertemplate="%{x|%a %d/%m}<br><b>$%{y:,.2f}</b><extra></extra>"))
        if len(daily) >= 7:
            fig.add_trace(go.Scatter(x=daily["date"], y=daily["ma7"], name="Promedio 7 días", mode="lines",
                                     line=dict(color=PALETTE[1], width=2), hovertemplate="Promedio: $%{y:,.2f}<extra></extra>"))
        fig.update_layout(hovermode="x unified", yaxis_tickprefix="$")
        show_chart(fig, "daily", 320)
    left, right = st.columns(2)
    with left, glass("top"):
        top = analytics.top_products(db, start, end, 8).iloc[::-1]
        theme.panel_title("Medicamentos estrella", "Top 8 por ingresos")
        fig = go.Figure(go.Bar(x=top["revenue"], y=top["product"], orientation="h", marker_color=PALETTE[0],
                               customdata=top[["units", "profit"]], hovertemplate="<b>%{y}</b><br>$%{x:,.2f}<br>"
                               "%{customdata[0]:,} unidades<br>Utilidad $%{customdata[1]:,.2f}<extra></extra>"))
        fig.update_layout(xaxis_tickprefix="$", xaxis=dict(showgrid=True))
        show_chart(fig, "top")
    with right, glass("cat"):
        cat = analytics.category_breakdown(db, start, end)
        theme.panel_title("Ventas por categoría", "Las 7 principales; el resto se agrupa en «Otras»")
        if len(cat) > 7:
            other = cat.iloc[7:]["revenue"].sum()
            cat = pd.concat([cat.iloc[:7], pd.DataFrame([{"category": "Otras", "revenue": other}])], ignore_index=True)
        colors = PALETTE[:len(cat) - 1] + ["#9CA3AF"] if len(cat) == 8 else PALETTE[:len(cat)]
        fig = go.Figure(go.Pie(labels=cat["category"], values=cat["revenue"], hole=0.62, sort=False,
                               marker=dict(colors=colors, line=dict(color="#020409", width=2)), textinfo="percent",
                               textfont=dict(size=12, color="#fff"),
                               hovertemplate="<b>%{label}</b><br>$%{value:,.2f} · %{percent}<extra></extra>"))
        fig.update_layout(legend=dict(orientation="v", x=1, y=0.5))
        show_chart(fig, "cat")
    with glass("heat"):
        theme.panel_title("Horas pico", "Tickets por día y hora: úsalo para planificar turnos")
        grid = analytics.weekday_hour(db, start, end)
        fig = go.Figure(go.Heatmap(z=grid.to_numpy(), x=[f"{h}:00" for h in grid.columns], y=list(grid.index), xgap=2, ygap=2,
                                   colorscale=[[i / (len(SEQUENTIAL) - 1), c] for i, c in enumerate(SEQUENTIAL)],
                                   colorbar=dict(title="Tickets", thickness=10, outlinewidth=0),
                                   hovertemplate="%{y} %{x}<br><b>%{z} tickets</b><extra></extra>"))
        fig.update_layout(yaxis=dict(autorange="reversed", showgrid=False), xaxis=dict(showgrid=False))
        show_chart(fig, "heat", 300)


def _urgency_style(v):
    return {"Crítico": "background-color:#FDECEC;color:#B42318;font-weight:700",
            "Atención": "background-color:#FEF4E2;color:#92400E;font-weight:700",
            "OK": "background-color:#E7F7EC;color:#006C10;font-weight:700"}.get(v, "")


def page_forecast(db):
    theme.section("Pronóstico de demanda", "Machine learning para anticipar ventas y reabastecer a tiempo", eyebrow="Inteligencia")
    horizon = st.slider("Días a pronosticar", 7, 60, 14)
    try:
        res = forecast.forecast_revenue(analytics.daily_sales(db, date.today() - timedelta(days=180), date.today()), horizon)
    except FarmaVozError as exc:
        st.warning(str(exc), icon=":material/info:")
        return
    theme.kpi_row([("Ingresos previstos", money(res.forecast["predicted"].sum()), f"próximos {horizon} días"),
                   ("Promedio diario", money(res.forecast["predicted"].mean()), "estimado"),
                   ("Error medio (MAE)", money(res.mae), "validado en 14 días reales"),
                   ("Precisión", f"{100 - res.mape:.1f} %", f"MAPE {res.mape:.1f} %")])
    with glass("fc"):
        theme.panel_title("Histórico y pronóstico", "La banda es el rango probable (~90 % de confianza)")
        hist, fc = res.history.tail(60), res.forecast
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=list(fc["date"]) + list(fc["date"][::-1]), y=list(fc["upper"]) + list(fc["lower"][::-1]),
                                 fill="toself", line=dict(width=0), fillcolor="rgba(244,114,48,.16)", name="Rango 90 %", hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=hist["date"], y=hist["revenue"], name="Histórico", mode="lines", line=dict(color=PALETTE[0], width=2),
                                 hovertemplate="%{x|%a %d/%m}<br><b>$%{y:,.2f}</b><extra>Histórico</extra>"))
        fig.add_trace(go.Scatter(x=fc["date"], y=fc["predicted"], name="Pronóstico", mode="lines+markers",
                                 line=dict(color=PALETTE[1], width=2, dash="dash"), marker=dict(size=8, line=dict(color="#fff", width=2)),
                                 hovertemplate="%{x|%a %d/%m}<br><b>$%{y:,.2f}</b><extra>Pronóstico</extra>"))
        fig.update_layout(yaxis_tickprefix="$")
        show_chart(fig, "fc", 380)
    theme.section("Sugerencias de compra", "Según la rotación de las últimas 4 semanas, para cubrir 7 días")
    sug = forecast.reorder_suggestions(db, horizon=7)
    sug["days_left"] = sug["days_left"].replace(float("inf"), None).astype(float).round(1)
    sug["urgency"] = sug["urgency"].astype(str)
    table = sug[["code", "product", "stock", "daily_avg", "days_left", "suggested", "urgency"]]
    st.dataframe(table.style.map(_urgency_style, subset=["urgency"]).format({"daily_avg": "{:.1f}", "days_left": "{:.1f}"}, na_rep="—"),
                 hide_index=True, width="stretch", column_config={"code": "Código", "product": "Medicamento", "stock": "Existencias",
                 "daily_avg": "Venta diaria", "days_left": "Días de cobertura", "suggested": "Pedir", "urgency": "Urgencia"})
    st.download_button("Descargar orden de compra (CSV)", table[table["suggested"] > 0].to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"orden_compra_{date.today()}.csv", mime="text/csv", icon=":material/download:")


def page_reports(db):
    theme.section("Reportes", "PDF de gestión con un clic", eyebrow="Automatización")
    start, end = period("rep")
    if st.button("Generar reporte PDF", type="primary", icon=":material/picture_as_pdf:"):
        with st.spinner("Generando reporte…"):
            path = run_safely(lambda: reports.generate_pdf_report(db, config.REPORTS_DIR / f"reporte_{start}_{end}.pdf", start, end))
        if path:
            st.session_state.report = str(path)
    path = st.session_state.get("report")
    if path and Path(path).exists():
        st.success("Reporte listo: incluye indicadores, más vendidos, lotes por vencer y stock bajo.", icon=":material/check_circle:")
        st.download_button(f"Descargar {Path(path).name}", Path(path).read_bytes(), file_name=Path(path).name,
                           mime="application/pdf", icon=":material/download:", type="primary")


# ───────────────────────────── Base de datos y usuarios ─────────────────────────────
EXAMPLES_SQL = {
    "Existencias por medicamento": "SELECT p.code, p.name, ps.stock, ps.next_expiry\nFROM products p JOIN product_stock ps ON ps.id = p.id\nORDER BY ps.stock",
    "Lotes que vencen en 90 días": "SELECT p.name, b.lot, b.expiry_date, b.quantity FROM batches b\nJOIN products p ON p.id = b.product_id\n"
                                   "WHERE b.expiry_date BETWEEN date('now') AND date('now','+90 day') ORDER BY b.expiry_date",
    "Ventas con receta por mes": "SELECT strftime('%Y-%m', sold_at) AS mes, COUNT(*) AS ventas\nFROM sales WHERE prescription IS NOT NULL GROUP BY mes",
    "Consultas de voz más frecuentes": "SELECT intent, COUNT(*) AS veces FROM voice_queries GROUP BY intent ORDER BY veces DESC",
}


def page_database(db):
    theme.section("Base de datos", "SQLite relacional con llaves foráneas y una vista de existencias", eyebrow="Persistencia")
    tbls = explorer.tables(db)
    size = config.DB_PATH.stat().st_size / 1024 if config.DB_PATH.exists() else 0
    theme.kpi_row([(t, f"{r:,}", "registros") for t, r in tbls.itertuples(index=False)] + [("Archivo", f"{size:,.0f} KB", "SQLite")])
    st.write("")
    theme.code_line(f"sqlite3 · {config.DB_PATH}")
    st.write("")
    tab_data, tab_sql = st.tabs([":material/table_view: Tablas", ":material/terminal: Consulta SQL"])
    with tab_data:
        table = st.segmented_control("Tabla", list(tbls["table"]), default="products", key="db_table") or "products"
        c1, c2 = st.columns([1, 2], gap="large")
        with c1:
            st.dataframe(explorer.schema(db, table), hide_index=True, width="stretch")
        with c2:
            data = explorer.preview(db, table, 200)
            if table == "users":
                data = data.drop(columns=["password_hash", "salt"])
            st.dataframe(data, hide_index=True, width="stretch", height=380)
    with tab_sql:
        st.caption("Modo solo lectura: se permiten consultas SELECT.")
        example = st.selectbox("Ejemplos", list(EXAMPLES_SQL))
        sql = st.text_area("Consulta", EXAMPLES_SQL[example], height=130, key=f"sql_{example}")
        if st.button("Ejecutar consulta", type="primary", icon=":material/play_arrow:"):
            result = run_safely(lambda: explorer.run_query(db, sql))
            if result is not None:
                st.dataframe(result.drop(columns=[c for c in ("password_hash", "salt") if c in result.columns]),
                             hide_index=True, width="stretch")


def page_users(db):
    theme.section("Usuarios", "Quién puede entrar al sistema", eyebrow="Seguridad")
    c1, c2 = st.columns([1.3, 1], gap="large")
    with c1:
        df = explorer.preview(db, "users").drop(columns=["password_hash", "salt"])
        st.dataframe(df, hide_index=True, width="stretch", column_config={"username": "Usuario", "full_name": "Nombre",
                                                                         "role": "Rol", "active": "Activo"})
    with c2, st.form("new_user", clear_on_submit=True):
        theme.panel_title("Nuevo usuario")
        username, full_name = st.text_input("Usuario"), st.text_input("Nombre completo")
        password = st.text_input("Contraseña (mínimo 6 caracteres)", type="password")
        role = st.selectbox("Rol", auth.ROLES, format_func=str.capitalize)
        if st.form_submit_button("Crear usuario", type="primary", icon=":material/person_add:"):
            run_safely(lambda: auth.create_user(db, username, full_name, password, role), f"Usuario «{username}» creado")


# ───────────────────────────── Comandos de voz ─────────────────────────────
NAV_VERBS = ("abre", "abrir", "ir a", "ve a", "vamos a", "llevame", "muestra", "mostrar", "entra", "entrar", "pasa a",
             "cambia a", "seccion", "pantalla", "menu")
NAV_ALIASES = {"inicio": "Inicio", "principal": "Inicio", "asistente": "Asistente de voz", "inventario": "Inventario",
               "bodega": "Inventario", "medicamentos": "Inventario", "ventas": "Ventas", "venta": "Ventas",
               "caja": "Ventas", "pedidos": "Pedidos", "apartados": "Pedidos", "clientes": "Clientes", "proveedores": "Proveedores", "panel": "Panel",
               "graficas": "Panel", "pronostico": "Pronóstico", "reportes": "Reportes", "reporte": "Reportes",
               "base de datos": "Base de datos", "usuarios": "Usuarios"}


def voice_target(text: str) -> str | None:
    """Sección a la que se pide ir («abrir inventario», «ir a ventas»), o None si es una consulta."""
    q = assistant.normalize(text)
    words = q.split()
    for alias, title in NAV_ALIASES.items():
        said_alone = q == alias or q in (f"el {alias}", f"la {alias}", f"las {alias}", f"los {alias}")
        if alias in q and (said_alone or any(v in q for v in NAV_VERBS)) and len(words) <= 6:
            return title
    return None


def on_voice() -> None:
    """Se ejecuta antes del script cuando el micrófono reconoce una frase."""
    text = voice.heard_text()
    if not text or not user():
        return
    q = assistant.normalize(text)
    if "cerrar sesion" in q or q in ("salir", "cerrar"):
        for k in ("user", "cart", "chat", "nav", "staff_login"):
            st.session_state.pop(k, None)
        return
    target = voice_target(text)
    if target and target in allowed_pages():
        st.session_state.nav = next(label for label in PAGES if title_of(label) == target)
        st.session_state.flash = f"Abriendo {target}"
    elif target:
        st.session_state.flash = f"Tu usuario no tiene acceso a {target}"
    elif len(q.split()) >= 2:                      # frases sueltas de una palabra se ignoran (ruido)
        st.session_state.pending_voice = text
        st.session_state.nav = next(label for label in PAGES if title_of(label) == "Asistente de voz")


# ───────────────────────────── Navegación ─────────────────────────────
PAGES = {
    ":material/home: Inicio": page_home,
    ":material/mic: Asistente de voz": page_assistant,
    ":material/medication: Inventario": page_inventory,
    ":material/point_of_sale: Ventas": page_sales,
    ":material/receipt_long: Pedidos": page_orders,
    ":material/groups: Clientes": page_customers,
    ":material/local_shipping: Proveedores": page_suppliers,
    ":material/monitoring: Panel": page_dashboard,
    ":material/auto_awesome: Pronóstico": page_forecast,
    ":material/description: Reportes": page_reports,
    ":material/database: Base de datos": page_database,
    ":material/admin_panel_settings: Usuarios": page_users,
}
ADMIN_ONLY = {"Panel", "Pronóstico", "Reportes", "Base de datos", "Usuarios", "Proveedores"}
MODULES = [
    ("mic", "Asistente de voz", "Habla y Penguin Logistics busca existencias, precios, vencimientos y ventas al instante."),
    ("pill", "Inventario", "Catálogo, lotes, fechas de vencimiento y alertas de stock bajo."),
    ("cart", "Ventas", "Punto de venta con despacho por vencimiento y control de recetas."),
    ("doc", "Pedidos", "Pedidos que los clientes apartan desde la tienda, listos para cobrar."),
    ("users", "Clientes", "Pacientes frecuentes e historial de compras."),
    ("truck", "Proveedores", "Laboratorios y distribuidoras."),
    ("chart", "Panel", "Ingresos, utilidad, categorías y horas pico."),
    ("spark", "Pronóstico", "Machine learning que anticipa la demanda y sugiere compras."),
    ("doc", "Reportes", "PDF de gestión listo para compartir."),
]


def title_of(label: str) -> str:
    return label.split(" ", 1)[1]


def allowed_pages() -> set[str]:
    titles = {title_of(label) for label in PAGES}
    return titles if is_admin() else titles - ADMIN_ONLY


def go_to(title: str) -> None:
    st.session_state.nav = next(label for label in PAGES if title_of(label) == title)


@st.cache_data
def local_ip() -> str:
    import socket

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "localhost"


db = get_db()
if not user() and (auto := os.getenv("FARMAVOZ_AUTOLOGIN")):  # solo para capturas automáticas
    row = db.execute("SELECT id, username, full_name, role FROM users WHERE username = ?", (auto,)).fetchone()
    st.session_state.user = dict(row) if row else None
    st.session_state.splash_done = True

if not user():
    if st.session_state.get("staff_login"):
        page_login(db)
    else:
        storefront.render(db)  # lo primero que se ve: la tienda para clientes
    st.stop()

theme.brand(config.APP_NAME, config.TAGLINE)
with st.sidebar:
    voice.voice_mic(lang=config.SPEECH_LANGUAGE, auto=True, on_heard=on_voice)
st.sidebar.markdown('<div class="navlabel">Menú</div>', unsafe_allow_html=True)
labels = [label for label in PAGES if title_of(label) in allowed_pages()]
if (wanted := st.query_params.get("p")) and os.getenv("FARMAVOZ_AUTOLOGIN"):
    st.session_state.nav = next((label for label in labels if title_of(label) == wanted), labels[0])
if st.session_state.get("nav") not in labels:
    st.session_state.nav = labels[0]
choice = st.sidebar.radio("Navegación", labels, label_visibility="collapsed", key="nav")
st.sidebar.divider()
u = user()
theme.side_card(f'<span class="live"></span><b>{theme._esc(u["full_name"])}</b><br>{u["role"].capitalize()} · {config.BUSINESS_NAME}')
st.sidebar.write("")
theme.music_player(config.MUSIC_DIR)
with st.sidebar.expander("Código QR", icon=":material/qr_code_2:"):
    c1, c2 = st.columns(2)
    with c1:
        theme.qr(f"http://{local_ip()}:8501", "Abrir en el celular")
    with c2:
        theme.qr(config.REPO_URL, "Repositorio")
    st.caption("El celular debe estar en la misma red Wi-Fi.")
if st.sidebar.button("Cerrar sesión", icon=":material/logout:", width="stretch"):
    for k in ("user", "cart", "chat", "nav", "staff_login"):
        st.session_state.pop(k, None)
    st.rerun()

if msg := st.session_state.pop("flash", None):
    st.toast(msg, icon=":material/check_circle:")
if st.session_state.pop("celebrate", False):
    st.balloons()
try:
    PAGES[choice](db)
except FarmaVozError as exc:
    st.error(str(exc), icon=":material/error:")
