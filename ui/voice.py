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
    <span class="dot"></span><span id="fv-label">Activar micrófono</span>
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
.fv-mic .live { min-height: 16px; margin-top: 6px; font-size: 12px; color: #99F6E4; font-style: italic; }
@keyframes fvpulse { 0% { box-shadow: 0 0 0 0 rgba(52,211,153,.7) } 70% { box-shadow: 0 0 0 9px rgba(52,211,153,0) } 100% { box-shadow: 0 0 0 0 rgba(52,211,153,0) } }
@media (prefers-reduced-motion: reduce) { .fv-mic button.on .dot { animation: none; } }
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
  w.__fvUi = { btn, label, live }

  const SR = w.SpeechRecognition || w.webkitSpeechRecognition
  const paint = (msg) => {
    const ui = w.__fvUi
    ui.btn.classList.toggle("on", !!w.__fvOn)
    ui.label.textContent = w.__fvOn ? "Escuchando… (toca para pausar)" : "Activar micrófono"
    if (msg !== undefined) ui.live.textContent = msg
  }
  if (!SR) { btn.disabled = true; label.textContent = "Micrófono no disponible"; live.textContent = "Usa Chrome o Edge."; return }

  if (!w.__fvRec) {
    const rec = new SR()
    rec.lang = data?.lang || "es-ES"
    rec.continuous = true
    rec.interimResults = true
    rec.onresult = (ev) => {
      // No escucharse a sí misma: __fvSpeaking guarda hasta cuándo (ms) se está leyendo una respuesta.
      if (w.__fvSpeaking && Date.now() < w.__fvSpeaking) return
      let interim = ""
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        const r = ev.results[i]
        const text = r[0].transcript.trim()
        if (r.isFinal && text) { paint("«" + text + "»"); w.__fvSend("heard", text + " #" + Date.now()) }
        else interim += text
      }
      if (interim) paint(interim + "…")
    }
    rec.onerror = (e) => {
      if (e.error === "not-allowed" || e.error === "service-not-allowed") {
        w.__fvOn = false; paint("Permite el micrófono en el candado de la barra de direcciones.")
      } else if (e.error === "network") { paint("Sin internet: el reconocimiento de voz no funciona.") }
      // "no-speech" y "aborted" son normales: onend lo vuelve a encender.
    }
    rec.onstart = () => { w.__fvLive = true }
    rec.onend = () => {
      w.__fvLive = false
      if (w.__fvOn) setTimeout(() => { try { rec.start() } catch (_) {} }, 250)   // Chrome lo apaga tras silencios
      else paint()
    }
    w.__fvRec = rec
    w.__fvStart = () => { w.__fvOn = true; try { rec.start() } catch (_) {}; paint("") }
    w.__fvStop = () => { w.__fvOn = false; try { rec.stop() } catch (_) {}; paint("Micrófono en pausa.") }
    // Vigilante: si el navegador cortó el reconocimiento y no se reanudó, lo vuelve a encender.
    setInterval(() => { if (w.__fvOn && !w.__fvLive && !document.hidden) { try { rec.start() } catch (_) {} } }, 3000)
    document.addEventListener("visibilitychange", () => {
      if (!document.hidden && w.__fvOn && !w.__fvLive) { try { rec.start() } catch (_) {} }
    })
    if (data?.auto && localStorage.getItem("fvMicOff") !== "1") w.__fvStart()   // activación automática
  }
  btn.onclick = () => {
    if (w.__fvOn) { localStorage.setItem("fvMicOff", "1"); w.__fvStop() }
    else { localStorage.removeItem("fvMicOff"); w.__fvStart() }
  }
  paint()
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


def speak(answer_text: str, key: str, label: str = "Escuchar respuesta"):
    """Lee la respuesta en voz alta con la síntesis de voz del navegador."""
    safe = answer_text.replace("\\", " ").replace("`", " ").replace("$", " dólares ").replace("\n", " ")
    st.iframe(f"""<style>body{{margin:0;font-family:system-ui}}button{{border:1px solid #4C9BFF;background:#0A1630;color:#EAF2FF;
font-weight:700;border-radius:12px;padding:8px 14px;cursor:pointer}}</style>
<button id="b">{label}</button><script>
const t=`{safe}`;const mute=v=>{{try{{parent.__fvSpeaking=v?Date.now()+t.length*90+3000:0}}catch(e){{}}}};function say(){{speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(t);u.lang='es-ES';u.rate=1.02;u.onstart=()=>mute(true);u.onend=u.onerror=()=>setTimeout(()=>mute(false),400);speechSynthesis.speak(u);}}
b.onclick=say; try{{say();}}catch(e){{}} // {key}
</script>""", height=46)
