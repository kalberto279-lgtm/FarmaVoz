"""Ilustraciones de producto dibujadas en SVG (originales, sin fotos de marcas).

Cada medicamento recibe un dibujo según su presentación (caja, frasco, tubo, inhalador, sobre)
y el color de su categoría, con el nombre impreso en la etiqueta.
"""
from functools import lru_cache
from html import escape

CATEGORY_COLORS = {
    "Analgésicos": ("#2276E9", "#7FB8FF"), "Antibióticos": ("#00A888", "#6EE7C8"),
    "Antialérgicos": ("#9887EF", "#CBC2FF"), "Respiratorio": ("#338CED", "#A5D0FF"),
    "Gastrointestinal": ("#D28E05", "#F7C35B"), "Cardiovascular": ("#E24D8B", "#FF9CC4"),
    "Diabetes": ("#E76624", "#FFB088"), "Vitaminas": ("#0AAC23", "#8AF09C"),
    "Dermatología": ("#EB6263", "#FFB0B0"), "Primeros auxilios": ("#EB6263", "#FFB0B0"),
}
BOTTLES = ("Jarabe", "Suspensión", "Frasco", "Botella", "Solución", "Gotas")
TUBES = ("Crema", "Tubo")
SACHETS = ("Sobre", "Sobres")


def _label(name: str) -> tuple[str, str]:
    words = name.split()
    first = escape(words[0][:11])
    rest = escape(" ".join(words[1:])[:14])
    return first, rest


def _box(c1, c2, a, b, pills: bool) -> str:
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="5" fill="#fff" opacity=".9"/>'
                   for x in (128, 144, 160) for y in (128, 144)) if pills else \
        '<rect x="120" y="120" width="48" height="30" rx="15" fill="#fff" opacity=".9"/>' \
        '<rect x="120" y="120" width="24" height="30" rx="15" fill="' + c2 + '"/>'
    return f'''<path d="M46 62 L70 44 H172 L148 62 Z" fill="{c2}"/>
<path d="M148 62 L172 44 V150 L148 168 Z" fill="{c1}" opacity=".75"/>
<rect x="46" y="62" width="102" height="106" rx="6" fill="#F4F8FF"/>
<rect x="46" y="62" width="102" height="26" fill="{c1}"/>
<text x="97" y="80" text-anchor="middle" font-size="12" font-weight="800" fill="#fff">{a}</text>
<text x="97" y="104" text-anchor="middle" font-size="10" font-weight="700" fill="#1B2A44">{b}</text>
<rect x="58" y="114" width="78" height="4" rx="2" fill="{c2}"/><rect x="58" y="124" width="54" height="4" rx="2" fill="#CBD5E1"/>
<path d="M62 140 h14 M69 133 v14" stroke="{c1}" stroke-width="5" stroke-linecap="round"/>
<g transform="translate(-20 4)">{dots}</g>'''


def _bottle(c1, c2, a, b, dropper: bool) -> str:
    cap = (f'<rect x="88" y="26" width="24" height="26" rx="8" fill="{c2}"/><rect x="82" y="48" width="36" height="12" rx="4" fill="{c1}"/>'
           if dropper else f'<rect x="78" y="34" width="44" height="24" rx="6" fill="{c1}"/>'
                           f'<rect x="78" y="40" width="44" height="3" fill="#fff" opacity=".4"/>')
    return f'''{cap}<rect x="86" y="56" width="28" height="12" fill="#5B3A1A" opacity=".85"/>
<path d="M66 82 Q66 68 86 68 H114 Q134 68 134 82 V160 Q134 172 122 172 H78 Q66 172 66 160 Z" fill="#8A4B12" opacity=".92"/>
<path d="M74 84 Q74 76 84 76 V160" stroke="#fff" stroke-width="5" opacity=".25" fill="none" stroke-linecap="round"/>
<rect x="70" y="96" width="60" height="56" rx="6" fill="#F4F8FF"/>
<rect x="70" y="96" width="60" height="16" rx="6" fill="{c1}"/>
<text x="100" y="108" text-anchor="middle" font-size="10" font-weight="800" fill="#fff">{a}</text>
<text x="100" y="128" text-anchor="middle" font-size="8" font-weight="700" fill="#1B2A44">{b}</text>
<path d="M92 140 h16 M100 133 v14" stroke="{c1}" stroke-width="4" stroke-linecap="round"/>'''


def _tube(c1, c2, a, b) -> str:
    return f'''<g transform="rotate(-18 100 100)">
<path d="M52 84 H150 L158 92 V116 L150 124 H52 Z" fill="#F4F8FF"/>
<rect x="52" y="84" width="22" height="40" fill="{c1}"/>
<path d="M158 92 H172 V116 H158 Z" fill="{c2}"/><rect x="172" y="96" width="10" height="16" rx="3" fill="{c1}"/>
<path d="M44 82 H54 V126 H44 Z" fill="{c1}" opacity=".7"/>
<text x="114" y="102" text-anchor="middle" font-size="12" font-weight="800" fill="{c1}">{a}</text>
<text x="114" y="117" text-anchor="middle" font-size="9" font-weight="700" fill="#1B2A44">{b}</text></g>'''


def _inhaler(c1, c2, a, b) -> str:
    return f'''<rect x="74" y="34" width="40" height="96" rx="16" fill="{c1}"/>
<rect x="82" y="44" width="24" height="60" rx="8" fill="#F4F8FF"/>
<text x="94" y="78" text-anchor="middle" font-size="8" font-weight="800" fill="{c1}" transform="rotate(-90 94 76)">{a}</text>
<path d="M74 118 H130 Q144 118 144 132 V156 H96 Q74 156 74 134 Z" fill="{c2}"/>
<rect x="124" y="134" width="20" height="18" rx="4" fill="#1B2A44" opacity=".5"/>'''


def _sachet(c1, c2, a, b) -> str:
    teeth = "".join(f'<path d="M{x} 46 l5 -6 l5 6" fill="#F4F8FF"/>' for x in range(56, 146, 10))
    return f'''{teeth}<rect x="56" y="46" width="90" height="118" rx="4" fill="#F4F8FF"/>
<rect x="56" y="46" width="90" height="12" fill="{c2}"/><rect x="56" y="122" width="90" height="42" fill="{c1}"/>
<text x="101" y="84" text-anchor="middle" font-size="12" font-weight="800" fill="{c1}">{a}</text>
<text x="101" y="102" text-anchor="middle" font-size="9" font-weight="700" fill="#1B2A44">{b}</text>
<path d="M92 143 h18 M101 134 v18" stroke="#fff" stroke-width="5" stroke-linecap="round"/>'''


@lru_cache(maxsize=4096)
def product_svg(name: str, presentation: str, category: str, size: int = 150) -> str:
    """SVG del producto. Se cachea porque el catálogo repite combinaciones."""
    c1, c2 = CATEGORY_COLORS.get(category, ("#2276E9", "#7FB8FF"))
    a, b = _label(name)
    form = presentation.split()[0] if presentation else ""
    if form in BOTTLES:
        body = _bottle(c1, c2, a, b, dropper=form == "Gotas")
    elif form in TUBES:
        body = _tube(c1, c2, a, b)
    elif form == "Inhalador":
        body = _inhaler(c1, c2, a, b)
    elif form in SACHETS:
        body = _sachet(c1, c2, a, b)
    else:
        body = _box(c1, c2, a, b, pills=form != "Cápsulas")
    return (f'<svg class="pa" viewBox="0 0 200 200" width="{size}" height="{size}" role="img" '
            f'aria-label="{escape(name)}" font-family="system-ui,Segoe UI,sans-serif">'
            f'<defs><radialGradient id="g{c1[1:]}" cx="50%" cy="45%" r="60%"><stop offset="0" stop-color="{c1}" stop-opacity=".35"/>'
            f'<stop offset="1" stop-color="{c1}" stop-opacity="0"/></radialGradient></defs>'
            f'<circle cx="100" cy="104" r="92" fill="url(#g{c1[1:]})"/>'
            f'<ellipse cx="100" cy="182" rx="58" ry="7" fill="#000" opacity=".35"/>{body}</svg>')


def banner_art() -> str:
    """Composición para el banner: varios productos flotando."""
    items = [("Acetaminofén 500", "Tabletas", "Analgésicos", 0, 40, 0), ("Tosil Jarabe", "Jarabe", "Respiratorio", 150, 0, 1.2),
             ("Dermacalm", "Crema", "Dermatología", 280, 70, 2.1), ("Vitamina C", "Sobres", "Vitaminas", 90, 120, .6)]
    parts = "".join(f'<div class="fl" style="left:{x}px;top:{y}px;animation-delay:-{d}s">'
                    f'{product_svg(n, p, c, 150)}</div>' for n, p, c, x, y, d in items)
    return f'<div class="sf-art">{parts}</div>'


def colors(category: str) -> tuple[str, str]:
    return CATEGORY_COLORS.get(category, ("#2276E9", "#7FB8FF"))


def gallery_html(name: str, presentation: str, category: str, indication: str, ingredient: str,
                 aisle: int, location: str, rx: bool) -> str:
    """Galería de la página de producto: imagen principal y tres mosaicos ilustrados."""
    c1, c2 = colors(category)
    e = escape
    seal = (f'<div class="seal" style="--c:{c1}"><svg viewBox="0 0 120 120"><defs><path id="sc" d="M60 60 m-42 0 '
            f'a42 42 0 1 1 84 0 a42 42 0 1 1 -84 0"/></defs><circle cx="60" cy="60" r="56" fill="#fff"/>'
            f'<circle cx="60" cy="60" r="56" fill="none" stroke="{c1}" stroke-width="3"/>'
            f'<text font-size="11" font-weight="800" fill="{c1}" letter-spacing="1.5"><textPath href="#sc">'
            f'PENGUIN LOGISTICS · PASILLO {aisle or "?"} ·</textPath></text><circle cx="60" cy="60" r="24" fill="{c1}"/>'
            f'<path d="M60 47v26M47 60h26" stroke="#fff" stroke-width="7" stroke-linecap="round"/></svg></div>')
    main = f'<div class="g-main">{seal}{product_svg(name, presentation, category, 300)}</div>'
    promo = (f'<div class="g-tile promo" style="background:linear-gradient(150deg,{c1},#050B18 85%)">'
             f'<div class="rot">{product_svg(name, presentation, category, 190)}</div>'
             f'<div class="cap"><small>Para qué sirve</small>{e(indication[:70])}</div></div>')
    facts = [("Principio activo", ingredient), ("Presentación", presentation), ("Categoría", category),
             ("Receta", "Sí, preséntala en caja" if rx else "No necesita")]
    rows = "".join(f'<div class="fact"><i style="background:{c1}"></i><span><small>{e(k)}</small>{e(v)}</span></div>'
                   for k, v in facts)
    info = f'<div class="g-tile facts" style="--c:{c2}"><div class="ttl">Ficha rápida</div>{rows}</div>'
    cells = "".join(f'<div class="ais{" on" if i == aisle else ""}" style="{"--c:" + c1 if i == aisle else ""}">{i}</div>'
                    for i in range(1, 10))
    where = (f'<div class="g-tile where"><div class="ttl">Dónde está</div><div class="store mini">{cells}'
             f'<div class="door">▲ ENTRADA · CAJA</div></div><div class="loc">{e(location or "Pregunta en caja")}</div></div>')
    return f'<div class="sf-gal">{main}<div class="g-row">{promo}{info}{where}</div></div>'
