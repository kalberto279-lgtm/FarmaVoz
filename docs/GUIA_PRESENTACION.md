**Guía para presentar y defender Penguin Logistics**

Para leerla cómoda en VS Code pulsa **Ctrl + Shift + V** (vista previa). Cada enlace abre el archivo en la línea exacta:
mantén **Ctrl** y haz clic.

Formato de la evaluación: presentación de máximo **10 minutos** + **preguntas sobre el código**. Vale el 50 % del
parcial (la feria, el 40 %).

---

**1. Guion de 10 minutos**

| Tiempo | Qué decir / hacer |
|---|---|
| 0:00 – 1:00 | **Problema.** «En las farmacias el personal pierde tiempo escribiendo y buscando: cuánto queda de un medicamento, qué vence, cuánto se vendió. Penguin Logistics resuelve eso: presionas el micrófono, dices lo que necesitas y la app lo busca al instante.» |
| 1:00 – 1:30 | **Inicio de sesión.** Entra con `lappland` / `texas`. Menciona que las contraseñas se guardan cifradas y que hay roles (administrador y cajero). |
| 1:30 – 4:00 | **Demo de voz** (lo más llamativo). Di: «¿cuánto acetaminofén queda?», «¿qué vence este mes?», «ir a ventas», «crear cliente Ana López teléfono 7777 8888». Muestra que responde en voz alta. |
| 4:00 – 5:30 | **Venta con receta.** En Ventas agrega Amoxicilina, intenta cobrar sin receta (se bloquea), escribe `RX-123` y cobra. Explica FEFO: sale primero el lote que vence antes. |
| 5:30 – 6:30 | **Inventario y alertas.** Lotes por vencer y vencidos; Panel con gráficas; Pronóstico con machine learning. |
| 6:30 – 8:30 | **Arquitectura y código.** Muestra el diagrama de la sección 2 y abre 2 archivos: [sales.py](../app/services/sales.py#L16) (transacción + FEFO) y [assistant.py](../app/services/assistant.py#L150) (cómo entiende la voz). |
| 8:30 – 9:30 | **Calidad.** Ejecuta las pruebas: `.venv\Scripts\python.exe -m unittest discover -s tests` → 26 pruebas OK. Menciona GitHub Actions. |
| 9:30 – 10:00 | **Cierre.** «Penguin Logistics reduce el tiempo de consulta a segundos, evita vender medicamentos vencidos o sin receta y anticipa qué comprar.» |

Plan B si falla el micrófono o no hay internet: escribe la misma pregunta en la caja «…o escribe tu petición». La
búsqueda funciona sin internet; solo convertir voz a texto lo necesita.

---

**2. Arquitectura en una frase**

«Tres capas: la **interfaz** (Streamlit) solo muestra y recibe datos; los **servicios** tienen toda la lógica del
negocio; la **base de datos** SQLite guarda todo. La interfaz nunca toca SQL directamente.»

```
Usuario ──voz/texto──► ui/streamlit_app.py  (interfaz, Streamlit)
                            │
                            ▼
                    app/services/*.py      (lógica: inventario, ventas, asistente, pronóstico…)
                            │
                            ▼
                    app/db.py → data/farmavoz.db   (SQLite)
```

| Carpeta | Para qué |
|---|---|
| [app/](../app) | Lógica del negocio. No importa Streamlit, por eso se puede probar sin abrir la app. |
| [ui/](../ui) | Interfaz: páginas, tema visual, micrófono. |
| [tests/](../tests/test_core.py) | 26 pruebas automáticas. |
| [data/farmavoz.db](../data) | La base de datos. |
| [scripts/](../scripts) | Cargar datos de demostración y generar el informe PDF. |

---

**3. Recorrido por el código (lo que te pueden preguntar)**

**3.1 Cómo viaja una pregunta dicha en voz alta** (el flujo más importante)

1. **El micrófono escucha** — [ui/voice.py:36](../ui/voice.py#L36). Es un componente propio (Streamlit Custom
   Components v2) con JavaScript que usa la **Web Speech API** del navegador (`webkitSpeechRecognition`) en modo
   continuo. Cuando reconoce una frase, la envía a Python con `setTriggerValue("heard", texto)`.
2. **Python decide qué hacer** — [on_voice()](../ui/streamlit_app.py#L720). Si la frase es un comando de navegación
   («ir a ventas») cambia de sección con [voice_target()](../ui/streamlit_app.py#L709); si no, la manda al asistente.
3. **El asistente entiende la frase** — [ask()](../app/services/assistant.py#L140) → [_answer()](../app/services/assistant.py#L150):
   - [normalize()](../app/services/assistant.py#L57) pasa a minúsculas y quita tildes y signos («¿Cuánto?» → «cuanto»).
   - Revisa **intenciones en orden**: ayuda, crear cliente, vencidos, más vendidos, ventas, proveedores, clientes,
     medicamento concreto, por vencer, stock bajo, receta, síntoma, categoría.
   - [match_products()](../app/services/assistant.py#L81) reconoce el medicamento aunque esté mal dicho, comparando
     palabras con `difflib.SequenceMatcher` (similitud ≥ 0.8). Por eso «acetaminofem» encuentra «Acetaminofén».
4. **Consulta la base de datos** con los servicios (inventario, ventas, clientes) y devuelve un objeto
   [Answer](../app/services/assistant.py#L45) con título, texto y tabla.
5. **La interfaz lo muestra y lo lee** — [handle_query()](../ui/streamlit_app.py#L173) y [speak()](../ui/voice.py#L109),
   que usa la síntesis de voz del navegador. Mientras habla, el micrófono ignora lo que oye para no responderse a sí mismo.
6. Cada consulta se guarda en la tabla `voice_queries` (historial).

Frase para defenderlo: **«No usamos una IA de pago: el asistente funciona con reglas y vocabulario de farmacia más
coincidencia difusa. Es rápido, gratis, funciona sin internet y puedo explicar exactamente por qué responde lo que responde.»**

**3.2 Base de datos** — [app/db.py:7](../app/db.py#L7)

- Tablas: `users`, `suppliers`, `products`, `batches` (lotes), `customers`, `sales`, `sale_items`, `voice_queries`.
- Llaves foráneas (`REFERENCES`) y restricciones `CHECK` (precio > 0, cantidad ≥ 0): la base protege los datos aunque
  falle una validación.
- **Vista `product_stock`** — [db.py:86](../app/db.py#L86): el stock de un medicamento **no se guarda**, se **calcula**
  sumando los lotes no vencidos. Así un lote vencido deja de contar solo.

**3.3 Validación y errores** — [app/validators.py](../app/validators.py#L8) y [app/exceptions.py](../app/exceptions.py#L4)

- Toda entrada del usuario pasa por `require_text`, `require_number`, `require_int`, `optional_email`, `optional_phone`.
- Errores propios (`ValidationError`, `InsufficientStockError`, `PrescriptionRequiredError`, `AuthError`…) que heredan de
  `FarmaVozError`. La interfaz los atrapa en [run_safely()](../ui/streamlit_app.py#L94) y muestra un mensaje amigable en
  lugar de que la app se caiga.

**3.4 Inicio de sesión** — [app/services/auth.py](../app/services/auth.py#L15)

- La contraseña **nunca se guarda en texto**: se guarda un hash **PBKDF2-SHA256** con **sal aleatoria** y 200 000
  iteraciones ([línea 16](../app/services/auth.py#L16)).
- Al entrar se compara con `hmac.compare_digest` ([línea 42](../app/services/auth.py#L42)), que tarda lo mismo acierte o
  no (evita ataques de tiempo). El mensaje de error es el mismo si falla el usuario o la contraseña.

**3.5 Ventas: transacción atómica, FEFO y receta** — [register_sale()](../app/services/sales.py#L16)

- `with conn:` ([línea 34](../app/services/sales.py#L34)) abre una **transacción**: si algo falla a mitad (por ejemplo,
  falta stock del segundo medicamento) se hace *rollback* y no se guarda nada.
- **FEFO** (*First Expired, First Out*): recorre los lotes `ORDER BY expiry_date` ([línea 45](../app/services/sales.py#L45))
  y descuenta primero el que vence antes. Nunca usa un lote vencido.
- Si el medicamento requiere receta y no se escribió el número, lanza `PrescriptionRequiredError`.

**3.6 Inventario por lotes** — [app/services/inventory.py](../app/services/inventory.py#L78)

- [receive_batch()](../app/services/inventory.py#L78): registra una compra con lote y vencimiento (rechaza lotes vencidos).
- [expiring()](../app/services/inventory.py#L104), [expired()](../app/services/inventory.py#L110),
  [low_stock()](../app/services/inventory.py#L125): las alertas.

**3.7 Machine learning: pronóstico** — [forecast_revenue()](../app/services/forecast.py#L33)

- Modelo: **regresión Ridge** (scikit-learn) con dos tipos de variables: la **tendencia** (día 1, 2, 3…) y el **día de la
  semana** (one-hot: 7 columnas de 0/1), en [_features()](../app/services/forecast.py#L28).
- **Validación**: entrena sin los últimos 14 días y los predice ([línea 47](../app/services/forecast.py#L47)); con eso
  calcula el error **MAE** (en dólares) y **MAPE** (en %).
- **Banda de confianza ~90 %**: predicción ± 1.645 × desviación estándar del error ([línea 60](../app/services/forecast.py#L60)).
- [reorder_suggestions()](../app/services/forecast.py#L66): `pedido = venta diaria × 7 días + mínimo − stock`.

**3.8 Crear clientes por voz** — [parse_customer()](../app/services/assistant.py#L257)

- Una expresión regular ([NEW_CUSTOMER](../app/services/assistant.py#L252)) detecta «crear/registrar/agregar cliente».
- Extrae el correo (también dictado: «arroba», «punto»), los dígitos del teléfono y el nombre hasta la palabra
  «teléfono», «correo» o un número. Luego usa el mismo `add_customer` que el formulario, con sus validaciones.

**3.9 Otros**

- **Reportes PDF** — [generate_pdf_report()](../app/services/reports.py#L29) con ReportLab.
- **Explorador SQL seguro** — [run_query()](../app/services/explorer.py#L35): doble barrera, solo acepta `SELECT` y
  además activa `PRAGMA query_only` ([línea 42](../app/services/explorer.py#L42)), así SQLite rechaza cualquier escritura.
- **Voz a texto** — [transcribe()](../app/services/speech.py#L16) con la librería SpeechRecognition (para el micrófono de
  la sección Asistente).
- **Datos de demostración** — [load_demo_data()](../app/services/seed.py#L66): 36 medicamentos, lotes, clientes y 120 días
  de ventas con semilla fija (siempre los mismos datos).

**3.10 Cómo funciona Streamlit** (pregunta muy común)

- Cada vez que el usuario toca algo, Streamlit **vuelve a ejecutar el script de arriba abajo** (*rerun*).
- Lo que debe sobrevivir entre ejecuciones se guarda en `st.session_state` (usuario conectado, carrito, historial del chat).
- La conexión a la base se abre una sola vez gracias a `@st.cache_resource` ([get_db()](../ui/streamlit_app.py#L37)).
- La navegación es un diccionario de páginas ([PAGES](../ui/streamlit_app.py#L742)); los roles filtran cuáles ve cada
  usuario en [allowed_pages()](../ui/streamlit_app.py#L774).
- Si no hay sesión, se muestra la tienda para clientes (o el login, si se pulsó «Personal») y `st.stop()` corta el resto ([línea 801](../ui/streamlit_app.py#L801)).

---

**4. Preguntas probables y cómo responderlas**

| Pregunta | Respuesta corta |
|---|---|
| ¿Por qué Streamlit y no Tkinter o Django? | Permite una interfaz web completa solo con Python, ideal para datos y para demostrar en vivo; Django exigiría HTML, rutas y más código. |
| ¿Por qué SQLite? | No necesita servidor ni instalación, viene con Python y soporta llaves foráneas y transacciones. Para una farmacia pequeña es suficiente. |
| ¿Qué pasa si se va la luz a mitad de una venta? | Nada queda a medias: la venta es una transacción; o se guarda completa o no se guarda. |
| ¿Cómo evitas vender un medicamento vencido? | El stock vendible solo suma lotes no vencidos (vista `product_stock`) y la venta solo toma lotes con fecha ≥ hoy. |
| ¿Qué es FEFO? | *First Expired, First Out*: se vende primero lo que vence antes, para reducir pérdidas. |
| ¿Dónde está la IA? | En dos partes: el asistente (procesamiento de lenguaje con reglas y similitud difusa) y el pronóstico (regresión Ridge de scikit-learn). |
| ¿Por qué Ridge y no una red neuronal? | Con pocos meses de datos una red se sobreajusta; Ridge es estable, rápido y explicable. Además publicamos su error (MAPE). |
| ¿Qué significa MAPE? | Error porcentual medio: si dice 8 %, en promedio el pronóstico se equivoca un 8 % respecto a lo real. |
| ¿Cómo guardas las contraseñas? | Hash PBKDF2-SHA256 con sal aleatoria; nunca en texto plano. Ni yo puedo ver la contraseña. |
| ¿El micrófono graba todo? | No guarda audio: el navegador convierte voz a texto y solo se guarda el texto de la consulta. Se puede pausar con el botón. |
| ¿Funciona sin internet? | Todo menos convertir voz a texto. Sin internet se escribe la pregunta y el asistente responde igual. |
| ¿Cómo validas los datos? | Funciones de `validators.py` + restricciones `CHECK` en la base. Doble protección. |
| ¿Cómo sabes que funciona? | 26 pruebas automáticas con `unittest`, que GitHub Actions ejecuta en cada subida. |
| ¿Qué harías después? | Lector de código de barras, facturación electrónica, alertas por correo de vencimientos, pronóstico por medicamento. |
| ¿Qué librerías usaste y para qué? | Streamlit (interfaz), pandas (datos), scikit-learn (ML), Plotly (gráficas), ReportLab (PDF), SpeechRecognition (voz), SQLite (base). |

---

**5. Antes de la feria y de la presentación**

- [ ] Llega con la app **ya abierta** (acceso directo **Penguin Logistics** del escritorio) y sesión iniciada.
- [ ] Conéctate a internet y comprueba que el micrófono está **permitido** en Chrome (candado → Micrófono → Permitir).
- [ ] Prueba 3 frases antes de empezar.
- [ ] Ten abierta en VS Code esta guía, [sales.py](../app/services/sales.py#L16) y [assistant.py](../app/services/assistant.py#L150).
- [ ] Si alguien mueve los datos y quieres dejarlos como al principio: `.venv\Scripts\python.exe scripts\seed_demo.py`
      (ojo: borra los cambios hechos y recarga los datos de demostración).
- [ ] Ensaya el guion con cronómetro: 10 minutos se pasan rápido.
