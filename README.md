<p align="center"><img src="docs/logo.jpg" alt="Logo de Penguin Logistics" width="120"></p>

<h1 align="center">Penguin Logistics</h1>
<p align="center"><b>Sistema de gestión para farmacias con asistente de voz</b><br>
Proyecto final · Programación Computacional III · Universidad Gerardo Barrios · Grupo A2</p>

**Integrantes**

| Nombre | Carnet | Rol |
|---|---|---|
| Kevin Alberto Portillo Chávez | SMSS023125 | Desarrollador: arquitectura, base de datos, asistente de voz, interfaz, pruebas y documentación |

Docente: Wilian Montes

**Descripción**

En muchas farmacias y empresas el personal pierde tiempo escribiendo y buscando a mano lo que necesita: cuánto queda de un
medicamento, qué lotes están por vencer o cuánto se vendió hoy. **Penguin Logistics** resuelve eso con un asistente de voz: la
persona pulsa el micrófono, dice lo que necesita («¿cuánto acetaminofén queda?», «¿qué vence este mes?», «algo para la
fiebre») y la aplicación busca al instante en el inventario, las ventas y los clientes, y responde en pantalla y en voz alta.

Además administra todo lo que una farmacia necesita:

| Módulo | Qué hace |
|---|---|
| Inicio de sesión | Usuarios con rol (administrador o cajero) y contraseñas cifradas con PBKDF2 |
| Asistente de voz | Micrófono → texto → búsqueda inteligente: existencias, precios, lotes, vencimientos, ventas, síntomas, clientes y proveedores |
| Micrófono permanente | Se activa solo al entrar: «abrir inventario», «ir a ventas» o cualquier pregunta, sin tocar nada |
| Ficha del medicamento | Para qué sirve, cómo tomarlo, efectos posibles, recomendaciones, uso médico, equivalentes y **ubicación en la farmacia** (pasillo, estante y nivel, con mapa) |
| Inventario | Catálogo de 1500 medicamentos, lotes con fecha de vencimiento, alertas de vencidos, por vencer y stock bajo |
| Ventas | Punto de venta que despacha primero el lote que vence antes (FEFO) y exige número de receta cuando corresponde |
| Clientes y proveedores | Registro con validación (también por voz: «crear cliente Ana López teléfono 7777 8888»), historial de compras y laboratorios que abastecen |
| Panel | Ingresos, utilidad, medicamentos estrella, categorías y horas pico |
| Pronóstico | Machine learning (regresión Ridge) que predice la demanda y sugiere la orden de compra |
| Reportes | PDF de gestión generado automáticamente |
| Base de datos | Explorador de la base SQLite con consultas de solo lectura |

**Librerías y versiones**

| Librería | Versión | Para qué se usa |
|---|---|---|
| Python | 3.12 o superior | Lenguaje principal |
| streamlit | 1.67.0 | Interfaz web, micrófono (`st.audio_input`) y navegación |
| pandas | 3.1.1 | Consultas y análisis de datos |
| numpy | 2.5.5 | Cálculo numérico y datos de demostración |
| scikit-learn | 1.9.1 | Modelo de pronóstico de demanda |
| plotly | 7.2.0 | Gráficas interactivas |
| reportlab | 5.1.2 | Generación de reportes PDF |
| SpeechRecognition | 3.18.0 | Conversión de voz a texto |
| audioop-lts | 0.2.2 | Soporte de audio para Python 3.13+ |
| segno | 1.6.6 | Códigos QR |
| sqlite3 | incluida en Python | Base de datos |

**Instalación**

1. Instala [Python 3.12 o superior](https://www.python.org/downloads/) y [Git](https://git-scm.com/downloads).
2. Clona el repositorio y entra a la carpeta:
   ```bash
   git clone https://github.com/kalberto279-lgtm/FarmaVoz.git
   cd FarmaVoz
   ```
3. Crea y activa el entorno virtual:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Windows
   source .venv/bin/activate       # macOS / Linux
   ```
4. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
5. Ejecuta la aplicación:
   ```bash
   streamlit run ui/streamlit_app.py
   ```
6. Se abre en el navegador en `http://localhost:8501`. En Windows también puedes abrirla con doble clic en `Iniciar_FarmaVoz.bat`. Ingresa con uno de estos usuarios:

   | Usuario | Contraseña | Rol |
   |---|---|---|
   | lappland | texas | Administrador (todas las secciones) |
   | admin | admin123 | Administrador de demostración |
   | cajero | cajero123 | Cajero (inicio, asistente, inventario, ventas y clientes) |

La base de datos `data/farmavoz.db` ya viene con 1500 medicamentos (49 principios activos), 2263 lotes, 10 clientes, 4 proveedores y 120 días de ventas.
Para regenerarla: `python scripts/seed_demo.py`.

**Cómo usar el asistente de voz**

1. Al iniciar sesión, el micrófono de la barra lateral se activa solo (la primera vez el navegador pide permiso: pulsa **Permitir**).
2. Di un comando como «abrir inventario» o «ir a ventas», o una pregunta como «¿cuánto acetaminofén queda?». También puedes usar el micrófono de la sección **Asistente de voz**.
3. Penguin Logistics muestra y lee la respuesta. También puedes escribir la petición o tocar un ejemplo.

El reconocimiento de voz necesita internet; la búsqueda funciona sin conexión. Funciona mejor en Chrome o Edge.

**Pruebas**

```bash
python -m unittest discover -s tests -v
```

24 pruebas automáticas cubren validaciones, inicio de sesión, lotes y vencimientos, despacho FEFO, control de recetas,
atomicidad de ventas, el asistente (16 frases distintas), analítica, pronóstico, explorador SQL y PDF. GitHub Actions las
ejecuta en cada push.

**Estructura**

```
app/              lógica de negocio (no depende de la interfaz)
  services/       auth · inventory · sales · customers · assistant · speech · analytics · forecast · reports · explorer · seed
  db.py           esquema SQLite
ui/               interfaz Streamlit y tema visual (ui/assets: logo e imágenes)
data/             base de datos farmavoz.db
docs/             informe PDF, manual de usuario, arquitectura y capturas
tests/            pruebas automáticas
scripts/          carga de datos demo y generación del informe
```

**Documentación**

[Informe del segundo avance (PDF)](docs/Informe_FarmaVoz.pdf) · [Manual de usuario](docs/MANUAL_USUARIO.md) · [Arquitectura y decisiones](docs/ARQUITECTURA.md)
