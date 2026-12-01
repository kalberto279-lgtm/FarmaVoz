"""Tienda para clientes de Penguin Logistics.

Lo que ve quien llega a la farmacia: buscador, micrófono, categorías, accesos por necesidad,
catálogo con precio y disponibilidad, ficha con la ubicación en la tienda y pedido para recoger en caja.
No muestra costos, lotes, ventas ni existencias exactas: eso queda en el panel del personal.
"""
import re
import time
from pathlib import Path

import pandas as pd
import streamlit as st

from app import config
from app.exceptions import FarmaVozError
from app.services import assistant, inventory, store
from ui import theme, voice
from ui.product_art import banner_art, gallery_html, product_svg

PAGE_SIZE = 12
STAFF_WORDS = ("acceso personal", "iniciar sesion", "soy empleado", "modo personal")

CSS = """<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] { display:none !important; }
.block-container { max-width:1280px; padding-top:1rem; }
.st-key-sf_header { position:sticky; top:0; z-index:50; padding:10px 14px; border-radius:20px;
  background:rgba(4,9,20,.86); backdrop-filter:blur(14px); border:1px solid rgba(76,155,255,.18); }
.sf-brand { display:flex; align-items:center; gap:12px; }
.sf-brand .lg { width:46px; height:46px; border-radius:14px; overflow:hidden; box-shadow:0 0 18px rgba(34,118,233,.55); flex:none; }
.sf-brand .lg img { width:100%; height:100%; object-fit:cover; }
.sf-brand b { display:block; font-size:1.25rem; font-weight:800; letter-spacing:-.02em;
  background:linear-gradient(120deg,#7FB8FF,#2276E9); -webkit-background-clip:text; background-clip:text; color:transparent; }
.sf-brand small { color:#8FA6C6; font-size:.74rem; letter-spacing:.12em; text-transform:uppercase; }
.st-key-sf_header input { border-radius:999px !important; }
.st-key-sf_cats [data-testid="stButtonGroup"] { justify-content:center; }
.sf-banner { position:relative; height:300px; border-radius:24px; overflow:hidden; margin:6px 0 4px;
  border:1px solid rgba(76,155,255,.22); background:#030814; }
.sf-banner video { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; opacity:.55; }
.sf-banner .shade { position:absolute; inset:0; background:linear-gradient(90deg,rgba(2,4,9,.95) 0%,rgba(2,4,9,.55) 55%,rgba(2,4,9,.1) 100%); }
.sf-slide { position:absolute; inset:0; padding:44px 52px; display:flex; flex-direction:column; justify-content:center;
  opacity:0; animation:sfslide 15s infinite; }
.sf-slide:nth-child(4) { animation-delay:5s; } .sf-slide:nth-child(5) { animation-delay:10s; }
.sf-slide .tag { align-self:flex-start; padding:5px 14px; border-radius:999px; font-weight:800; font-size:.8rem;
  background:linear-gradient(120deg,#1456DC,#2276E9); color:#fff; box-shadow:0 0 18px rgba(34,118,233,.7); }
.sf-slide h2 { font-size:2.6rem; line-height:1.05; font-weight:800; color:#EAF2FF; margin:14px 0 8px; max-width:620px; }
.sf-slide h2 span { background:linear-gradient(120deg,#7FB8FF,#2276E9); -webkit-background-clip:text; background-clip:text; color:transparent; }
.sf-slide p { color:#B9C8DE; font-size:1.05rem; max-width:560px; margin:0; }
@keyframes sfslide { 0% { opacity:0; transform:translateX(24px) } 4%,30% { opacity:1; transform:none } 34%,100% { opacity:0 } }
.sf-dots { position:absolute; bottom:16px; left:52px; display:flex; gap:8px; }
.sf-dots i { width:28px; height:4px; border-radius:4px; background:rgba(127,184,255,.25); overflow:hidden; position:relative; }
.sf-dots i::after { content:""; position:absolute; inset:0; background:#4C9BFF; transform:scaleX(0); transform-origin:left;
  animation:sfdot 15s infinite; }
.sf-dots i:nth-child(2)::after { animation-delay:5s; } .sf-dots i:nth-child(3)::after { animation-delay:10s; }
@keyframes sfdot { 0% { transform:scaleX(0) } 33% { transform:scaleX(1) } 34%,100% { transform:scaleX(0) } }
.sf-h { text-align:center; font-size:1.9rem; font-weight:800; color:#EAF2FF; margin:26px 0 4px; }
.sf-sub { text-align:center; color:#8FA6C6; margin-bottom:14px; }
.st-key-sf_needs button { min-height:96px; border-radius:18px !important; font-weight:800 !important; font-size:1rem !important;
  background:linear-gradient(150deg,rgba(34,118,233,.22),rgba(5,11,24,.9)) !important; border:1px solid rgba(76,155,255,.28) !important;
  transition:transform .25s, box-shadow .25s; }
.st-key-sf_needs button:hover { transform:translateY(-3px); box-shadow:0 10px 30px rgba(34,118,233,.35); }
.st-key-sf_needs button [data-testid="stIconMaterial"] { font-size:1.8rem !important; color:#7FB8FF; }
.sf-card { padding:16px 16px 6px; border-radius:18px 18px 0 0; min-height:300px;
  background:linear-gradient(170deg,rgba(13,27,52,.9),rgba(5,11,24,.95)); border:1px solid rgba(76,155,255,.18); border-bottom:none; }
.sf-card .img { display:flex; justify-content:center; height:120px; margin:-4px 0 4px; }
.sf-card .img svg { width:128px; height:128px; transition:transform .35s var(--ease, ease); }
[class*="st-key-sf_cardbox_"]:hover .sf-card .img svg { transform:translateY(-6px) rotate(-3deg) scale(1.05); }
.sf-art { position:absolute; right:30px; top:10px; width:440px; height:290px; }
.sf-art .fl { position:absolute; animation:sffloat 6s ease-in-out infinite; filter:drop-shadow(0 12px 22px rgba(0,0,0,.5)); }
@keyframes sffloat { 0%,100% { transform:translateY(0) } 50% { transform:translateY(-12px) } }
.sf-fi { display:flex; gap:16px; align-items:center; }
.sf-fi .pic { flex:none; width:120px; height:120px; border-radius:18px; background:rgba(34,118,233,.08); }
.sf-fi h3 { margin:0; font-size:1.2rem; color:#EAF2FF; }
.sf-fi .sub { color:#8FA6C6; font-size:.82rem; }
.sf-fi .price { font-size:1.6rem; font-weight:800; color:#fff; margin:2px 0; }
.store.mini { margin-top:12px; padding:8px; gap:4px; border-radius:12px; }
.store.mini .ais { height:30px; align-items:center; padding:0; font-size:.68rem; border-radius:6px; }
.sf-where { font-size:.85rem; color:#8FA6C6; margin:6px 0 4px; } .sf-where b { color:#7FB8FF; }
.st-key-sf_tts2 { display:none; }
.sf-crumb { color:#8FA6C6; font-size:.9rem; margin:2px 0 14px; } .sf-crumb b { color:#EAF2FF; }
.sf-gal .g-main { position:relative; display:flex; justify-content:center; align-items:center; height:420px; border-radius:22px;
  background:radial-gradient(circle at 50% 45%,rgba(127,184,255,.16),rgba(5,11,24,.95) 70%); border:1px solid rgba(76,155,255,.18); }
.sf-gal .g-main svg.pa { width:340px; height:340px; filter:drop-shadow(0 24px 30px rgba(0,0,0,.55)); }
.sf-gal .seal { position:absolute; top:18px; left:18px; width:104px; height:104px; animation:sfspin 24s linear infinite; }
@keyframes sfspin { to { transform:rotate(360deg) } }
.sf-gal .g-row { display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin-top:10px; }
.sf-gal .g-tile { position:relative; height:210px; border-radius:18px; overflow:hidden; border:1px solid rgba(76,155,255,.18);
  background:#050B18; padding:12px; }
.sf-gal .promo .rot { position:absolute; right:-36px; top:-10px; transform:rotate(-24deg); opacity:.95; }
.sf-gal .promo .cap { position:absolute; left:12px; bottom:12px; right:12px; color:#fff; font-weight:800; font-size:.92rem; line-height:1.2; }
.sf-gal .promo .cap small { display:block; font-size:.66rem; letter-spacing:.12em; text-transform:uppercase; opacity:.8; }
.sf-gal .ttl { font-size:.72rem; letter-spacing:.12em; text-transform:uppercase; color:#7FB8FF; font-weight:800; margin-bottom:8px; }
.sf-gal .fact { display:flex; gap:8px; align-items:flex-start; margin:5px 0; font-size:.78rem; color:#EAF2FF; line-height:1.2; }
.sf-gal .fact i { width:8px; height:8px; border-radius:50%; margin-top:4px; flex:none; }
.sf-gal .fact small { display:block; color:#8FA6C6; font-size:.64rem; }
.sf-gal .where .store.mini { margin:0; } .sf-gal .where .ais.on { background:var(--c); box-shadow:0 0 16px var(--c); }
.sf-gal .where .loc { margin-top:8px; font-size:.8rem; font-weight:700; color:#EAF2FF; }
.sf-pp .badges { display:flex; flex-wrap:wrap; gap:6px; }
.sf-pp .b { padding:3px 10px; border-radius:6px; font-size:.8rem; font-weight:800; }
.sf-pp .b.new { background:#F7E733; color:#111; } .sf-pp .b.out { background:#E24D8B; color:#fff; }
.sf-pp .b.rx { background:rgba(210,142,5,.22); color:#F7C35B; } .sf-pp .b.save { background:#2276E9; color:#fff; }
.sf-pp h1 { font-size:2.1rem; line-height:1.15; font-weight:800; color:#EAF2FF; margin:12px 0 8px; padding:0; }
.sf-pp .meta { font-size:.85rem; color:#B9C8DE; } .sf-pp .meta i { color:#3B4A63; margin:0 6px; font-style:normal; }
.sf-pp .pbox { margin:18px 0 12px; padding:20px; border-radius:14px; border:1px solid rgba(76,155,255,.28);
  background:rgba(5,11,24,.7); text-align:center; }
.sf-pp .pbox small { color:#8FA6C6; margin-right:10px; } .sf-pp .pbox b { font-size:2.3rem; color:#fff; }
.sf-pp .pick { display:flex; gap:10px; align-items:center; font-weight:700; color:#5BE37A; margin-bottom:6px; }
.sf-pp .pick span svg { width:22px; height:22px; }
[data-testid="stExpander"] summary p { font-weight:800; letter-spacing:.04em; }
@media (max-width:760px) { .sf-gal .g-row { grid-template-columns:1fr } .sf-gal .g-main { height:320px } .sf-pp h1 { font-size:1.6rem } }
@media (prefers-reduced-motion: reduce) { .sf-gal .seal { animation:none } }
.sf-card .cat { font-size:.7rem; letter-spacing:.1em; text-transform:uppercase; color:#7FB8FF; font-weight:700; }
.sf-card h4 { margin:6px 0 2px; font-size:1.02rem; color:#EAF2FF; line-height:1.25; }
.sf-card .sub { color:#8FA6C6; font-size:.8rem; min-height:34px; }
.sf-card .price { font-size:1.55rem; font-weight:800; color:#fff; margin-top:6px; }
.sf-pill { display:inline-block; padding:2px 10px; border-radius:999px; font-size:.72rem; font-weight:700; margin:4px 4px 0 0; }
.sf-pill.ok { background:rgba(10,172,35,.16); color:#5BE37A; } .sf-pill.no { background:rgba(226,77,139,.16); color:#FF8DB8; }
.sf-pill.rx { background:rgba(210,142,5,.18); color:#F7C35B; }
[class*="st-key-sf_cardbox_"] { gap:0 !important; }
[class*="st-key-sf_cardbox_"] [data-testid="stHorizontalBlock"] { padding:8px 12px 12px; border-radius:0 0 18px 18px;
  background:rgba(5,11,24,.95); border:1px solid rgba(76,155,255,.18); border-top:none; }
.sf-ticket { margin:12px 0; padding:22px 26px; border-radius:22px; text-align:center;
  background:linear-gradient(120deg,#1456DC,#2276E9); box-shadow:0 0 40px rgba(34,118,233,.55); color:#fff; }
.sf-ticket b { display:block; font-size:3rem; letter-spacing:.06em; }
.store { display:grid; grid-template-columns:repeat(9,1fr); gap:6px; padding:14px; border-radius:18px;
  background:#050B18; border:1px solid rgba(76,155,255,.2); }
.store .ais { height:80px; border-radius:8px; background:rgba(143,166,198,.10); display:flex; align-items:flex-end;
  justify-content:center; font-size:.7rem; font-weight:700; color:#8FA6C6; padding-bottom:6px; }
.store .ais.on { background:linear-gradient(180deg,#2276E9,#1456DC); color:#fff; box-shadow:0 0 22px rgba(34,118,233,.9); }
.store .door { grid-column:1 / -1; text-align:center; font-size:.72rem; color:#8FA6C6; letter-spacing:.14em; }
.st-key-sf_fab { position:fixed; right:22px; bottom:22px; width:280px; z-index:999; padding:10px; border-radius:20px;
  background:rgba(4,9,20,.92); border:1px solid rgba(76,155,255,.35); box-shadow:0 12px 40px rgba(0,0,0,.6),0 0 24px rgba(34,118,233,.35); }
.sf-foot { margin-top:40px; padding:22px; border-radius:20px; border:1px solid rgba(76,155,255,.14); color:#8FA6C6; font-size:.88rem; }
.sf-foot b { color:#EAF2FF; }
@media (max-width:1100px) { .sf-art { display:none } }
@media (max-width:760px) { .sf-slide { padding:26px } .sf-slide h2 { font-size:1.7rem } .sf-banner { height:250px }
  .st-key-sf_fab { width:auto; left:16px; right:16px; bottom:12px } .sf-dots { left:26px } }
@media (prefers-reduced-motion: reduce) { .sf-art .fl { animation:none } .sf-slide { animation:none } .sf-slide:nth-child(3) { opacity:1 }
  .sf-dots i::after { animation:none } }
</style>"""

SLIDES = [
    ("Asistente de voz", 'Pregunta en voz alta, <span>sin escribir</span>',
     "Di el nombre del medicamento o lo que sientes y te mostramos precio, cómo tomarlo y en qué pasillo está."),
    ("Aparta en línea", 'Arma tu pedido y <span>recógelo en caja</span>',
     "Agrega tus medicamentos, recibe tu número de turno y pasa directo a pagar."),
    ("Ahorra", 'Compara con sus <span>equivalentes</span>',
     "Cada ficha muestra otras marcas con el mismo principio activo para que elijas la que más te conviene."),
]


EXPANDING_IMG = Path(__file__).resolve().parent / "static" / "actualizando.jpg"


def money(v: float) -> str:
    return f"{config.CURRENCY}{v:,.2f}"


def cart() -> dict:
    return st.session_state.setdefault("sf_cart", {})


# ── Callbacks ─────────────────────────────────────────────────────────────
def open_ficha(pid: int) -> None:
    """Abre la página del producto (y vuelve arriba de la página)."""
    st.session_state.sf_pid = int(pid)
    st.session_state.sf_scroll = True


def close_product() -> None:
    st.session_state.pop("sf_pid", None)


def make_on_search(db):
    def on_search() -> None:
        """Búsqueda escrita: el asistente también resume lo encontrado en el globo (sin leerlo en voz alta)."""
        close_product()
        st.session_state.pop("sf_pick", None)
        st.session_state.sf_limit = PAGE_SIZE
        if text :=(st.session_state.get("sf_q") or "").strip():
            st.session_state.sf_note = store.describe(store.search(db, text), text)
    return on_search


def add_to_cart(pid: int, qty: int = 1) -> None:
    c = cart()
    c[int(pid)] = c.get(int(pid), 0) + int(qty)
    st.session_state.sf_flash = "Agregado a tu pedido"
    st.session_state.pop("sf_pick", None)


def remove_from_cart(pid: int) -> None:
    cart().pop(int(pid), None)


def pick_need(query: str) -> None:
    close_product()
    st.session_state.sf_q = query
    st.session_state.sf_cat = "Todas"
    st.session_state.sf_limit = PAGE_SIZE


def more() -> None:
    st.session_state.sf_limit = st.session_state.get("sf_limit", PAGE_SIZE) + PAGE_SIZE


def go_staff() -> None:
    st.session_state.staff_login = True


def voice_add(db, qty: int, query: str, context: str = "") -> None:
    """Agrega por voz si quedó claro qué medicamento es; si no, muestra imágenes de opciones para elegir."""
    st.session_state.sf_cat = "Todas"
    st.session_state.sf_limit = PAGE_SIZE
    kind, pid = store.resolve_add(db, query, context)
    if kind == "pick" and context and query:   # sigue sin quedar claro: muestra las opciones de las dos cosas
        query = f"{context} {query}" if not store.search(db, f"{context} {query}").empty else context
    if kind == "added":
        add_to_cart(pid, qty)
        p = inventory.get_product(db, pid)
        total = sum(inventory.get_product(db, i)["price"] * n for i, n in cart().items())
        rx = " Recuerda llevar tu receta." if p["requires_prescription"] else ""
        st.session_state.sf_say = (f"Listo, agregué {qty} de {store._short(p['name'])} a tu pedido. "
                                   f"Tu total va en ${total:.2f}.{rx}")
        st.session_state.sf_q = query
        return
    has = query and not store.search(db, query).query("available").empty
    st.session_state.sf_q = query if has else ""
    st.session_state.sf_pick = st.session_state.sf_q
    st.session_state.sf_say = (f"Tengo varias opciones de «{query}». ¿Cuál quieres agregar? Te las muestro en pantalla."
                               if has else "No entendí qué quieres agregar. Te muestro algunos medicamentos "
                               "que tenemos para que elijas.")
    st.session_state.sf_scroll = True


def make_on_heard(db):
    def on_heard() -> None:
        """Frase reconocida por el micrófono de la tienda."""
        text = voice.heard_text("sf_mic")
        if not text:
            return
        q = assistant.normalize(text)
        if any(w in q for w in STAFF_WORDS):
            go_staff()
            return
        close_product()
        st.session_state.pop("sf_show_cart", None)        # otra petición: se cierra el pedido abierto por voz
        context = st.session_state.pop("sf_pick", None)   # le estábamos preguntando «¿Cuál quieres agregar?»
        parsed = store.parse_add(text)                   # «agrega dos loratadina 10 mg»
        if parsed is None and context is not None:       # respuesta a esa pregunta: «la de 10 miligramos»
            parsed = store.parse_add("agrega " + text)
        if parsed:
            voice_add(db, *parsed, context=context or "")
            return
        # Preguntas sobre la farmacia o un medicamento, o pedidos de ir a una sección.
        if reply := store.customer_answer(db, text):
            go = reply.get("go")
            if go == "product":
                open_ficha(reply["pid"])
            elif go == "home":
                st.session_state.sf_q = ""
                st.session_state.sf_cat = "Todas"
                st.session_state.sf_scroll = True
            elif go == "cat":
                st.session_state.sf_q = ""
                st.session_state.sf_cat = reply["cat"]
                st.session_state.sf_limit = PAGE_SIZE
            elif go == "cart":
                st.session_state.sf_show_cart = True
                st.session_state.sf_scroll = True
            st.session_state.sf_say = reply["say"]
            return
        # La voz solo busca: muestra las opciones y la persona elige cuál quiere (no se selecciona nada sola).
        st.session_state.sf_q = text
        st.session_state.sf_cat = "Todas"
        st.session_state.sf_limit = PAGE_SIZE
        st.session_state.sf_say = store.describe(store.search(db, text), text)
    return on_heard


# ── Piezas de la página ───────────────────────────────────────────────────
def header(db) -> None:
    with st.container(key="sf_header"):
        c_brand, c_search, c_branch, c_cart, c_staff = st.columns([2.3, 4.2, 1.25, 1.35, 1.05],
                                                                   vertical_alignment="center")
        c_brand.markdown(f'<div class="sf-brand"><div class="lg">{theme.logo_html()}</div><div>'
                         f'<b>{theme._esc(config.APP_NAME)}</b><small>Farmacia</small></div></div>',
                         unsafe_allow_html=True)
        c_search.text_input("Buscar", key="sf_q", label_visibility="collapsed", on_change=make_on_search(db), icon=":material/search:",
                            placeholder="Busca un medicamento, principio activo o síntoma")
        with c_branch.popover("Sucursal", icon=":material/storefront:", width="stretch"):
            st.markdown("**Penguin Logistics · Sucursal central**  \nLunes a sábado 7:00 a. m. – 9:00 p. m.  \n"
                        "Domingo 8:00 a. m. – 6:00 p. m.")
            st.info("Logistic Finway aún está trabajando con los pingüinos para expandirlos más.",
                    icon=":material/construction:")
            if EXPANDING_IMG.exists():   # imagen solo local (arte de terceros, no se publica)
                st.image(str(EXPANDING_IMG), width=220)
        n = sum(cart().values())
        with c_cart.popover(f"Mi pedido ({n})", icon=":material/shopping_cart:", width="stretch"):
            cart_panel(db)
        c_staff.button("Personal", icon=":material/badge:", on_click=go_staff, width="stretch",
                       help="Acceso para cajeros y administradores")


def cart_panel(db, suffix: str = "") -> None:
    c = cart()
    if not c:
        st.caption("Tu pedido está vacío. Toca «Agregar» en el medicamento que elijas.")
        return
    total, needs_rx = 0.0, False
    for pid, qty in list(c.items()):
        p = inventory.get_product(db, pid)
        total += p["price"] * qty
        needs_rx |= bool(p["requires_prescription"])
        a, b = st.columns([5, 1], vertical_alignment="center")
        a.markdown(f"**{qty} × {theme._esc(p['name'])}**  \n{money(p['price'] * qty)}")
        b.button("", icon=":material/delete:", key=f"sf_rm_{pid}{suffix}", on_click=remove_from_cart, args=(pid,),
                 help="Quitar")
    st.markdown(f"### Total {money(total)}")
    if needs_rx:
        st.warning("Tu pedido incluye medicamentos con receta: preséntala en caja.", icon=":material/description:")
    with st.form(f"sf_checkout{suffix}", border=False):
        name = st.text_input("Tu nombre", placeholder="Ana López", key=f"sf_name{suffix}")
        phone = st.text_input("Teléfono (opcional)", placeholder="7777-8888", key=f"sf_phone{suffix}")
        if st.form_submit_button("Apartar y recoger en caja", type="primary", icon=":material/check:", width="stretch"):
            try:
                st.session_state.sf_ticket = (store.create_order(db, c, name, phone), needs_rx)
                st.session_state.sf_cart = {}
                st.session_state.pop("sf_show_cart", None)
                st.rerun()
            except FarmaVozError as exc:
                st.error(str(exc), icon=":material/error:")


def banner() -> None:
    video = ('<video src="app/static/hero.mp4" autoplay muted loop playsinline></video>'
             if theme.HERO_VIDEO.exists() else "")
    slides = "".join(f'<div class="sf-slide"><span class="tag">{tag}</span><h2>{title}</h2><p>{text}</p></div>'
                     for tag, title, text in SLIDES)
    st.markdown(f'<div class="sf-banner">{video}<div class="shade"></div>{banner_art()}{slides}'
                f'<div class="sf-dots"><i></i><i></i><i></i></div></div>', unsafe_allow_html=True)


def needs() -> None:
    st.markdown('<div class="sf-h">¿Cuál es tu necesidad?</div>'
                '<div class="sf-sub">Toca una opción o dila en voz alta</div>', unsafe_allow_html=True)
    with st.container(key="sf_needs"):
        for start in (0, 4):
            cols = st.columns(4)
            for col, (title, ico, query) in zip(cols, store.NEEDS[start:start + 4]):
                col.button(title, icon=f":material/{ico}:", key=f"sf_need_{title}", width="stretch",
                           on_click=pick_need, args=(query,))


def product_card(row) -> None:
    status = ('<span class="sf-pill ok">Disponible</span>' if row.available
              else '<span class="sf-pill no">Agotado</span>')
    rx = '<span class="sf-pill rx">Requiere receta</span>' if row.requires_prescription else ""
    with st.container(key=f"sf_cardbox_{row.id}"):
        st.markdown(f'<div class="sf-card"><div class="img">{product_svg(row.name, row.presentation, row.category, 128)}</div>'
                    f'<div class="cat">{theme._esc(row.category)}</div>'
                    f'<h4>{theme._esc(row.name)}</h4><div class="sub">{theme._esc(row.active_ingredient)} · '
                    f'{theme._esc(row.presentation)}</div><div class="price">{money(row.price)}</div>{status}{rx}</div>',
                    unsafe_allow_html=True)
        a, b = st.columns(2)
        a.button("Ver", icon=":material/visibility:", key=f"sf_see_{row.id}", width="stretch",
                 on_click=open_ficha, args=(row.id,))
        b.button("Agregar", icon=":material/add_shopping_cart:", key=f"sf_add_{row.id}", width="stretch",
                 type="primary", disabled=not row.available, on_click=add_to_cart, args=(row.id,))


def results(db) -> None:
    q = (st.session_state.get("sf_q") or "").strip()
    cat = st.session_state.get("sf_cat") or "Todas"
    df = store.search(db, q, None if cat == "Todas" else cat)
    if st.session_state.get("sf_pick") == q:   # se pidió agregar por voz y no quedó claro cuál
        df = store.options(df if q else df[df["id"] <= 36])
        title, sub = "¿Cuál quieres agregar?", "Toca «Agregar» en la que quieras o dilo de nuevo con su nombre"
    elif q or cat != "Todas":
        title = f"Resultados para «{q}»" if q else cat
        sub = f"{len(df)} medicamento(s)" + (f" en {cat}" if q and cat != "Todas" else "")
    else:
        df = df[df["id"] <= 36]  # los de siempre: el catálogo base más vendido
        title, sub = "Lo más buscado", "Precios vigentes en tienda"
    st.markdown(f'<div class="sf-h">{theme._esc(title)}</div><div class="sf-sub">{theme._esc(sub)}</div>',
                unsafe_allow_html=True)
    if df.empty:
        theme.empty_state("No encontramos ese medicamento",
                          "Prueba con otro nombre, el principio activo o lo que sientes («algo para la tos»).")
        return
    limit = st.session_state.setdefault("sf_limit", PAGE_SIZE)
    page = df.head(limit)
    for start in range(0, len(page), 4):
        cols = st.columns(4)
        for col, row in zip(cols, page.iloc[start:start + 4].itertuples()):
            with col:
                product_card(row)
    if len(df) > limit:
        _, mid, _ = st.columns([2, 1, 2])
        mid.button(f"Ver más ({len(df) - limit})", icon=":material/expand_more:", on_click=more, width="stretch")


STRENGTH = re.compile(r"\d+(?:[.,]\d+)?\s?(?:mg|mcg|g|ml|UI|%)", re.I)


def scroll_top() -> None:
    """Sube al inicio de la página al abrir un producto (el iframe toca la ventana principal)."""
    with st.container(key="sf_tts2", height=1, border=False):
        st.iframe("<script>try{const d=parent.document;(d.querySelector('[data-testid=\"stMain\"]')||d.scrollingElement)"
                  ".scrollTo({top:0,behavior:'smooth'});parent.scrollTo(0,0)}catch(e){}</script>", height=1)


def product_page(db, pid: int) -> None:
    """Página del medicamento: galería a la izquierda; precio, compra y secciones a la derecha."""
    p = inventory.get_product(db, pid)
    info = inventory.drug_info(db, p["active_ingredient"]) or {}
    aisle = int(p["location"].split()[1]) if p["location"].startswith("Pasillo") else 0
    available = p["stock"] > 0
    eq = inventory.equivalents(db, pid)
    cheaper = eq[(eq["price"] < p["price"]) & (eq["stock"] > 0)] if len(eq) else eq
    st.button("Volver a la tienda", icon=":material/arrow_back:", on_click=close_product, key="sf_back")
    st.markdown(f'<div class="sf-crumb">Inicio / {theme._esc(p["category"])} / <b>{theme._esc(p["name"])}</b></div>',
                unsafe_allow_html=True)
    left, right = st.columns([1.05, 1], gap="large")
    with left:
        st.markdown(gallery_html(p["name"], p["presentation"], p["category"], p["indication"], p["active_ingredient"],
                                 aisle, p["location"], bool(p["requires_prescription"])), unsafe_allow_html=True)
    with right:
        badges = ['<span class="b new">Disponible</span>' if available else '<span class="b out">Agotado</span>']
        if p["requires_prescription"]:
            badges.append('<span class="b rx">Requiere receta</span>')
        if len(cheaper):
            badges.append(f'<span class="b save">Equivalente desde {money(cheaper["price"].min())}</span>')
        lab = p["supplier"] or "—"
        st.markdown(f'<div class="sf-pp"><div class="badges">{"".join(badges)}</div>'
                    f'<h1>{theme._esc(p["name"])}</h1>'
                    f'<div class="meta">Categoría: <u>{theme._esc(p["category"])}</u> <i>|</i> Principio activo: '
                    f'<u>{theme._esc(p["active_ingredient"])}</u> <i>|</i> Laboratorio: <u>{theme._esc(lab)}</u></div>'
                    f'<div class="pbox"><small>Precio</small><b>{money(p["price"])}</b></div>'
                    f'<div class="pick"><span>{theme.icon("box", "#5BE37A")}</span>Recógelo en tienda · '
                    f'{theme._esc(p["location"] or "pregunta en caja")}</div></div>', unsafe_allow_html=True)
        a, b = st.columns([1, 2], vertical_alignment="bottom")
        a.number_input("Cantidad", 1, max(1, int(p["stock"])), 1, disabled=not available, key=f"sf_qty_{pid}")
        b.button("Agregar", type="primary", icon=":material/add_shopping_cart:", width="stretch", disabled=not available,
                 key=f"sf_buy_{pid}", on_click=lambda: add_to_cart(pid, st.session_state[f"sf_qty_{pid}"]))
        strength = STRENGTH.search(p["name"] + " " + p["presentation"])
        with st.expander("FÓRMULA", expanded=True):
            st.table(pd.DataFrame({"Nombre ingrediente": [p["active_ingredient"]],
                                   "Cantidad": [strength.group(0) if strength else "Ver empaque"]}), hide_index=True)
        with st.expander("BENEFICIOS", expanded=True):
            st.write(f"{p['indication']}. {info.get('medical_use', '')}".strip())
        with st.expander("FORMAS DE USO", expanded=True):
            st.write(info.get("how_to_take", "Consulta al farmacéutico."))
        with st.expander("EFECTOS POSIBLES"):
            st.write(info.get("side_effects", "—"))
        with st.expander("RECOMENDACIONES"):
            st.write(info.get("recommendations", "—"))
        with st.expander("DESCRIPCIÓN"):
            st.write(f"{p['name']} · {p['presentation']}. Categoría {p['category'].lower()}. "
                     f"Lo encuentras en {p['location'] or 'caja'}.")
        st.caption(assistant.DISCLAIMER)
    if len(eq):
        st.markdown('<div class="sf-h">Equivalentes y alternativas</div>'
                    '<div class="sf-sub">Mismo principio activo u opciones de la misma categoría</div>',
                    unsafe_allow_html=True)
        catalog = store.public_catalog(db).set_index("id")
        ids = [i for i in ids_for_codes(db, list(eq["code"])) if i in catalog.index][:4]
        cols = st.columns(4)
        for col, row in zip(cols, catalog.loc[ids].reset_index().itertuples()):
            with col:
                product_card(row)


def ids_for_codes(db, codes: list[str]) -> list[int]:
    if not codes:
        return []
    order = {c: n for n, c in enumerate(codes)}
    rows = db.execute(f"SELECT id, code FROM products WHERE code IN ({','.join('?' * len(codes))})", codes).fetchall()
    return [r["id"] for r in sorted(rows, key=lambda r: order[r["code"]])]


def footer() -> None:
    st.markdown('<div class="sf-foot"><b>Penguin Logistics</b> · Sucursal central · Lunes a sábado 7:00 a. m. – 9:00 p. m. '
                '· Domingo 8:00 a. m. – 6:00 p. m.<br>La información de esta página es orientativa: '
                'consulta al farmacéutico o a tu médico antes de tomar cualquier medicamento.</div>',
                unsafe_allow_html=True)


GREETING = "Pregunta lo que necesitas, sin necesidad de escribir."


def greet() -> None:
    st.session_state.sf_greet = True


def hint_css() -> str:
    """Notificación pequeña sobre el micrófono, con el mismo pingüino del globo."""
    uri = theme._asset_uri("penguin")
    face = (f'background:#fff url("{uri}") 50% 40% / 155% no-repeat;' if uri else "background:#1456DC;")
    return f"""<style>
.st-key-sf_hint button {{ width:100%; justify-content:flex-start; min-height:0; padding:6px 10px 6px 50px; position:relative;
  border-radius:14px; background:#000; border:1px solid rgba(76,155,255,.45); color:#EAF2FF; font-size:.8rem; text-align:left;
  animation:sfhint .5s ease 2.2s both, sfnudge 6s ease-in-out 3s infinite; }}
.st-key-sf_hint button::before {{ content:""; position:absolute; left:8px; top:50%; width:34px; height:34px; margin-top:-17px;
  border-radius:50%; border:2px solid #4a4a4a; box-shadow:0 0 0 2px #111; {face} }}
.st-key-sf_hint button p {{ font-size:.8rem; font-weight:600; }}
@keyframes sfhint {{ from {{ opacity:0; transform:translateY(8px) }} to {{ opacity:1; transform:none }} }}
@keyframes sfnudge {{ 0%,90%,100% {{ transform:none }} 93% {{ transform:translateY(-3px) }} 96% {{ transform:translateY(1px) }} }}
</style>"""


GATE_CSS = """<style>
.sf-gate { position:fixed; inset:0; z-index:999990; display:grid; place-items:center; pointer-events:none;
  background:radial-gradient(circle at 50% 42%,#0A1E4A 0%,#000 70%); }
.sf-gate .in { text-align:center; padding:0 16px; margin-top:-90px; }
.sf-gate .gif { width:min(460px, 86vw); border-radius:18px; display:block; margin:0 auto 18px;
  box-shadow:0 0 70px rgba(34,118,233,.55); border:1px solid rgba(76,155,255,.45); }
.sf-gate .lg { width:120px; height:120px; margin:0 auto 18px; border-radius:30px; overflow:hidden; }
.sf-gate .lg img { width:100%; height:100%; object-fit:cover; }
.sf-gate .tt { color:#fff; font-weight:800; font-size:clamp(1.3rem, 3vw, 1.8rem); text-transform:uppercase; letter-spacing:.06em; }
.sf-gate .st { color:#9CC7FF; margin-top:6px; font-size:1rem; }
.sf-gate .dots::after { content:""; animation:fvdots 1.2s steps(4) infinite; }
@keyframes fvdots { 0% { content:"" } 25% { content:"." } 50% { content:".." } 75% { content:"..." } }
.st-key-sf_gate_btn { position:fixed; left:50%; bottom:max(9vh, 40px); transform:translateX(-50%); z-index:999995;
  width:min(320px, 80vw); animation:sfgatein .6s ease 2.5s both; }
.st-key-sf_gate_btn button { width:100%; min-height:58px; border-radius:18px; font-size:1.2rem; font-weight:800;
  background:linear-gradient(180deg,#2C7BFF,#1456DC); color:#fff; border:0; box-shadow:0 8px 0 #0A2F80, 0 0 40px rgba(34,118,233,.6); }
.st-key-sf_gate_btn button p { font-size:1.2rem; font-weight:800; }
@keyframes sfgatein { from { opacity:0; transform:translate(-50%, 16px) } to { opacity:1; transform:translateX(-50%) } }
@media (prefers-reduced-motion: reduce) {
  .st-key-sf_gate_btn { animation:sfgatein .6s ease 2.5s both !important; }
  .sf-gate .dots::after { animation:fvdots 1.2s steps(4) infinite !important; }
}
[data-testid="stSidebar"], [data-testid="stHeader"] { display:none !important; }
</style>"""


INTRO_SONG = Path(__file__).resolve().parent / "static" / "intro.mp3"   # solo local (música de terceros)

# El reproductor se instala en la página principal (no dentro del iframe, que Streamlit borra al recargar) para que
# la música siga sonando en bucle mientras la pantalla de entrada espera. Web Audio repite sin hueco entre vueltas.
# Si el navegador bloquea el sonido hasta que la persona toque algo, arranca con el primer toque en la pantalla.
_INTRO_JS = r"""
if (!window.__plIntro) {
  const C = window.AudioContext || window.webkitAudioContext;
  const s = { ctx: null, gain: null, src: null, buf: null, on: true };
  const start = () => {
    if (!s.on || !s.buf || s.src) return;
    if (s.ctx.state === "suspended") s.ctx.resume();
    s.src = s.ctx.createBufferSource(); s.src.buffer = s.buf; s.src.loop = true;
    s.src.connect(s.gain); s.src.start(0);
  };
  const hint = document.createElement("div");
  hint.textContent = "♪ Toca la pantalla para activar la música";
  hint.style.cssText = "position:fixed;left:50%;top:22px;transform:translateX(-50%);z-index:1000001;padding:8px 16px;"
    + "border-radius:999px;background:rgba(0,0,0,.75);border:1px solid rgba(76,155,255,.5);color:#9CC7FF;"
    + "font:600 14px system-ui,sans-serif;pointer-events:none;display:none";
  document.body.appendChild(hint);
  const wake = () => {
    if (s.ctx && s.ctx.state === "suspended") s.ctx.resume();
    hint.style.display = "none"; start();
  };
  const check = setInterval(() => {
    const blocked = s.on && s.ctx && s.ctx.state !== "running";
    hint.style.display = blocked ? "block" : "none";
    if (!s.on) clearInterval(check);
  }, 1000);
  ["pointerdown", "keydown", "touchstart"].forEach(e => document.addEventListener(e, wake, true));
  if (C) {
    s.ctx = new C(); s.gain = s.ctx.createGain(); s.gain.gain.value = 1.0; s.gain.connect(s.ctx.destination);
    fetch("app/static/intro.mp3").then(r => r.arrayBuffer())
      .then(d => new Promise((ok, bad) => s.ctx.decodeAudioData(d, ok, bad))).then(b => { s.buf = b; start(); })
      .catch(() => {});
  }
  s.stop = () => {
    s.on = false;
    hint.remove();
    ["pointerdown", "keydown", "touchstart"].forEach(e => document.removeEventListener(e, wake, true));
    if (s.src && s.ctx) {
      const t = s.ctx.currentTime;
      s.gain.gain.setValueAtTime(s.gain.gain.value, t); s.gain.gain.linearRampToValueAtTime(0, t + 0.8);
      s.src.stop(t + 0.85); s.src = null;
    }
  };
  window.__plIntro = s;
}
"""


def _run_in_page(js: str, key: str) -> None:
    """Ejecuta `js` en la página principal desde un iframe invisible (mismo origen)."""
    code = js.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")
    with st.container(key=key, height=1, border=False):
        st.iframe(f"<script>try{{const d=parent.document,e=d.createElement('script');e.textContent=`{code}`;"
                  f"d.head.appendChild(e);}}catch(x){{}}</script>", height=1)


def enter() -> None:
    """Botón «Ingresar»: entra a la tienda y el pingüino saluda (ya con un toque, así el navegador deja hablar)."""
    st.session_state.sf_entered = True
    st.session_state.splash_done = True
    st.session_state.sf_greet = True
    st.session_state.sf_stop_intro = True


def entry_gate() -> None:
    """Pantalla de carga con los pingüinos caminando: se queda así hasta que alguien toca «Ingresar»."""
    art = ('<img class="gif" src="app/static/cargando.gif" alt="Pingüinos caminando">' if theme.LOADING_GIF.exists()
           else f'<div class="lg">{theme.logo_html()}</div>')
    st.markdown(f'{GATE_CSS}<div class="sf-gate"><div class="in">{art}<div class="tt">{theme._esc(config.APP_NAME)}</div>'
                f'<div class="st"><span class="dots">Cargando</span></div></div></div>', unsafe_allow_html=True)
    with st.container(key="sf_gate_btn"):
        st.button("Ingresar", icon=":material/login:", key="sf_enter", on_click=enter, width="stretch")
    if INTRO_SONG.exists():   # música de la pantalla de carga, en bucle
        _run_in_page(_INTRO_JS, "sf_intro_music")


def render(db) -> None:
    """Página completa de la tienda."""
    if not st.session_state.get("sf_entered") and not st.query_params.get("nosplash"):
        entry_gate()
        return
    first = False   # la pantalla de entrada ya hizo de inicio; el saludo llega con sf_greet
    st.session_state.splash_done = True
    if st.session_state.pop("sf_stop_intro", False):   # al entrar, la música de la pantalla de carga se apaga suave
        _run_in_page("if (window.__plIntro) window.__plIntro.stop();", "sf_intro_stop")
    st.markdown(CSS + hint_css(), unsafe_allow_html=True)
    with st.container(key="sf_fab"):
        with st.container(key="sf_hint"):
            st.button("Pregúntame lo que quieras de la farmacia con tu voz", key="sf_hint_btn", on_click=greet,
                      help="Toca para que el asistente te explique cómo preguntarle")
        voice.voice_mic(key="sf_mic", lang=config.SPEECH_LANGUAGE, auto=True, on_heard=make_on_heard(db))
    if first or st.session_state.pop("sf_greet", False):
        # Saludo del pingüino al entrar (tras la animación de inicio) o al tocar la notificación.
        wait = 2.2 if first else 0
        theme.speech_bubble(GREETING, config.APP_NAME, delay=wait)
        with st.container(key="sf_tts_hi", height=1, border=False):
            voice.speak(GREETING, f"hi{time.time_ns()}", "Escuchar", delay_ms=int(wait * 1000))
    header(db)
    cats = ["Todas", *sorted(inventory.list_products(db)["category"].unique())]
    with st.container(key="sf_cats"):
        st.session_state.setdefault("sf_cat", "Todas")
        st.pills("Categorías", cats, key="sf_cat", label_visibility="collapsed", on_change=close_product)
    if msg := st.session_state.pop("sf_flash", None):
        st.toast(msg, icon=":material/shopping_cart:")
    if note := st.session_state.pop("sf_note", None):
        theme.speech_bubble(note, config.APP_NAME)
    if say := st.session_state.pop("sf_say", None):
        theme.speech_bubble(say, config.APP_NAME)                  # el personaje lo «dice» en la esquina
        with st.container(key="sf_tts", height=1, border=False):  # y se lee en voz alta sin ocupar espacio
            voice.speak(say, say, "Escuchar")
    if ticket := st.session_state.get("sf_ticket"):
        code, rx = ticket
        st.markdown(f'<div class="sf-ticket">Tu número de turno<b>{code}</b>Preséntalo en caja para pagar y recoger tu '
                    f'pedido.{" Lleva tu receta médica." if rx else ""}</div>', unsafe_allow_html=True)
        st.button("Listo", icon=":material/done:", on_click=lambda: st.session_state.pop("sf_ticket", None))
    if st.session_state.get("sf_show_cart"):   # «muéstrame mi pedido» por voz: el pedido abierto arriba
        with st.container(border=True, key="sf_cart_inline"):
            a, b = st.columns([6, 1], vertical_alignment="center")
            a.markdown("#### Tu pedido")
            b.button("Cerrar", icon=":material/close:", key="sf_cart_close",
                     on_click=lambda: st.session_state.pop("sf_show_cart", None))
            cart_panel(db, "_voz")
    if st.session_state.pop("sf_scroll", False):
        scroll_top()
    if pid := st.session_state.get("sf_pid"):
        product_page(db, pid)
    else:
        if (not (st.session_state.get("sf_q") or "").strip() and (st.session_state.get("sf_cat") or "Todas") == "Todas"
                and "sf_pick" not in st.session_state):
            banner()
            needs()
        results(db)
    footer()
