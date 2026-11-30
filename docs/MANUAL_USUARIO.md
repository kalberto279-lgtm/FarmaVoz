**Manual de usuario — Penguin Logistics**

**Iniciar la aplicación**

En Windows, doble clic en `Iniciar_FarmaVoz.bat` (no cierres la ventana negra mientras uses la app). También puedes activar el entorno virtual y ejecutar `streamlit run ui/streamlit_app.py`. Se abre en el navegador. Verás una breve
animación de entrada y luego la pantalla de inicio de sesión.

**Tienda para clientes**

Es la pantalla que se abre al iniciar la aplicación. No pide usuario.

1. Busca escribiendo en la barra superior o **dilo en voz alta** con el micrófono de la esquina inferior derecha:
   «acetaminofén», «jarabe para la tos», «cuánto cuesta la loratadina». La voz solo busca:
   te muestra todas las opciones y te dice cuántas encontró, y tú eliges cuál quieres.
2. También puedes tocar una categoría o una tarjeta de **¿Cuál es tu necesidad?**
3. **Ver** abre la página del producto: galería de imágenes, precio, botón Agregar y secciones Fórmula, Beneficios, Formas de uso, Efectos, Recomendaciones y Descripción; además precio, disponibilidad, si requiere receta, cómo tomarlo, efectos, recomendaciones,
   equivalentes y el **mapa con el pasillo** donde está.
4. **Agregar** lo pone en **Mi pedido**. Abre *Mi pedido*, escribe tu nombre y pulsa
   **Apartar y recoger en caja**. Recibes un número de turno (ej. PL-0007). Si el pedido lleva medicamentos con receta,
   preséntala en caja.
5. **Sucursal** muestra el horario y la categoría de cada pasillo.

**Iniciar sesión (personal)**

En la tienda pulsa **Personal** (o di «acceso personal»). Escribe tu usuario y contraseña y pulsa **Entrar**. El administrador (lappland / texas) ve todas las secciones; el
cajero (cajero / cajero123) ve Inicio, Asistente de voz, Inventario, Ventas, Pedidos y Clientes. Para salir, usa **Cerrar sesión** en
la barra lateral; al salir vuelves a la tienda.

**Secciones**

| Sección | Cómo usarla |
|---|---|
| Inicio | Resumen del día, cinta con indicadores en vivo, alertas (por vencer, stock bajo, últimas compras) y accesos a cada módulo. |
| Asistente de voz | Pulsa el micrófono, habla y vuelve a pulsar. La respuesta aparece y se lee en voz alta (puedes apagarlo con «Responder en voz alta»). También puedes escribir o tocar un ejemplo. |
| Inventario | *Catálogo*: busca por nombre, principio activo o código, y filtra por categoría o receta. *Lotes y vencimientos*: lotes por vencer y vencidos (el administrador puede darlos de baja). *Ingresar lote*: registra una compra con su número de lote y fecha de vencimiento. *Nuevo medicamento* y *Precios*. |
| Ventas | Elige el cliente, el medicamento y la cantidad → *Agregar al ticket*. Si el ticket lleva medicamentos con receta, escribe el número de receta. Pulsa *Cobrar venta*: el sistema descuenta primero el lote que vence antes. |
| Pedidos | Pedidos apartados desde la tienda. Si llevan medicamentos con receta, escribe el número de receta. *Cobrar y entregar* registra la venta; *Cancelar pedido* lo anula. Abajo está el historial. |
| Clientes | Cartera de clientes, registro de nuevos y su historial de compras. |
| Proveedores | Lista de laboratorios y distribuidoras, y registro de nuevos. |
| Panel | Elige el periodo: ingresos, utilidad, medicamentos estrella, categorías y horas pico. |
| Pronóstico | Mueve el control de días: ingresos previstos, precisión del modelo y orden de compra sugerida (descargable en CSV). |
| Reportes | Elige el periodo → *Generar reporte PDF* → *Descargar*. |
| Base de datos | Tablas, estructura y consultas SELECT de solo lectura. |
| Usuarios | El administrador crea usuarios nuevos. |

**Micrófono permanente**

Al entrar, el botón de micrófono de la barra lateral se activa solo y se pone verde («Escuchando…»). Tócalo para pausarlo. La primera vez Chrome pide permiso: pulsa **Permitir** (o en el candado de la barra de direcciones → Micrófono → Permitir). Comandos: «abrir inventario», «ir a ventas», «llévame a los clientes», «muestra el pronóstico», «cerrar sesión». Cualquier otra pregunta se envía al asistente.

**Frases que entiende el asistente**

- Existencias: «¿Cuánto acetaminofén queda?», «stock de ibuprofeno»
- Precio: «Precio de la amoxicilina»
- Lotes: «¿Cuándo vence el omeprazol?»
- Vencimientos: «¿Qué vence este mes?», «medicamentos que vencen en 3 meses», «¿hay productos vencidos?»
- Ventas: «¿Cuánto vendimos hoy?», «ventas de ayer», «ventas de la semana»
- Ranking: «Los más vendidos de la semana»
- Reabastecer: «¿Qué productos están por agotarse?»
- Síntomas: «Algo para la fiebre», «tengo dolor de cabeza», «algo para la tos»
- Información del medicamento: «¿para qué sirve el omeprazol?», «¿cómo se toma el ibuprofeno?», «efectos de la amoxicilina», «¿qué otro medicamento es igual al acetaminofén?», «¿dónde está la loratadina?» (muestra la ficha con el mapa del pasillo)
- Catálogo: «¿qué medicamentos tenemos?»
- Registrar clientes: «crear cliente Ana López teléfono 7777 8888», «registra un nuevo cliente llamado José Pérez correo jose arroba gmail punto com»
- Otros: «medicamentos que requieren receta», «mostrar proveedores», «clientes», «ayuda»

Las respuestas por síntoma solo muestran lo que hay en el inventario; no sustituyen la consulta con un médico o farmacéutico.

**Música, QR y personalización**

- En la barra lateral, **Música** reproduce un ambiente generado o tus propias canciones (colócalas en la carpeta `music/`).
- **Código QR** permite abrir la app desde un celular conectado a la misma red Wi-Fi, o ir al repositorio.
- Para usar tu logo, guárdalo como `ui/assets/logo.png`. Para el fondo del encabezado, `ui/assets/hero.jpg`.

**Mensajes frecuentes**

- *«Usuario o contraseña incorrectos»*: revisa los datos (el usuario no distingue mayúsculas).
- *«… requiere receta médica»*: escribe el número de receta antes de cobrar.
- *«Stock insuficiente…»*: hay menos unidades vigentes de las pedidas; los lotes vencidos no cuentan.
- *«No se puede ingresar un lote vencido…»*: revisa la fecha de vencimiento.
- *«No logré entender el audio»*: habla más cerca del micrófono o escribe la petición.
- *«Sin conexión con el servicio de voz»*: el reconocimiento de voz necesita internet; mientras tanto escribe la petición.
