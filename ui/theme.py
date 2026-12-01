"""Identidad visual de Penguin Logistics: CSS global, plantilla de Plotly y componentes HTML.

- Fondo «aurora» animado (capas de gradientes radiales que se desplazan lentamente).
- Barra lateral oscura con navegación tipo píldora.
- Tarjetas de cristal (glassmorphism), botones con destello y entradas con foco luminoso.
- Las gráficas usan una paleta categórica validada para daltonismo (ver PALETTE).

Imágenes opcionales en ui/assets/: logo.png (marca e inicio de sesión) y hero.jpg|png|webp (fondo del héroe).
"""
import time
import base64
import html
from pathlib import Path

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

ASSETS = Path(__file__).resolve().parent / "assets"

# Paleta de gráficas: orden fijo validado (CVD ΔE ≥ 8 entre pares adyacentes). No reordenar.
PALETTE = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"]
SEQUENTIAL = ["#0b1424", "#0f2a52", "#14407e", "#1757ac", "#2370cd", "#338ced", "#6aabf1", "#b6d5f8"]
INK, INK_2, GRID = "#EAF2FF", "#9c9c9c", "#1c2740"

# Colores de marca (decoración de la interfaz, no de datos).
ACCENTS = ["#2276E9", "#4C9BFF", "#1456DC", "#7FB8FF", "#9CC7FF", "#E8F4FF"]

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
  --ink:#0B1020; --ink-2:#5B6478; --line:rgba(15,23,42,.08);
  --glass:rgba(255,255,255,.72); --glass-strong:rgba(255,255,255,.86);
  --violet:#0F766E; --blue:#2563EB; --cyan:#06B6D4; --pink:#EC4899; --amber:#F59E0B; --green:#10B981;
  --brand:linear-gradient(120deg,#0F766E 0%,#0891B2 50%,#22C55E 100%);
  --ease:cubic-bezier(.22,1,.36,1);
}
html, body, .stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button,
.stApp h1, .stApp h2, .stApp h3, .stApp h4, [data-testid="stMarkdownContainer"] {
  font-family:'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
[data-testid="stIconMaterial"] { font-family:'Material Symbols Rounded' !important; }
#MainMenu, footer, [data-testid="stDecoration"] { display:none !important; }
[data-testid="stHeader"] { background:transparent; }
.block-container { padding-top:1.6rem; padding-bottom:4rem; max-width:1320px; }

/* ── Fondo aurora animado ─────────────────────────────────────────── */
.stApp { background:#F5F6FC; isolation:isolate; }
[data-testid="stAppViewContainer"], [data-testid="stMain"] { background:transparent; }
.stApp::before, .stApp::after {
  content:""; position:fixed; inset:-20%; z-index:-1; pointer-events:none; filter:blur(70px); opacity:.55;
}
.stApp::before {
  background:
    radial-gradient(38% 42% at 15% 20%, rgba(13,148,136,.50), transparent 70%),
    radial-gradient(34% 40% at 85% 15%, rgba(6,182,212,.50), transparent 70%),
    radial-gradient(40% 45% at 75% 85%, rgba(34,197,94,.34), transparent 70%);
  animation:auroraA 26s ease-in-out infinite alternate;
}
.stApp::after {
  background:
    radial-gradient(32% 38% at 30% 80%, rgba(245,158,11,.36), transparent 70%),
    radial-gradient(30% 35% at 55% 40%, rgba(37,99,235,.30), transparent 70%),
    radial-gradient(28% 30% at 95% 55%, rgba(16,185,129,.30), transparent 70%);
  animation:auroraB 32s ease-in-out infinite alternate;
}
@keyframes auroraA { 0%{transform:translate(0,0) rotate(0) scale(1)} 50%{transform:translate(6%,-4%) rotate(8deg) scale(1.08)} 100%{transform:translate(-5%,5%) rotate(-6deg) scale(1)} }
@keyframes auroraB { 0%{transform:translate(0,0) scale(1.05)} 50%{transform:translate(-7%,3%) scale(.95)} 100%{transform:translate(4%,-6%) scale(1.1)} }

/* ── Animaciones base ─────────────────────────────────────────────── */
@keyframes fadeUp { from{opacity:0; transform:translateY(22px)} to{opacity:1; transform:none} }
@keyframes fadeIn { from{opacity:0} to{opacity:1} }
@keyframes gradientShift { 0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%} }
@keyframes float { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-18px)} }
@keyframes pulse { 0%{box-shadow:0 0 0 0 rgba(16,185,129,.7)} 70%{box-shadow:0 0 0 10px rgba(16,185,129,0)} 100%{box-shadow:0 0 0 0 rgba(16,185,129,0)} }
@keyframes shine { from{transform:translateX(-120%) skewX(-20deg)} to{transform:translateX(220%) skewX(-20deg)} }
@keyframes marquee { from{transform:translateX(0)} to{transform:translateX(-50%)} }
@keyframes grow { from{transform:scaleX(0)} to{transform:scaleX(1)} }
@keyframes beat { 0%,100%{transform:scale(1)} 15%{transform:scale(1.18)} 30%{transform:scale(1)} 45%{transform:scale(1.1)} }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation:none !important; transition:none !important; }  .splash { display:none !important; } }

/* ── Barra lateral ────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
  background:linear-gradient(170deg,#03201E 0%,#0B3B3A 55%,#0C2D48 100%);
  border-right:1px solid rgba(255,255,255,.06);
}
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] span,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color:#CBD5E1; }
[data-testid="stSidebar"] hr { border-color:rgba(255,255,255,.08); }
.brand { display:flex; align-items:center; gap:12px; padding:6px 4px 18px; animation:fadeIn .8s ease both; }
.brand .logo { width:44px; height:44px; border-radius:14px; display:grid; place-items:center; flex:none;
  background:var(--brand); background-size:200% 200%; animation:gradientShift 6s ease infinite;
  box-shadow:0 10px 30px rgba(13,148,136,.45); }
.brand .logo svg { width:26px; height:26px; animation:beat 2.4s ease-in-out infinite; }
.brand .name { font-size:1.45rem; font-weight:800; letter-spacing:-.03em; line-height:1;
  background:linear-gradient(90deg,#fff,#99F6E4,#67E8F9,#fff); background-size:300% 100%;
  -webkit-background-clip:text; background-clip:text; color:transparent; animation:gradientShift 8s linear infinite; }
.brand .sub { font-size:.72rem; color:#94A3B8 !important; letter-spacing:.08em; text-transform:uppercase; margin-top:5px; }
.navlabel { font-size:.68rem; letter-spacing:.14em; text-transform:uppercase; color:#64748B !important; margin:4px 6px 8px; font-weight:700; }
[data-testid="stSidebar"] [role="radiogroup"] { gap:4px; }
[data-testid="stSidebar"] [role="radiogroup"] label {
  width:100%; padding:11px 14px; border-radius:14px; margin:0; cursor:pointer;
  transition:background .25s var(--ease), transform .25s var(--ease), box-shadow .25s var(--ease);
}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:not([data-testid="stMarkdownContainer"]) { display:none; }
[data-testid="stSidebar"] [role="radiogroup"] > div { width:100%; }
[data-testid="stSidebar"] [role="radiogroup"] label p { color:#CBD5E1; font-weight:600; font-size:.95rem; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background:rgba(255,255,255,.07); transform:translateX(4px); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
  background:linear-gradient(120deg,rgba(13,148,136,.95),rgba(8,145,178,.95)); box-shadow:0 10px 24px rgba(15,118,110,.45);
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color:#fff; }
.side-card { margin-top:8px; padding:14px 16px; border-radius:16px; background:rgba(255,255,255,.05);
  border:1px solid rgba(255,255,255,.08); font-size:.82rem; color:#CBD5E1; }
.side-card b { color:#fff; }
.side-card .live { display:inline-block; width:8px; height:8px; border-radius:50%; background:#10B981; margin-right:8px; animation:pulse 2s infinite; }

/* ── Héroe ────────────────────────────────────────────────────────── */
.hero { position:relative; overflow:hidden; border-radius:30px; padding:72px 56px 64px; color:#fff; margin-bottom:26px;
  background:linear-gradient(125deg,#042F2E 0%,#0F766E 35%,#0891B2 70%,#1D4ED8 100%); background-size:260% 260%;
  animation:gradientShift 16s ease infinite, fadeUp .9s var(--ease) both; box-shadow:0 30px 60px -20px rgba(4,47,46,.55); }
.hero.img { background-size:cover; background-position:center; animation:fadeUp .9s var(--ease) both; }
.hero::after { content:""; position:absolute; inset:0; pointer-events:none; opacity:.18;
  background-image:linear-gradient(rgba(255,255,255,.25) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.25) 1px,transparent 1px);
  background-size:42px 42px; mask-image:radial-gradient(ellipse at 70% 30%,#000 10%,transparent 70%); }
.hero h1 { font-size:clamp(2.2rem,4.6vw,4rem); line-height:1.04; font-weight:800; letter-spacing:-.04em; margin:0 0 16px; color:#fff; position:relative; z-index:1; }
.hero h1 .grad { background:linear-gradient(90deg,#FDE68A,#F9A8D4,#A5F3FC,#FDE68A); background-size:300% 100%;
  -webkit-background-clip:text; background-clip:text; color:transparent; animation:gradientShift 6s linear infinite; }
.hero p { font-size:1.15rem; max-width:620px; opacity:.9; margin:0; position:relative; z-index:1; line-height:1.6; }
.hero .badge { display:inline-flex; align-items:center; gap:9px; background:rgba(255,255,255,.12); padding:7px 16px;
  border:1px solid rgba(255,255,255,.18); border-radius:99px; font-size:.82rem; margin-bottom:22px; backdrop-filter:blur(8px);
  position:relative; z-index:1; font-weight:600; letter-spacing:.02em; }
.hero .dot { width:9px; height:9px; border-radius:50%; background:#34D399; animation:pulse 2s infinite; }
.orb { position:absolute; border-radius:50%; filter:blur(2px); animation:float 8s ease-in-out infinite; z-index:0; }
.orb.a { width:300px; height:300px; right:-70px; top:-90px; background:radial-gradient(circle at 30% 30%,#67E8F9,#2563EB 70%); opacity:.45; }
.orb.b { width:180px; height:180px; right:250px; bottom:-70px; background:radial-gradient(circle at 30% 30%,#FDE68A,#EC4899 75%); opacity:.45; animation-delay:-3s; }
.orb.c { width:80px; height:80px; right:120px; bottom:70px; background:radial-gradient(circle at 30% 30%,#fff,#A78BFA); opacity:.55; animation-delay:-5s; }
.hero .chips { display:flex; flex-wrap:wrap; gap:10px; margin-top:28px; position:relative; z-index:1; }
.hero .chip { padding:8px 14px; border-radius:12px; background:rgba(255,255,255,.1); border:1px solid rgba(255,255,255,.16);
  font-size:.85rem; font-weight:600; backdrop-filter:blur(6px); }

/* ── Cinta animada ────────────────────────────────────────────────── */
.ticker { overflow:hidden; border-radius:16px; background:var(--glass); border:1px solid var(--line); backdrop-filter:blur(14px);
  margin:0 0 22px; mask-image:linear-gradient(90deg,transparent,#000 6%,#000 94%,transparent); animation:fadeIn 1s ease both; }
.ticker .track { display:flex; width:max-content; animation:marquee 40s linear infinite; }
.ticker:hover .track { animation-play-state:paused; }
.ticker .item { padding:12px 26px; font-size:.88rem; color:var(--ink-2); white-space:nowrap; font-weight:500; }
.ticker .item b { color:var(--ink); font-weight:700; }
.ticker .item .up { color:#047857; font-weight:700; }
.ticker .item .warn { color:#B45309; font-weight:700; }

/* ── Encabezados de sección ───────────────────────────────────────── */
.sec { margin:30px 0 16px; animation:fadeUp .7s var(--ease) both; }
.sec .eyebrow { display:inline-block; font-size:.72rem; font-weight:800; letter-spacing:.14em; text-transform:uppercase;
  padding:5px 12px; border-radius:99px; color:#fff; background:var(--brand); background-size:200% 200%;
  animation:gradientShift 8s ease infinite; margin-bottom:10px; }
.sec h2 { font-size:clamp(1.6rem,2.6vw,2.2rem); font-weight:800; letter-spacing:-.03em; margin:0; color:var(--ink); }
.sec p { margin:6px 0 0; color:var(--ink-2); font-size:1rem; }
.sec .bar { height:4px; width:72px; border-radius:4px; background:var(--brand); margin-top:12px; transform-origin:left; animation:grow .9s var(--ease) .2s both; }

/* ── Tarjetas, KPIs y paneles de cristal ──────────────────────────── */
.grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:16px; margin-bottom:8px; }
.card, .kpi { background:var(--glass); backdrop-filter:blur(16px); -webkit-backdrop-filter:blur(16px);
  border:1px solid rgba(255,255,255,.7); border-radius:22px; padding:22px; position:relative; overflow:hidden;
  box-shadow:0 1px 0 rgba(255,255,255,.8) inset, 0 12px 30px -14px rgba(15,23,42,.18);
  transition:transform .35s var(--ease), box-shadow .35s var(--ease); animation:fadeUp .7s var(--ease) both; }
.card:hover, .kpi:hover { transform:translateY(-6px); box-shadow:0 1px 0 rgba(255,255,255,.8) inset, 0 26px 44px -16px rgba(15,118,110,.35); }
.card .ico { width:48px; height:48px; border-radius:14px; display:grid; place-items:center; margin-bottom:14px; color:#fff; }
.card .ico svg { width:24px; height:24px; }
.card h3 { margin:0 0 6px; font-size:1.1rem; font-weight:700; color:var(--ink); }
.card p { margin:0; color:var(--ink-2); font-size:.92rem; line-height:1.55; }
.kpi::before { content:""; position:absolute; left:0; top:0; height:4px; width:100%; background:var(--c,var(--brand));
  transform-origin:left; animation:grow 1s var(--ease) both; }
.kpi::after { content:""; position:absolute; width:140px; height:140px; right:-50px; top:-50px; border-radius:50%;
  background:var(--c,#0D9488); opacity:.10; }
.kpi .lab { font-size:.74rem; font-weight:700; text-transform:uppercase; letter-spacing:.09em; color:var(--ink-2); }
.kpi .val { font-size:clamp(1.6rem,2.2vw,2.15rem); font-weight:800; letter-spacing:-.035em; color:var(--ink); margin:8px 0 4px; }
.kpi .sub { font-size:.82rem; color:var(--ink-2); font-weight:600; }
/* Sin backdrop-filter ni transform aquí: rompen la pantalla completa de gráficas y tablas. */
[class*="st-key-glass"] { background:var(--glass-strong);
  border:1px solid rgba(255,255,255,.7); border-radius:22px; padding:18px 20px 10px;
  box-shadow:0 1px 0 rgba(255,255,255,.8) inset, 0 12px 30px -14px rgba(15,23,42,.18); animation:fadeIn .8s ease both; }
[data-testid="stPlotlyChart"] [data-testid="stElementToolbar"] { display:none; }
.panel-title { font-weight:700; font-size:1.02rem; color:var(--ink); margin:0 0 2px; }
.panel-sub { font-size:.84rem; color:var(--ink-2); margin:0 0 6px; }
[data-testid="stMetric"] { background:var(--glass); backdrop-filter:blur(14px); border:1px solid rgba(255,255,255,.7);
  border-radius:20px; padding:18px 20px; transition:transform .3s var(--ease), box-shadow .3s var(--ease); animation:fadeUp .6s var(--ease) both; }
[data-testid="stMetric"]:hover { transform:translateY(-4px); box-shadow:0 18px 34px -14px rgba(15,118,110,.3); }
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"], [data-testid="stGraphVizChart"] { animation:fadeIn .8s ease both; }
[data-testid="stDataFrame"] { border-radius:16px; overflow:hidden; border:1px solid var(--line); }

/* ── Botones ──────────────────────────────────────────────────────── */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
  position:relative; overflow:hidden; border-radius:14px; font-weight:700; padding:.62rem 1.25rem; letter-spacing:.01em;
  border:1px solid rgba(15,23,42,.10); background:rgba(255,255,255,.85); color:var(--ink);
  transition:transform .25s var(--ease), box-shadow .25s var(--ease), background .25s; }
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {
  transform:translateY(-2px); box-shadow:0 12px 24px -10px rgba(15,118,110,.45); border-color:rgba(13,148,136,.35); color:var(--violet); }
.stButton > button:active, .stDownloadButton > button:active, .stFormSubmitButton > button:active { transform:translateY(0) scale(.97); }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primaryFormSubmit"], .stDownloadButton > button[kind="primary"] {
  background:var(--brand); background-size:200% 200%; animation:gradientShift 6s ease infinite; border:none; color:#fff;
  box-shadow:0 10px 24px -8px rgba(15,118,110,.6); }
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primaryFormSubmit"]:hover,
.stDownloadButton > button[kind="primary"]:hover { color:#fff; box-shadow:0 16px 32px -8px rgba(15,118,110,.7); }
.stButton > button::after, .stDownloadButton > button::after, .stFormSubmitButton > button::after {
  content:""; position:absolute; top:0; left:0; width:40%; height:100%; pointer-events:none;
  background:linear-gradient(90deg,transparent,rgba(255,255,255,.55),transparent); transform:translateX(-120%) skewX(-20deg); }
.stButton > button:hover::after, .stDownloadButton > button:hover::after, .stFormSubmitButton > button:hover::after { animation:shine .8s ease; }
[data-testid="stSidebar"] .stButton > button { background:rgba(255,255,255,.08); color:#E2E8F0; border-color:rgba(255,255,255,.12); }
[data-testid="stSidebar"] .stButton > button:hover { color:#fff; background:rgba(255,255,255,.14); }

/* ── Entradas, pestañas y avisos ──────────────────────────────────── */
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"], .stDateInput > div > div {
  border-radius:12px !important; transition:box-shadow .25s, border-color .25s; }
[data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within, [data-baseweb="textarea"]:focus-within {
  box-shadow:0 0 0 4px rgba(13,148,136,.16); border-color:var(--violet) !important; }
[data-baseweb="tab-list"] { gap:6px; background:var(--glass); padding:6px; border-radius:16px; border:1px solid var(--line);
  backdrop-filter:blur(12px); width:fit-content; max-width:100%; overflow-x:auto; }
[data-baseweb="tab"] { border-radius:11px; padding:8px 16px !important; font-weight:600; transition:all .25s var(--ease); }
[data-baseweb="tab"][aria-selected="true"] { background:var(--brand); color:#fff !important; box-shadow:0 8px 18px -6px rgba(15,118,110,.55); }
[data-baseweb="tab"][aria-selected="true"] p { color:#fff; }
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] { display:none; }
[data-testid="stAlert"] { border-radius:16px; backdrop-filter:blur(10px); animation:fadeUp .5s var(--ease) both; }
[data-testid="stForm"] { background:var(--glass-strong); border:1px solid rgba(255,255,255,.7);
  border-radius:22px; padding:22px; }
[data-testid="stExpander"] details { border-radius:16px; background:var(--glass); backdrop-filter:blur(12px); }
.stSlider [role="slider"] { box-shadow:0 0 0 6px rgba(13,148,136,.18); }

/* ── Ticket de venta ──────────────────────────────────────────────── */
.receipt { background:#fff; border-radius:20px; padding:22px 22px 18px; position:relative; animation:fadeUp .5s var(--ease) both;
  box-shadow:0 20px 40px -18px rgba(15,23,42,.3); border:1px solid var(--line); }
.receipt::after { content:""; position:absolute; left:0; right:0; bottom:-10px; height:12px;
  background:radial-gradient(circle at 8px 0,transparent 8px,#fff 8.5px) repeat-x; background-size:16px 12px; }
.receipt h4 { margin:0 0 2px; font-size:1rem; font-weight:800; color:var(--ink); }
.receipt .meta { font-size:.78rem; color:var(--ink-2); margin-bottom:12px; }
.receipt .row { display:flex; justify-content:space-between; gap:12px; padding:8px 0; border-bottom:1px dashed #E2E8F0;
  font-size:.9rem; animation:fadeUp .4s var(--ease) both; }
.receipt .row span:first-child { color:var(--ink); } .receipt .row .q { color:var(--ink-2); font-size:.8rem; }
.receipt .row span:last-child { font-variant-numeric:tabular-nums; font-weight:600; color:var(--ink); }
.receipt .total { display:flex; justify-content:space-between; align-items:baseline; margin-top:14px; }
.receipt .total span:first-child { font-size:.78rem; font-weight:800; letter-spacing:.1em; text-transform:uppercase; color:var(--ink-2); }
.receipt .total span:last-child { font-size:2rem; font-weight:800; letter-spacing:-.03em;
  background:var(--brand); -webkit-background-clip:text; background-clip:text; color:transparent; }
.empty { text-align:center; padding:34px 16px; color:var(--ink-2); border:2px dashed rgba(13,148,136,.25); border-radius:20px;
  background:rgba(255,255,255,.5); animation:fadeIn .6s ease both; }
.empty b { display:block; color:var(--ink); font-size:1.02rem; margin-bottom:4px; }

/* ── Etiquetas de estado (siempre con texto, nunca solo color) ───── */
.pill { display:inline-flex; align-items:center; gap:6px; padding:3px 10px; border-radius:99px; font-size:.78rem; font-weight:700; }
.pill.crit { background:#FDECEC; color:#B42318; } .pill.warn { background:#FEF4E2; color:#92400E; } .pill.ok { background:#E7F7EC; color:#006C10; }
/* ── Animaciones extra ────────────────────────────────────────────── */
@keyframes pop { 0%{opacity:0; transform:scale(.6)} 60%{transform:scale(1.06)} 100%{opacity:1; transform:scale(1)} }
@keyframes slideIn { from{opacity:0; transform:translateX(40px)} to{opacity:1; transform:none} }
@keyframes twinkle { 0%,100%{opacity:.15; transform:scale(.6)} 50%{opacity:1; transform:scale(1)} }
@keyframes wiggle { 0%,100%{transform:rotate(0)} 25%{transform:rotate(-10deg)} 75%{transform:rotate(10deg)} }
@keyframes ring { 0%{transform:scale(.8); opacity:.7} 100%{transform:scale(2.2); opacity:0} }
.kpi .val { animation:pop .7s var(--ease) both; animation-delay:inherit; }
.card:hover .ico { animation:wiggle .5s ease; }
.hero .star { position:absolute; width:4px; height:4px; border-radius:50%; background:#fff; box-shadow:0 0 8px #fff;
  animation:twinkle 3s ease-in-out infinite; z-index:0; }
.feed { display:flex; flex-direction:column; gap:10px; }
.feed .it { display:flex; align-items:center; gap:14px; padding:12px 16px; border-radius:16px; background:var(--glass-strong);
  border:1px solid rgba(255,255,255,.7); box-shadow:0 8px 20px -14px rgba(15,23,42,.25); animation:slideIn .6s var(--ease) both;
  transition:transform .25s var(--ease); }
.feed .it:hover { transform:translateX(6px); }
.feed .ic { position:relative; width:38px; height:38px; border-radius:12px; display:grid; place-items:center; flex:none; color:#fff; }
.feed .ic svg { width:20px; height:20px; }
.feed .ic::after { content:""; position:absolute; inset:0; border-radius:12px; border:2px solid currentColor; animation:ring 2.4s ease-out infinite; }
.feed .tx { font-size:.9rem; color:var(--ink); font-weight:600; line-height:1.35; }
.feed .tx small { display:block; color:var(--ink-2); font-weight:500; font-size:.78rem; }
.feed .sale .ic { background:linear-gradient(135deg,#10B981,#06B6D4); color:#10B981; }
.feed .low .ic { background:linear-gradient(135deg,#F59E0B,#EC4899); color:#F59E0B; }
.feed .order .ic { background:linear-gradient(135deg,#0D9488,#2563EB); color:#0D9488; }
.qr { background:#fff; border-radius:16px; padding:10px; text-align:center; }
.qr svg { width:100%; height:auto; }
.qr small { display:block; color:#0B1020 !important; font-weight:700; font-size:.75rem; margin-top:4px; }
/* ── Inicio de sesión e intro ─────────────────────────────────────── */
@keyframes splashOut { 0%,75%{opacity:1; visibility:visible} 100%{opacity:0; visibility:hidden} }
@keyframes splashLogo { 0%{transform:scale(.3); opacity:0} 50%{transform:scale(1.12); opacity:1} 100%{transform:scale(1)} }
@keyframes splashText { from{letter-spacing:.7em; opacity:0} to{letter-spacing:.22em; opacity:1} }
@keyframes cross { 0%,100%{transform:translateY(0) rotate(0)} 50%{transform:translateY(-24px) rotate(25deg)} }
.splash { position:fixed; inset:0; z-index:999999; display:grid; place-items:center; pointer-events:none;
  background:radial-gradient(circle at 50% 45%,#0F766E 0%,#03201E 72%); animation:splashOut 2s ease forwards; }
.splash .lg { width:110px; height:110px; margin:0 auto 18px; border-radius:30px; display:grid; place-items:center;
  background:var(--brand); box-shadow:0 0 70px rgba(45,212,191,.7); animation:splashLogo .9s var(--ease) both; overflow:hidden; }
.splash .lg svg { width:60px; height:60px; } .splash .lg img { width:100%; height:100%; object-fit:cover; }
.splash .tt { color:#fff; font-weight:800; font-size:1.4rem; text-transform:uppercase; text-align:center; animation:splashText 1s var(--ease) .2s both; }
.splash .st { color:#99F6E4; text-align:center; margin-top:6px; font-size:.9rem; animation:fadeIn 1s ease .6s both; }
.login-art { position:relative; overflow:hidden; border-radius:30px; min-height:540px; padding:48px; color:#fff;
  background:linear-gradient(140deg,#042F2E 0%,#0F766E 45%,#0891B2 100%); background-size:220% 220%;
  animation:gradientShift 14s ease infinite, fadeUp .9s var(--ease) both; box-shadow:0 30px 60px -20px rgba(4,47,46,.6); }
.login-art h1 { font-size:clamp(2rem,3.6vw,3.2rem); font-weight:800; letter-spacing:-.04em; line-height:1.05; margin:18px 0 12px; color:#fff; position:relative; z-index:1; }
.login-art p { opacity:.9; max-width:440px; line-height:1.6; position:relative; z-index:1; }
.login-art .logo { width:64px; height:64px; border-radius:18px; display:grid; place-items:center; background:rgba(255,255,255,.14);
  border:1px solid rgba(255,255,255,.25); position:relative; z-index:1; overflow:hidden; }
.login-art .logo svg { width:34px; height:34px; } .login-art .logo img { width:100%; height:100%; object-fit:cover; }
.login-art .cross { position:absolute; color:rgba(255,255,255,.16); font-weight:900; animation:cross 9s ease-in-out infinite; z-index:0; }
.login-art .feat { display:flex; gap:10px; align-items:center; margin-top:14px; font-weight:600; position:relative; z-index:1; }
.login-art .feat span { width:30px; height:30px; border-radius:10px; display:grid; place-items:center; background:rgba(255,255,255,.15); }
.login-art .feat svg { width:16px; height:16px; }
.login-card h2 { font-size:1.8rem; font-weight:800; letter-spacing:-.03em; margin:0; color:var(--ink); }
.login-card p { color:var(--ink-2); margin:6px 0 18px; }
.hint { font-size:.82rem; color:var(--ink-2); background:rgba(13,148,136,.08); border:1px dashed rgba(13,148,136,.35);
  border-radius:12px; padding:10px 12px; margin-top:12px; }

/* ── Asistente de voz ─────────────────────────────────────────────── */
@keyframes micPulse { 0%{box-shadow:0 0 0 0 rgba(13,148,136,.55)} 70%{box-shadow:0 0 0 26px rgba(13,148,136,0)} 100%{box-shadow:0 0 0 0 rgba(13,148,136,0)} }
@keyframes wave { 0%,100%{transform:scaleY(.3)} 50%{transform:scaleY(1)} }
.voice-hero { text-align:center; padding:26px 20px 6px; animation:fadeUp .7s var(--ease) both; }
.voice-hero .mic { width:96px; height:96px; margin:0 auto 14px; border-radius:50%; display:grid; place-items:center;
  background:var(--brand); color:#fff; animation:micPulse 2.2s infinite; }
.voice-hero .mic svg { width:44px; height:44px; }
.voice-hero h2 { margin:0; font-size:1.9rem; font-weight:800; letter-spacing:-.03em; color:var(--ink); }
.voice-hero p { color:var(--ink-2); margin:6px 0 0; }
.waves { display:flex; justify-content:center; gap:5px; height:34px; align-items:center; margin:12px 0 4px; }
.waves i { width:5px; height:100%; border-radius:4px; background:linear-gradient(#0D9488,#0891B2); animation:wave 1.1s ease-in-out infinite; }
.waves i:nth-child(2){animation-delay:.1s}.waves i:nth-child(3){animation-delay:.2s}.waves i:nth-child(4){animation-delay:.3s}
.waves i:nth-child(5){animation-delay:.4s}.waves i:nth-child(6){animation-delay:.3s}.waves i:nth-child(7){animation-delay:.2s}
[data-testid="stAudioInput"] { background:var(--glass-strong); border-radius:20px; padding:10px 14px; border:2px solid rgba(13,148,136,.35); }
.bubble { border-radius:20px; padding:16px 20px; margin:10px 0; animation:fadeUp .5s var(--ease) both; line-height:1.55; }
.bubble.me { background:rgba(255,255,255,.88); border:1px solid var(--line); margin-left:15%; }
.bubble small { display:block; font-size:.72rem; font-weight:800; letter-spacing:.1em; text-transform:uppercase; margin-bottom:4px; color:var(--ink-2); }
.bubble.bot { background:linear-gradient(135deg,rgba(13,148,136,.13),rgba(8,145,178,.10)); border:1px solid rgba(13,148,136,.3); margin-right:8%; }
.bubble.bot small { color:#0F766E; }
.bubble.bot b.t { display:block; font-size:1.15rem; color:var(--ink); margin-bottom:2px; }
.tipline { font-size:.86rem; color:var(--ink-2); margin:4px 0; }
.dbfile { font-family:ui-monospace,SFMono-Regular,Consolas,monospace; font-size:.82rem; padding:10px 14px; border-radius:12px;
  background:#0B1020; color:#A5F3FC; overflow-x:auto; white-space:nowrap; }

/* ══ Paleta «neón» (paleta de colores.jpg): negro, azul marino, azul eléctrico y blanco brillante ══ */
:root {
  --ink:#EAF2FF; --ink-2:#8FA6C6; --line:rgba(76,155,255,.16);
  --glass:rgba(8,16,34,.72); --glass-strong:rgba(8,18,38,.90);
  --violet:#4C9BFF; --neon:#2276E9; --neon-2:#4C9BFF; --glow:0 0 24px rgba(34,118,233,.55);
  --brand:linear-gradient(120deg,#1456DC 0%,#2276E9 55%,#7FB8FF 100%);
}
.stApp { background:#020409; }
.stApp::before {
  background:
    radial-gradient(38% 42% at 15% 20%, rgba(20,86,220,.42), transparent 70%),
    radial-gradient(34% 40% at 85% 15%, rgba(0,24,72,.80), transparent 70%),
    radial-gradient(40% 45% at 75% 85%, rgba(34,118,233,.30), transparent 70%);
  opacity:.75;
}
.stApp::after {
  background:
    radial-gradient(30% 35% at 30% 80%, rgba(24,48,72,.70), transparent 70%),
    radial-gradient(26% 30% at 55% 40%, rgba(216,240,240,.06), transparent 70%),
    radial-gradient(28% 30% at 95% 55%, rgba(20,81,216,.30), transparent 70%);
  opacity:.75;
}
[data-testid="stSidebar"] { background:linear-gradient(170deg,#000 0%,#040A18 60%,#08152E 100%);
  border-right:1px solid rgba(76,155,255,.18); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
  background:linear-gradient(120deg,rgba(20,86,220,.95),rgba(34,118,233,.95)); box-shadow:var(--glow); }
.brand .logo { background:#000; box-shadow:0 0 18px rgba(34,118,233,.6); border:1px solid rgba(76,155,255,.35); }
.brand .logo img { object-fit:contain !important; }
.brand .name { background:linear-gradient(90deg,#fff,#9CC7FF,#4C9BFF,#fff); background-size:300% 100%;
  -webkit-background-clip:text; background-clip:text; color:transparent; }

/* Héroe negro con el video a la derecha */
.hero { background:#000; animation:fadeUp .9s var(--ease) both; border:1px solid rgba(76,155,255,.22);
  box-shadow:0 0 0 1px rgba(34,118,233,.08), 0 30px 70px -25px rgba(20,86,220,.6); }
.hero::after { opacity:.10; }
.hero h1 .grad { background:linear-gradient(90deg,#FFFFFF,#9CC7FF,#2276E9,#FFFFFF); background-size:300% 100%;
  -webkit-background-clip:text; background-clip:text; color:transparent; }
.hero .badge { background:rgba(34,118,233,.14); border-color:rgba(76,155,255,.35); }
.hero .chip { background:rgba(34,118,233,.10); border-color:rgba(76,155,255,.30); }
.hero-video { position:absolute; right:0; top:0; height:100%; width:58%; object-fit:cover; z-index:0; opacity:.95;
  -webkit-mask-image:linear-gradient(90deg,transparent 0%,#000 38%); mask-image:linear-gradient(90deg,transparent 0%,#000 38%); }
.hero.has-video h1, .hero.has-video p, .hero.has-video .badge, .hero.has-video .chips { max-width:56%; }
.hero.has-video h1 { text-shadow:0 0 30px rgba(34,118,233,.45); }
@media (max-width: 900px) { .hero-video { width:100%; opacity:.35; -webkit-mask-image:none; mask-image:none; }
  .hero.has-video h1, .hero.has-video p, .hero.has-video .badge, .hero.has-video .chips { max-width:100%; } }

/* Tarjetas, tablas y paneles oscuros con borde neón */
.card, .kpi, [class*="st-key-glass"], [data-testid="stMetric"], [data-testid="stForm"], [data-testid="stExpander"] details {
  border:1px solid rgba(76,155,255,.18); box-shadow:0 14px 34px -18px rgba(0,0,0,.9); }
.card:hover, .kpi:hover { box-shadow:0 0 0 1px rgba(76,155,255,.35), 0 20px 40px -16px rgba(20,86,220,.55); }
.kpi::after { opacity:.16; }
.ticker { border-color:rgba(76,155,255,.18); }
.ticker .item .up { color:#4ADE80; } .ticker .item .warn { color:#FBBF24; }
.sec .bar, .sec .eyebrow { box-shadow:var(--glow); }
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
  background:rgba(255,255,255,.04); color:var(--ink); border-color:rgba(76,155,255,.25); }
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {
  color:#fff; border-color:#4C9BFF; box-shadow:var(--glow); }
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primaryFormSubmit"], .stDownloadButton > button[kind="primary"] {
  box-shadow:0 0 22px -4px rgba(34,118,233,.8); }
[data-baseweb="tab-list"] { border-color:rgba(76,155,255,.18); }
.receipt { background:#07112A; border-color:rgba(76,155,255,.25); }
.receipt::after { background:radial-gradient(circle at 8px 0,transparent 8px,#07112A 8.5px) repeat-x; background-size:16px 12px; }
.receipt .row { border-bottom-color:rgba(143,166,198,.25); }
.empty { background:rgba(8,18,38,.6); border-color:rgba(76,155,255,.30); }
.feed .sale .ic { background:linear-gradient(135deg,#1456DC,#4C9BFF); color:#4C9BFF; }
.feed .low .ic { background:linear-gradient(135deg,#B45309,#FBBF24); color:#FBBF24; }
.feed .order .ic { background:linear-gradient(135deg,#0A1A3A,#2276E9); color:#2276E9; }
.bubble.me { background:rgba(12,22,44,.92); }
.bubble.bot { background:linear-gradient(135deg,rgba(20,86,220,.22),rgba(0,24,72,.35)); border-color:rgba(76,155,255,.35); }
.bubble.bot small { color:#7FB8FF; }
.hint { background:rgba(34,118,233,.10); border-color:rgba(76,155,255,.35); }
.pill.crit { background:rgba(220,60,61,.18); color:#FCA5A5; } .pill.warn { background:rgba(251,191,36,.15); color:#FCD34D; }
.pill.ok { background:rgba(74,222,128,.15); color:#86EFAC; }

/* Inicio de sesión, intro y micrófono */
.splash { background:radial-gradient(circle at 50% 45%,#0A1E4A 0%,#000 70%); }
.splash .lg { background:#000; box-shadow:0 0 70px rgba(34,118,233,.8); border:1px solid rgba(76,155,255,.5); }
.splash .lg img { object-fit:contain; } .splash .st { color:#9CC7FF; }
.login-art { background:linear-gradient(140deg,#000 0%,#030B1F 55%,#0A1E4A 100%); border:1px solid rgba(76,155,255,.25);
  box-shadow:0 30px 70px -25px rgba(20,86,220,.6); }
.login-art .logo { background:#000; border-color:rgba(76,155,255,.45); box-shadow:var(--glow); }
.login-art .logo img { object-fit:contain; }
.login-art .cross { color:rgba(76,155,255,.16); }
.login-art .feat span { background:rgba(34,118,233,.18); }
.voice-hero .mic { box-shadow:0 0 40px rgba(34,118,233,.7); }
.waves i { background:linear-gradient(#7FB8FF,#1456DC); }
[data-testid="stAudioInput"] { border-color:rgba(76,155,255,.45); box-shadow:var(--glow); }
@keyframes micPulse { 0%{box-shadow:0 0 0 0 rgba(34,118,233,.6)} 70%{box-shadow:0 0 0 26px rgba(34,118,233,0)} 100%{box-shadow:0 0 0 0 rgba(34,118,233,0)} }
</style>"""

# Iconos SVG en línea (trazo), para no depender de emojis.
ICONS = {
    "pulse": '<path d="M3 12h4l2.5-6 4 12 2.5-6H21"/>',
    "chart": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "box": '<path d="M21 8l-9-5-9 5 9 5 9-5zM3 8v8l9 5 9-5V8M12 13v8"/>',
    "cart": '<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2 3h3l2.7 12.4a2 2 0 0 0 2 1.6h7.6a2 2 0 0 0 2-1.5L22 7H6"/>',
    "users": '<circle cx="9" cy="8" r="4"/><path d="M2 21a7 7 0 0 1 14 0M17 4a4 4 0 0 1 0 8M22 21a7 7 0 0 0-4-6.3"/>',
    "spark": '<path d="M12 2l2.4 6.6L21 11l-6.6 2.4L12 20l-2.4-6.6L3 11l6.6-2.4z"/>',
    "doc": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8M8 17h5"/>',
    "mic": '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v4M8 22h8"/>',
    "pill": '<path d="M10.5 20.5a5 5 0 0 1-7-7l6-6a5 5 0 0 1 7 7z"/><path d="M8.5 8.5l7 7"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/>',
    "truck": '<path d="M1 3h15v13H1zM16 8h4l3 3v5h-7"/><circle cx="5.5" cy="18.5" r="2.5"/><circle cx="18.5" cy="18.5" r="2.5"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "lock": '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    "db": '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
}


def icon(name: str, color: str = "currentColor") -> str:
    return (f'<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round">{ICONS[name]}</svg>')


def inject() -> None:
    """Aplica el CSS global y registra la plantilla de Plotly de la marca."""
    st.markdown(CSS, unsafe_allow_html=True)
    axis = dict(gridcolor=GRID, linecolor="#474747", zeroline=False, tickfont=dict(color=INK_2, size=12),
                title=dict(font=dict(color=INK_2, size=12)))
    pio.templates["pymepulse"] = go.layout.Template(layout=dict(
        font=dict(family="Plus Jakarta Sans, system-ui, sans-serif", color=INK, size=13), colorway=PALETTE,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", hovermode="closest",
        hoverlabel=dict(bgcolor="#0A1428", bordercolor="#2276E9", font=dict(color=INK, size=13)),
        margin=dict(l=8, r=8, t=16, b=8), xaxis=dict(axis, showgrid=False), yaxis=axis,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(color=INK_2)),
        bargap=0.28, transition=dict(duration=500, easing="cubic-in-out")))
    pio.templates.default = "pymepulse"


def _esc(text) -> str:
    return html.escape(str(text))


def brand(name: str, tagline: str) -> None:
    st.sidebar.markdown(
        f'<div class="brand"><div class="logo" style="overflow:hidden">{logo_html()}</div>'
        f'<div><div class="name">{_esc(name)}</div><div class="sub">{_esc(tagline)}</div></div></div>',
        unsafe_allow_html=True)


def side_card(html_body: str) -> None:
    st.sidebar.markdown(f'<div class="side-card">{html_body}</div>', unsafe_allow_html=True)


def _hero_image() -> str | None:
    for ext in ("jpg", "jpeg", "png", "webp"):
        path = ASSETS / f"hero.{ext}"
        if path.exists():
            mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
            return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"
    return None


HERO_VIDEO = Path(__file__).resolve().parent / "static" / "hero.mp4"


def hero(title_html: str, subtitle: str = "", badge: str = "", chips=()) -> None:
    """`title_html` admite <span class="grad">…</span> para el texto con degradado.

    Si existe ui/static/hero.mp4 se reproduce de fondo (silenciado, en bucle). Streamlit lo sirve en
    app/static/hero.mp4 gracias a `server.enableStaticServing` en .streamlit/config.toml.
    """
    img = _hero_image()
    style = f"background-image:linear-gradient(120deg,rgba(0,0,0,.9),rgba(0,24,72,.55)),url({img});" if img else ""
    badge_html = f'<div class="badge"><span class="dot"></span>{_esc(badge)}</div>' if badge else ""
    chips_html = "".join(f'<span class="chip">{_esc(c)}</span>' for c in chips)
    if HERO_VIDEO.exists():
        background, classes = ('<video class="hero-video" src="app/static/hero.mp4" autoplay muted loop playsinline '
                               'disablepictureinpicture aria-hidden="true"></video>'), "hero has-video"
    else:
        background = '<div class="orb a"></div><div class="orb b"></div><div class="orb c"></div>'
        classes = "hero img" if img else "hero"
    st.markdown(
        f'<div class="{classes}" style="{style}">{background}'
        + "".join(f'<span class="star" style="left:{x}%;top:{y}%;animation-delay:{d}s"></span>'
                  for x, y, d in ((12, 18, 0), (28, 78, 1.2), (47, 12, .6), (63, 70, 2), (82, 40, 1.6), (91, 82, .3), (55, 45, 2.4)))
        + f'{badge_html}<h1>{title_html}</h1>' + (f'<p>{_esc(subtitle)}</p>' if subtitle else "")
        + f'{f"<div class=chips>{chips_html}</div>" if chips else ""}</div>',
        unsafe_allow_html=True)


def ticker(items) -> None:
    """Cinta en movimiento. `items` son fragmentos HTML ya escapados."""
    if not items:
        return
    row = "".join(f'<div class="item">{it}</div>' for it in items)
    st.markdown(f'<div class="ticker"><div class="track">{row}{row}</div></div>', unsafe_allow_html=True)


def section(title: str, subtitle: str = "", eyebrow: str = "") -> None:
    eb = f'<div class="eyebrow">{_esc(eyebrow)}</div>' if eyebrow else ""
    sub = f"<p>{_esc(subtitle)}</p>" if subtitle else ""
    st.markdown(f'<div class="sec">{eb}<h2>{_esc(title)}</h2>{sub}<div class="bar"></div></div>', unsafe_allow_html=True)


def panel_title(title: str, subtitle: str = "") -> None:
    sub = f'<div class="panel-sub">{_esc(subtitle)}</div>' if subtitle else ""
    st.markdown(f'<div class="panel-title">{_esc(title)}</div>{sub}', unsafe_allow_html=True)


def kpi_row(items) -> None:
    """items: lista de (etiqueta, valor, subtítulo)."""
    cards = "".join(
        f'<div class="kpi" style="--c:{ACCENTS[i % len(ACCENTS)]};animation-delay:{i * 0.07}s">'
        f'<div class="lab">{_esc(lab)}</div><div class="val">{_esc(val)}</div><div class="sub">{_esc(sub)}</div></div>'
        for i, (lab, val, sub) in enumerate(items))
    st.markdown(f'<div class="grid">{cards}</div>', unsafe_allow_html=True)


def feature_card(i: int, ico: str, title: str, text: str) -> None:
    st.markdown(
        f'<div class="card" style="animation-delay:{i * 0.08}s">'
        f'<div class="ico" style="background:linear-gradient(135deg,{ACCENTS[i % 6]},{ACCENTS[(i + 1) % 6]})">{icon(ico, "#fff")}</div>'
        f'<h3>{_esc(title)}</h3><p>{_esc(text)}</p></div>', unsafe_allow_html=True)


FEED_ICONS = {"sale": "cart", "low": "box", "order": "spark"}


def activity_feed(items) -> None:
    """items: lista de (tipo, texto, detalle) con tipo en sale | low | order."""
    rows = "".join(
        f'<div class="it {k}" style="animation-delay:{i * 0.08}s"><div class="ic">{icon(FEED_ICONS[k], "#fff")}</div>'
        f'<div class="tx">{_esc(t)}<small>{_esc(s)}</small></div></div>' for i, (k, t, s) in enumerate(items))
    st.markdown(f'<div class="feed">{rows}</div>', unsafe_allow_html=True)


MUSIC = """<style>
body{margin:0;background:transparent;font-family:'Segoe UI',system-ui,sans-serif}
button{width:100%;display:flex;align-items:center;gap:10px;padding:10px 14px;border-radius:14px;cursor:pointer;
 background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);color:#E2E8F0;font-weight:600;font-size:13px;transition:.25s}
button:hover{background:rgba(255,255,255,.15);transform:translateY(-1px)}
button.on{background:linear-gradient(120deg,#1456DC,#2276E9);border-color:transparent;color:#fff}
.eq{display:flex;gap:2px;align-items:flex-end;height:14px}.eq i{width:3px;height:4px;background:currentColor;border-radius:2px}
.on .eq i{animation:eq .9s ease-in-out infinite}.on .eq i:nth-child(2){animation-delay:.2s}.on .eq i:nth-child(3){animation-delay:.4s}
.on .eq i:nth-child(4){animation-delay:.1s}@keyframes eq{0%,100%{height:4px}50%{height:14px}}
</style>
<button id="b"><span class="eq"><i></i><i></i><i></i><i></i></span><span id="l">Música ambiente: apagada</span></button>
<script>
// Música generada en el navegador con Web Audio (acordes suaves + campanitas). Sin archivos ni derechos de autor.
const C=[[220,277.18,329.63,415.3],[196,246.94,293.66,369.99],[174.61,220,261.63,329.63],[196,246.94,293.66,392]];
let ctx,out,timer,on=false,k=0;
function tone(f,t,d,v,type){const o=ctx.createOscillator(),g=ctx.createGain();o.type=type;o.frequency.value=f;
 g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(v,t+(type==='sine'?1.6:.02));
 g.gain.exponentialRampToValueAtTime(.0001,t+d);o.connect(g);g.connect(out);o.start(t);o.stop(t+d+.1);}
function step(){const t=ctx.currentTime,ch=C[k++%4];ch.forEach(f=>{tone(f,t,7,.035,'sine');tone(f/2,t,7,.02,'triangle');});
 for(let j=0;j<2;j++)tone(ch[Math.floor(Math.random()*4)]*2,t+1.5+Math.random()*3.5,2.5,.025,'sine');}
b.onclick=()=>{if(!ctx){ctx=new AudioContext();out=ctx.createBiquadFilter();out.type='lowpass';out.frequency.value=1500;
 const m=ctx.createGain();m.gain.value=.9;out.connect(m);m.connect(ctx.destination);}
 on=!on;if(on){ctx.resume();step();timer=setInterval(step,6000);}else{clearInterval(timer);ctx.suspend();}
 b.className=on?'on':'';l.textContent='Música ambiente: '+(on?'sonando':'apagada');};
</script>"""


AMBIENT = "Ambiente (generada)"
AUDIO_EXT = {".mp3", ".m4a", ".ogg", ".wav"}


def music_player(music_dir: Path) -> None:
    """Reproductor: música ambiente generada o las canciones que el usuario ponga en `music/`."""
    songs = sorted(p for p in music_dir.glob("*") if p.suffix.lower() in AUDIO_EXT) if music_dir.exists() else []
    choice = st.sidebar.selectbox("Música", [AMBIENT, *songs], key="song",
                                  format_func=lambda p: p if isinstance(p, str) else p.stem)
    if choice == AMBIENT:
        st.sidebar.iframe(MUSIC, height=50)
    else:
        st.sidebar.audio(str(choice), autoplay=True)
    if not songs:
        st.sidebar.caption("Agrega tus canciones en la carpeta music/")


def qr(url: str, caption: str) -> None:
    import segno

    svg = segno.make(url, error="m").svg_inline(scale=4, dark="#0B1020", border=1)
    st.markdown(f'<div class="qr">{svg}<small>{_esc(caption)}</small></div>', unsafe_allow_html=True)


def feature_cards(items) -> None:
    """items: lista de (icono, título, descripción)."""
    cards = "".join(
        f'<div class="card" style="animation-delay:{i * 0.08}s">'
        f'<div class="ico" style="background:linear-gradient(135deg,{ACCENTS[i % 6]},{ACCENTS[(i + 1) % 6]})">{icon(ico, "#fff")}</div>'
        f'<h3>{_esc(t)}</h3><p>{_esc(d)}</p></div>'
        for i, (ico, t, d) in enumerate(items))
    st.markdown(f'<div class="grid">{cards}</div>', unsafe_allow_html=True)


def receipt(title: str, meta: str, lines, total: str) -> None:
    """lines: lista de (producto, cantidad, subtotal ya formateado)."""
    rows = "".join(
        f'<div class="row" style="animation-delay:{i * 0.04}s"><span>{_esc(p)} <span class="q">× {q}</span></span>'
        f'<span>{_esc(s)}</span></div>' for i, (p, q, s) in enumerate(lines))
    st.markdown(
        f'<div class="receipt"><h4>{_esc(title)}</h4><div class="meta">{_esc(meta)}</div>{rows}'
        f'<div class="total"><span>Total</span><span>{_esc(total)}</span></div></div>',
        unsafe_allow_html=True)


def empty_state(title: str, text: str) -> None:
    st.markdown(f'<div class="empty"><b>{_esc(title)}</b>{_esc(text)}</div>', unsafe_allow_html=True)


def code_line(text: str) -> None:
    st.markdown(f'<div class="dbfile">{_esc(text)}</div>', unsafe_allow_html=True)


# ── Marca, intro e inicio de sesión ──────────────────────────────────────
def _asset_uri(stem: str) -> str | None:
    for ext, mime in (("png", "png"), ("jpg", "jpeg"), ("jpeg", "jpeg"), ("webp", "webp"), ("svg", "svg+xml")):
        path = ASSETS / f"{stem}.{ext}"
        if path.exists():
            return f"data:image/{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"
    return None


def logo_html(fallback_icon: str = "pill") -> str:
    """El logo del usuario (ui/assets/logo.png) si existe; si no, un ícono de cápsula."""
    uri = _asset_uri("logo_local") or _asset_uri("logo")  # logo_local: solo en esta PC (no se publica)
    return f'<img src="{uri}" alt="logo">' if uri else icon(fallback_icon, "#fff")


# GIF de carga (ui/static/cargando.gif, solo local): se sirve como archivo estático para no reenviarlo en cada recarga.
LOADING_GIF = Path(__file__).resolve().parent / "static" / "cargando.gif"
LOADING_CSS = """<style>
.splash.walk { animation-duration:3.4s; }
.splash .gif { width:min(420px, 80vw); border-radius:18px; margin:0 auto 16px; display:block;
  box-shadow:0 0 60px rgba(34,118,233,.55); border:1px solid rgba(76,155,255,.45); }
.splash .dots::after { content:""; animation:fvdots 1.2s steps(4) infinite; }
@keyframes fvdots { 0% { content:"" } 25% { content:"." } 50% { content:".." } 75% { content:"..." } }
.fv-load { position:fixed; left:50%; top:14px; transform:translate(-50%,-12px); z-index:1000000; display:flex;
  align-items:center; gap:10px; padding:6px 14px 6px 6px; border-radius:16px; background:rgba(0,0,0,.88);
  border:1px solid rgba(76,155,255,.45); color:#EAF2FF; font-size:.82rem; font-weight:700; pointer-events:none;
  opacity:0; visibility:hidden; transition:opacity .25s, transform .25s, visibility 0s .25s; }
.fv-load img { width:92px; height:41px; object-fit:cover; border-radius:10px; }
body:has([data-testid="stStatusWidgetRunningIcon"], [data-testid="stStatusWidgetRunningManIcon"]) .fv-load {
  opacity:1; visibility:visible; transform:translate(-50%,0); transition:opacity .25s .35s, transform .25s .35s; }
/* Con «animaciones desactivadas» en Windows el resto de la app no se anima, pero la pantalla de carga sí debe
   verse (y quitarse sola), porque es lo que avisa que la app está cargando. */
@media (prefers-reduced-motion: reduce) {
  .splash.walk { display:grid !important; animation:splashOut 3.4s ease forwards !important; }
  .splash.walk .dots::after { animation:fvdots 1.2s steps(4) infinite !important; }
}
</style>"""


def loading_indicator() -> None:
    """Pingüinos caminando arriba de la pantalla mientras la app procesa (si existe el GIF)."""
    if LOADING_GIF.exists():
        st.markdown(f'{LOADING_CSS}<div class="fv-load" aria-hidden="true"><img src="app/static/cargando.gif" alt="">'
                    f'<span class="dots">Cargando</span></div>', unsafe_allow_html=True)


def splash(name: str, tagline: str) -> None:
    """Intro al abrir la app. No bloquea clics (pointer-events: none) y desaparece sola."""
    if LOADING_GIF.exists():   # pantalla de carga con los pingüinos caminando
        st.markdown(f'{LOADING_CSS}<div class="splash walk"><div><img class="gif" src="app/static/cargando.gif" '
                    f'alt="Cargando"><div class="tt">{_esc(name)}</div><div class="st"><span class="dots">'
                    f'Cargando</span></div></div></div>', unsafe_allow_html=True)
        return
    st.markdown(f'<div class="splash"><div><div class="lg">{logo_html()}</div><div class="tt">{_esc(name)}</div>'
                f'<div class="st">{_esc(tagline)}</div></div></div>', unsafe_allow_html=True)


def login_art(name: str, tagline: str) -> None:
    crosses = "".join(f'<span class="cross" style="left:{x}%;top:{y}%;font-size:{s}px;animation-delay:{d}s">+</span>'
                      for x, y, s, d in ((78, 8, 120, 0), (62, 62, 70, -3), (88, 74, 46, -5), (8, 82, 60, -2), (40, 30, 34, -6)))
    feats = "".join(f'<div class="feat"><span>{icon(i, "#fff")}</span>{_esc(t)}</div>' for i, t in (
        ("mic", "Pregunta con tu voz: la app busca por ti"),
        ("clock", "Control de lotes y fechas de vencimiento"),
        ("shield", "Ventas seguras con control de recetas"),
        ("chart", "Pronóstico de demanda con machine learning")))
    st.markdown(f'<div class="login-art">{crosses}<div class="logo">{logo_html()}</div>'
                f'<h1>{_esc(name)}</h1><p>{_esc(tagline)}. Inventario, ventas y clientes de tu farmacia, '
                f'al alcance de una pregunta.</p>{feats}</div>', unsafe_allow_html=True)


BUBBLE_CSS = """<style>
.gj { position:fixed; left:18px; bottom:20px; z-index:998; display:flex; align-items:center; pointer-events:none;
  max-width:min(500px, calc(100vw - 340px));
  animation:gjin .55s cubic-bezier(.22,1,.36,1) var(--gj-in, 0s) both, gjout .6s ease calc(var(--gj-in, 0s) + var(--gj-hide, 12s)) forwards; }
.gj.bye { animation:gjout .5s ease forwards !important; }
.gj .av { position:relative; z-index:3; flex:none; width:62px; height:62px; border-radius:50%; overflow:hidden; background:#fff;
  border:4px solid #4a4a4a; box-shadow:0 0 0 3px #111, inset 0 0 0 2px #777, 0 10px 26px rgba(0,0,0,.6); }
.gj .av img { width:100%; height:100%; object-fit:cover; object-position:50% 42%; transform:scale(1.55); transform-origin:50% 44%; }
.gj .av.fallback { display:grid; place-items:center; background:#1456DC; color:#fff; font-weight:800; font-size:1.6rem; }
.gj .bx { position:relative; min-width:0; flex:1 1 auto; margin-left:-12px; filter:drop-shadow(0 10px 22px rgba(0,0,0,.55)); }
.gj .under { position:absolute; left:24px; right:-10px; top:10px; bottom:-7px; background:linear-gradient(#9a9a9a,#5e5e5e);
  clip-path:polygon(0 0, 100% 0, 100% 100%, 0 100%, 0 0); clip-path:polygon(0 30%, 92% 30%, 100% 100%, 4% 100%); }
.gj .bar { position:relative; padding:8px 34px 9px 22px; color:#F4F4F4; font-size:.8rem; line-height:1.25; font-weight:600;
  background:linear-gradient(180deg,#262626 0%,#070707 55%,#000 100%); clip-path:polygon(0 0, 100% 0, 93% 100%, 0 100%);
  border-top:2px solid #3a3a3a; }
.gj .bar::before { content:""; position:absolute; right:40px; top:0; width:48px; height:11px;
  background:repeating-linear-gradient(115deg, rgba(255,255,255,.28) 0 6px, transparent 6px 14px); }
.gj .bar small { display:block; font-size:.6rem; letter-spacing:.14em; text-transform:uppercase; color:#7FB8FF; font-weight:800; }
.gj .bar span { display:block; animation:gjtext .9s ease .25s both; }
@keyframes gjin { from { opacity:0; transform:translateX(-40px) scale(.96) } to { opacity:1; transform:none } }
@keyframes gjout { to { opacity:0; transform:translateY(16px) } }
@keyframes gjtext { from { opacity:0; clip-path:inset(0 100% 0 0) } to { opacity:1; clip-path:inset(0 0 0 0) } }
@media (max-width:760px) { .gj { left:10px; right:10px; bottom:96px; max-width:none; } .gj .av { width:54px; height:54px; } }
@media (prefers-reduced-motion: reduce) { .gj, .gj .bar span { animation:gjout .6s ease calc(var(--gj-in, 0s) + var(--gj-hide, 12s)) forwards !important; } }
</style>"""


def speech_bubble(text: str, name: str = "Asistente", limit: int = 320, delay: float = 0) -> None:
    """Personaje en la esquina que «dice» la respuesta dentro de un globo (ui/assets/penguin.jpg si existe)."""
    uri = _asset_uri("penguin")
    avatar = (f'<div class="av"><img src="{uri}" alt="Asistente"></div>' if uri
              else f'<div class="av fallback">{logo_html()}</div>')
    short = text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"
    # Se quita sola cuando termina de leerse la respuesta (voice.speak añade .bye); si no se lee en voz alta,
    # se quita tras el tiempo que tomaría leerla. La siguiente respuesta crea un globo nuevo.
    hide = 4 + len(text) * 0.09
    nonce = time.time_ns()  # globo nuevo en cada respuesta, aunque el texto se repita
    st.markdown(f'{BUBBLE_CSS}<div class="gj" data-n="{nonce}" style="--gj-hide:{hide:.1f}s;--gj-in:{delay:.1f}s" role="status" aria-live="polite">{avatar}<div class="bx"><div class="under"></div>'
                f'<div class="bar"><small>{_esc(name)}</small><span>{_esc(short)}</span></div></div></div>',
                unsafe_allow_html=True)
