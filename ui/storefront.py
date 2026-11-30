"""Tienda para clientes de Penguin Logistics.

Lo que ve quien llega a la farmacia: buscador, micrófono, categorías, accesos por necesidad,
catálogo con precio y disponibilidad, ficha con la ubicación en la tienda y pedido para recoger en caja.
No muestra costos, lotes, ventas ni existencias exactas: eso queda en el panel del personal.
"""
import streamlit as st

from app import config
from app.exceptions import FarmaVozError
from app.services import assistant, inventory, store
from ui import theme, voice
from ui.product_art import banner_art, product_svg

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


def money(v: float) -> str:
    return f"{config.CURRENCY}{v:,.2f}"


def cart() -> dict:
    return st.session_state.setdefault("sf_cart", {})


# ── Callbacks ─────────────────────────────────────────────────────────────
def open_ficha(pid: int) -> None:
    st.session_state.sf_open = int(pid)


def add_to_cart(pid: int, qty: int = 1) -> None:
    c = cart()
    c[int(pid)] = c.get(int(pid), 0) + int(qty)
    st.session_state.sf_flash = "Agregado a tu pedido"


def remove_from_cart(pid: int) -> None:
    cart().pop(int(pid), None)


def pick_need(query: str) -> None:
    st.session_state.sf_q = query
    st.session_state.sf_cat = "Todas"
    st.session_state.sf_limit = PAGE_SIZE


def more() -> None:
    st.session_state.sf_limit = st.session_state.get("sf_limit", PAGE_SIZE) + PAGE_SIZE


def go_staff() -> None:
    st.session_state.staff_login = True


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
        # La voz solo busca: muestra las opciones y la persona elige cuál quiere (no se selecciona nada sola).
        st.session_state.sf_q = text
        st.session_state.sf_cat = "Todas"
        st.session_state.sf_limit = PAGE_SIZE
        n = len(store.search(db, text))
        st.session_state.sf_say = (f"Encontré {n} opciones. Toca «Ver» en la que te interese." if n > 1 else
                                   "Encontré una opción. Toca «Ver» para conocerla." if n == 1 else
                                   "No encontré ese medicamento. Prueba con otro nombre.")
    return on_heard


# ── Piezas de la página ───────────────────────────────────────────────────
def header(db) -> None:
    with st.container(key="sf_header"):
        c_brand, c_search, c_branch, c_cart, c_staff = st.columns([2.3, 4.2, 1.25, 1.35, 1.05],
                                                                   vertical_alignment="center")
        c_brand.markdown(f'<div class="sf-brand"><div class="lg">{theme.logo_html()}</div><div>'
                         f'<b>{theme._esc(config.APP_NAME)}</b><small>Farmacia</small></div></div>',
                         unsafe_allow_html=True)
        c_search.text_input("Buscar", key="sf_q", label_visibility="collapsed", icon=":material/search:",
                            placeholder="Busca un medicamento, principio activo o síntoma")
        with c_branch.popover("Sucursal", icon=":material/storefront:", width="stretch"):
            st.markdown("**Penguin Logistics · Sucursal central**  \nLunes a sábado 7:00 a. m. – 9:00 p. m.  \n"
                        "Domingo 8:00 a. m. – 6:00 p. m.")
            st.caption("Los medicamentos están ordenados por pasillo según su categoría.")
            st.markdown("  \n".join(f"Pasillo {n} · {cat}" for cat, n in sorted(
                {"Analgésicos": 1, "Antibióticos": 2, "Antialérgicos": 3, "Respiratorio": 4, "Gastrointestinal": 5,
                 "Cardiovascular": 6, "Diabetes": 7, "Vitaminas": 8, "Dermatología y primeros auxilios": 9}.items(),
                key=lambda kv: kv[1])))
        n = sum(cart().values())
        with c_cart.popover(f"Mi pedido ({n})", icon=":material/shopping_cart:", width="stretch"):
            cart_panel(db)
        c_staff.button("Personal", icon=":material/badge:", on_click=go_staff, width="stretch",
                       help="Acceso para cajeros y administradores")


def cart_panel(db) -> None:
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
        b.button("", icon=":material/delete:", key=f"sf_rm_{pid}", on_click=remove_from_cart, args=(pid,),
                 help="Quitar")
    st.markdown(f"### Total {money(total)}")
    if needs_rx:
        st.warning("Tu pedido incluye medicamentos con receta: preséntala en caja.", icon=":material/description:")
    with st.form("sf_checkout", border=False):
        name = st.text_input("Tu nombre", placeholder="Ana López")
        phone = st.text_input("Teléfono (opcional)", placeholder="7777-8888")
        if st.form_submit_button("Apartar y recoger en caja", type="primary", icon=":material/check:", width="stretch"):
            try:
                st.session_state.sf_ticket = (store.create_order(db, c, name, phone), needs_rx)
                st.session_state.sf_cart = {}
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
    if q or cat != "Todas":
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


@st.dialog("Ficha del medicamento", width="medium")
def ficha(db, pid: int) -> None:
    """Ventana compacta: foto, precio y lo esencial arriba; el detalle en pestañas."""
    p = inventory.get_product(db, pid)
    info = inventory.drug_info(db, p["active_ingredient"]) or {}
    aisle = int(p["location"].split()[1]) if p["location"].startswith("Pasillo") else 0
    available = p["stock"] > 0
    status = ('<span class="sf-pill ok">Disponible</span>' if available else '<span class="sf-pill no">Agotado</span>')
    rx = '<span class="sf-pill rx">Requiere receta</span>' if p["requires_prescription"] else ""
    cells = "".join(f'<div class="ais{" on" if i == aisle else ""}">{i}</div>' for i in range(1, 10))
    st.markdown(f'<div class="sf-fi"><div class="pic">{product_svg(p["name"], p["presentation"], p["category"], 120)}</div>'
                f'<div><h3>{theme._esc(p["name"])}</h3><div class="sub">{theme._esc(p["active_ingredient"])} · '
                f'{theme._esc(p["presentation"])}</div><div class="price">{money(p["price"])}</div>{status}{rx}</div></div>'
                f'<div class="store mini">{cells}</div><div class="sf-where">Pasillo resaltado: '
                f'<b>{theme._esc(p["location"] or "pregunta en caja")}</b></div>', unsafe_allow_html=True)
    use, alt = st.tabs(["Cómo usarlo", "Equivalentes"])
    with use:
        st.markdown(f"**Para qué sirve:** {p['indication']}  \n"
                    f"**Cómo tomarlo:** {info.get('how_to_take', 'Consulta al farmacéutico.')}  \n"
                    f"**Efectos posibles:** {info.get('side_effects', '—')}  \n"
                    f"**Recomendaciones:** {info.get('recommendations', '—')}  \n"
                    f"**¿Lo recetan los médicos?:** {info.get('medical_use', '—')}")
        st.caption(assistant.DISCLAIMER)
    with alt:
        eq = inventory.equivalents(db, pid)
        if len(eq):
            eq = eq.assign(available=eq["stock"].map(lambda s: "Sí" if s > 0 else "No"))
            st.dataframe(eq[["name", "relation", "price", "available"]], hide_index=True, width="stretch", height=210,
                         column_config={"name": "Medicamento", "relation": "Relación", "available": "Hay",
                                        "price": st.column_config.NumberColumn("Precio", format="$%.2f")})
        else:
            st.caption("No hay equivalentes registrados.")
    a, b = st.columns([1, 2], vertical_alignment="bottom")
    qty = a.number_input("Cantidad", 1, max(1, int(p["stock"])), 1, disabled=not available)
    if b.button("Agregar a mi pedido", type="primary", icon=":material/add_shopping_cart:", width="stretch",
                disabled=not available):
        add_to_cart(pid, qty)
        st.rerun()


def footer() -> None:
    st.markdown('<div class="sf-foot"><b>Penguin Logistics</b> · Sucursal central · Lunes a sábado 7:00 a. m. – 9:00 p. m. '
                '· Domingo 8:00 a. m. – 6:00 p. m.<br>La información de esta página es orientativa: '
                'consulta al farmacéutico o a tu médico antes de tomar cualquier medicamento.</div>',
                unsafe_allow_html=True)


def render(db) -> None:
    """Página completa de la tienda."""
    if not st.session_state.get("splash_done") and not st.query_params.get("nosplash"):
        theme.splash(config.APP_NAME, config.TAGLINE)
        st.session_state.splash_done = True
    st.markdown(CSS, unsafe_allow_html=True)
    with st.container(key="sf_fab"):
        voice.voice_mic(key="sf_mic", lang=config.SPEECH_LANGUAGE, auto=True, on_heard=make_on_heard(db))
    header(db)
    cats = ["Todas", *sorted(inventory.list_products(db)["category"].unique())]
    with st.container(key="sf_cats"):
        st.session_state.setdefault("sf_cat", "Todas")
        st.pills("Categorías", cats, key="sf_cat", label_visibility="collapsed")
    if msg := st.session_state.pop("sf_flash", None):
        st.toast(msg, icon=":material/shopping_cart:")
    if say := st.session_state.pop("sf_say", None):
        with st.container(key="sf_tts", height=1, border=False):  # lee el resumen sin ocupar espacio
            voice.speak(say, say, "Escuchar")
    if ticket := st.session_state.get("sf_ticket"):
        code, rx = ticket
        st.markdown(f'<div class="sf-ticket">Tu número de turno<b>{code}</b>Preséntalo en caja para pagar y recoger tu '
                    f'pedido.{" Lleva tu receta médica." if rx else ""}</div>', unsafe_allow_html=True)
        st.button("Listo", icon=":material/done:", on_click=lambda: st.session_state.pop("sf_ticket", None))
    if not (st.session_state.get("sf_q") or "").strip() and (st.session_state.get("sf_cat") or "Todas") == "Todas":
        banner()
        needs()
    results(db)
    footer()
    if pid := st.session_state.pop("sf_open", None):
        ficha(db, pid)
