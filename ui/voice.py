"""Micrófono permanente (Streamlit Custom Components v2 + Web Speech API del navegador).

Escucha de forma continua mientras está activado y envía cada frase reconocida a Python como
un evento (`heard`). Se activa solo al abrir la app si el navegador ya dio permiso al micrófono;
si no, muestra un botón para activarlo (los navegadores exigen un clic la primera vez).
Ignora lo que se escucha mientras la app está leyendo una respuesta en voz alta.
Requiere Chrome o Edge.
"""
from collections.abc import Callable

import streamlit as st

_HTML = """
<div class="fv-mic">
  <button id="fv-btn" type="button" aria-label="Activar o pausar el micrófono">
    <span class="dot"></span><span id="fv-label">Micrófono desactivado · toca para activar</span>
  </button>
  <div id="fv-live" class="live" aria-live="polite"></div>
</div>
"""

_CSS = """
.fv-mic { font-family: inherit; }
.fv-mic button { width: 100%; display: flex; align-items: center; gap: 10px; padding: 10px 14px; border-radius: 14px;
  cursor: pointer; font-weight: 700; font-size: 13px; color: #E2E8F0; background: rgba(255,255,255,.08);
  border: 1px solid rgba(255,255,255,.16); transition: background .25s, transform .25s; }
.fv-mic button:hover { transform: translateY(-1px); background: rgba(255,255,255,.15); }
.fv-mic button.on { background: linear-gradient(120deg,#1456DC,#2276E9); border-color: transparent; color: #fff; }
.fv-mic .dot { width: 10px; height: 10px; border-radius: 50%; background: #94A3B8; flex: none; }
.fv-mic button.on .dot { background: #34D399; animation: fvpulse 1.6s infinite; }
.fv-mic button.wait { border-color: #F7C35B; color: #F7C35B; }
.fv-mic button.wait .dot { background: #F7C35B; animation: fvblink 1s infinite; }
@keyframes fvblink { 50% { opacity: .25 } }
.fv-mic .live { min-height: 16px; margin-top: 6px; font-size: 12px; color: #99F6E4; font-style: italic; }
@keyframes fvpulse { 0% { box-shadow: 0 0 0 0 rgba(52,211,153,.7) } 70% { box-shadow: 0 0 0 9px rgba(52,211,153,0) } 100% { box-shadow: 0 0 0 0 rgba(52,211,153,0) } }
@media (prefers-reduced-motion: reduce) { .fv-mic button.on .dot, .fv-mic button.wait .dot { animation: none; } }
"""

_JS = """
export default function (component) {
  const { data, parentElement, setTriggerValue } = component
  const btn = parentElement.querySelector("#fv-btn")
  const label = parentElement.querySelector("#fv-label")
  const live = parentElement.querySelector("#fv-live")
  if (!btn) return
  const w = window
  w.__fvSend = setTriggerValue            // siempre la función del render más reciente
  // Todos los botones visibles (Streamlit puede volver a dibujar el componente): se pintan todos.
  w.__fvUis = (w.__fvUis || []).filter((u) => u.btn.isConnected && u.btn !== btn)
  w.__fvUis.push({ btn, label, live })

  const SR = w.SpeechRecognition || w.webkitSpeechRecognition
  if (!SR) { btn.disabled = true; label.textContent = "Micrófono no disponible"; live.textContent = "Usa Chrome o Edge."; return }

  if (!w.__fvInit) {
    w.__fvInit = true
    const now = () => Date.now()
    const speaking = () => !!w.__fvSpeaking && now() < w.__fvSpeaking
    // Estado REAL, no lo que se pidió:
    //   off   = apagado            wait = pedido, pero el navegador aún no escucha
    //   on    = el navegador confirmó que escucha     talk = la app está hablando (no se escucha a sí misma)
    const state = () => (!w.__fvOn ? "off" : !w.__fvLive ? "wait" : speaking() ? "talk" : "on")
    const TEXT = { on: "Micrófono activado · toca para pausar", wait: "Conectando el micrófono…",
                   talk: "Respondiendo… el micrófono espera", off: "Micrófono desactivado · toca para activar" }
    w.__fvPaint = (msg) => {
      const s = state()
      w.__fvUis = w.__fvUis.filter((u) => u.btn.isConnected)
      for (const ui of w.__fvUis) {
        ui.btn.classList.toggle("on", s === "on" || s === "talk")
        ui.btn.classList.toggle("wait", s === "wait")
        ui.btn.setAttribute("aria-pressed", s === "off" ? "false" : "true")
        if (ui.label.textContent !== TEXT[s]) ui.label.textContent = TEXT[s]
        if (msg !== undefined) ui.live.textContent = msg
      }
    }

    const rec = new SR()
    rec.lang = data?.lang || "es-ES"
    rec.continuous = true
    rec.interimResults = true
    w.__fvLast = now()
    w.__fvTry = 0
    const tryStart = () => { w.__fvTry = now(); try { rec.start() } catch (_) {} }
    rec.onstart = () => { w.__fvLive = true; w.__fvLast = now(); w.__fvPaint("") }
    rec.onresult = (ev) => {
      w.__fvLast = now()
      if (speaking()) return                // no escucharse a sí misma
      let interim = ""
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        const r = ev.results[i]
        const text = r[0].transcript.trim()
        if (r.isFinal && text) { w.__fvPaint("«" + text + "»"); w.__fvSend("heard", text + " #" + now()) }
        else interim += text
      }
      if (interim) w.__fvPaint(interim + "…")
    }
    rec.onerror = (e) => {
      if (e.error === "not-allowed" || e.error === "service-not-allowed") {
        w.__fvOn = false; w.__fvPaint("Permite el micrófono en el candado de la barra de direcciones y vuelve a tocar.")
      } else if (e.error === "audio-capture") {
        w.__fvOn = false; w.__fvPaint("No se detecta ningún micrófono conectado.")
      } else if (e.error === "network") { w.__fvPaint("Sin internet: el reconocimiento de voz no funciona.") }
      // "no-speech" y "aborted" son normales: el vigilante lo vuelve a encender.
    }
    rec.onend = () => { w.__fvLive = false; w.__fvPaint(); if (w.__fvOn) setTimeout(tryStart, 250) }

    w.__fvStart = () => { localStorage.removeItem("fvMicOff"); w.__fvOn = true; w.__fvPaint(""); tryStart() }
    w.__fvStop = () => {
      localStorage.setItem("fvMicOff", "1"); w.__fvOn = false; w.__fvLive = false
      try { rec.abort() } catch (_) {}
      w.__fvPaint("Micrófono en pausa.")
    }
    w.__fvRestart = () => {
      localStorage.removeItem("fvMicOff"); w.__fvOn = true; w.__fvLive = false
      try { rec.abort() } catch (_) {}
      setTimeout(tryStart, 300); w.__fvPaint("")
    }
    w.__fvToggle = () => {
      const s = state()
      if (s === "off") w.__fvStart()
      else if (s === "wait") w.__fvRestart()
      else w.__fvStop()
    }
    // Vigilante (cada medio segundo): mantiene el botón fiel al estado real y repara el micrófono.
    setInterval(() => {
      if (w.__fvOn && !document.hidden) {
        if (!w.__fvLive && now() - w.__fvTry > 2500) tryStart()            // se apagó y no volvió: encender
        else if (w.__fvLive && !speaking() && now() - w.__fvLast > 25000) {  // "encendido" pero sin oír nada:
          try { rec.abort() } catch (_) {}                                   // Chrome se trabó, reiniciar
          w.__fvLast = now()
        }
      }
      w.__fvPaint()
    }, 500)
    if (data?.auto && localStorage.getItem("fvMicOff") !== "1") w.__fvStart()   // activación automática
  }
  btn.onclick = () => w.__fvToggle()
  w.__fvPaint()
}
"""

_MIC = st.components.v2.component("farmavoz_mic", html=_HTML, css=_CSS, js=_JS)


def voice_mic(*, key: str = "fv_mic", lang: str = "es-ES", auto: bool = True,
              on_heard: Callable[[], None] | None = None):
    """Monta el micrófono. La frase reconocida llega en st.session_state[key].heard (callback `on_heard`)."""
    return _MIC(key=key, data={"lang": lang, "auto": auto}, on_heard_change=on_heard or (lambda: None))


def heard_text(key: str = "fv_mic") -> str | None:
    """Texto escuchado en este rerun (sin el sello de tiempo que lo hace único)."""
    state = st.session_state.get(key)
    value = getattr(state, "heard", None) if state is not None else None
    if value is None and isinstance(state, dict):
        value = state.get("heard")
    return value.rsplit(" #", 1)[0].strip() if value else None


def speak(answer_text: str, key: str, label: str = "Escuchar respuesta", delay_ms: int = 0):
    """Lee la respuesta en voz alta con la síntesis de voz del navegador."""
    safe = answer_text.replace("\\", " ").replace("`", " ").replace("$", " dólares ").replace("\n", " ")
    st.iframe(f"""<style>body{{margin:0;font-family:system-ui}}button{{border:1px solid #4C9BFF;background:#0A1630;color:#EAF2FF;
font-weight:700;border-radius:12px;padding:8px 14px;cursor:pointer}}</style>
<button id="b">{label}</button><script>
const t=`{safe}`;const mute=v=>{{try{{parent.__fvSpeaking=v?Date.now()+Math.min(t.length*80,20000)+1500:0}}catch(e){{}}}};addEventListener('pagehide',()=>mute(false));function say(){{speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(t);u.lang='es-ES';u.rate=1.02;u.onstart=()=>mute(true);const done=bye=>{{setTimeout(()=>mute(false),400);if(bye)setTimeout(()=>{{try{{parent.document.querySelectorAll('.gj').forEach(e=>e.classList.add('bye'))}}catch(e){{}}}},700)}};u.onend=()=>done(1);u.onerror=e=>done(e.error!=='not-allowed');speechSynthesis.speak(u);}}
b.onclick=say; setTimeout(()=>{{try{{say();}}catch(e){{}}}},{int(delay_ms)}); // {key}
// Si el navegador no deja hablar sin un toque previo (not-allowed), el globo se queda con su tiempo normal.
</script>""", height=46)
