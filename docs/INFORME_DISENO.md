**Informe de diseño — Penguin Logistics**

Programación Computacional III · Universidad Gerardo Barrios · Grupo A2
Kevin Alberto Portillo Chávez (SMSS023125) · Docente: Wilian Montes

**1. Problema**

En una farmacia de barrio, tanto el cliente como el personal pierden tiempo buscando información a mano. El cliente
pregunta en el mostrador cuánto cuesta un medicamento, si hay, cómo se toma o si existe uno más barato, y espera en
fila aunque solo quiera una respuesta. El cajero escribe nombres en un sistema o revisa estantes para saber cuánto queda,
qué lote vence primero o dónde está un producto. Los errores típicos son vender un lote vencido, despachar un
medicamento controlado sin receta y quedarse sin existencias de lo que más se vende.

**2. Objetivo**

Construir una aplicación en Python que permita **consultar la farmacia sin escribir**: el cliente pregunta en voz alta y
ve precio, disponibilidad, uso y ubicación. El personal administra inventario por lotes, ventas, pedidos y reportes con la
misma ayuda de voz.

**3. Delimitación**

| Incluye | No incluye |
|---|---|
| Una sola sucursal con 1500 medicamentos de demostración | Varias sucursales sincronizadas |
| Tienda para clientes con pedido para recoger en caja | Pagos en línea o envío a domicilio |
| Inventario por lotes, ventas FEFO, control de receta | Facturación electrónica oficial |
| Asistente de voz en español con reglas propias | Diagnóstico médico (la app solo orienta y siempre recomienda consultar) |
| Pronóstico de demanda y reporte PDF | Integración con proveedores |

**4. Usuarios y lo que necesita cada uno**

| Usuario | Necesita | Lo que no debe ver |
|---|---|---|
| Cliente | Precio, si hay, cómo tomarlo, efectos, equivalentes, pasillo, apartar | Costos, utilidad, lotes, ventas, otros clientes |
| Cajero | Vender, cobrar pedidos, consultar existencias, registrar clientes | Usuarios, explorador SQL, reportes de utilidad |
| Administrador | Todo lo anterior más estadísticas, pronóstico, reportes, usuarios | — |

**5. Requisitos**

Funcionales:

1. El cliente busca por nombre, principio activo, código o síntoma, escribiendo o hablando.
2. La ficha muestra precio, disponibilidad, receta, uso, efectos, recomendaciones, equivalentes y ubicación en un mapa.
3. El cliente aparta un pedido y recibe un número de turno; el cajero lo cobra o lo cancela.
4. Las ventas descuentan primero el lote que vence antes (FEFO) y exigen número de receta cuando corresponde.
5. El personal registra medicamentos, lotes, clientes y proveedores con validación.
6. El sistema alerta lotes vencidos, por vencer y stock bajo.
7. El administrador ve indicadores, pronóstico de demanda y genera un reporte PDF.

No funcionales:

1. Funciona sin servicios de pago; solo la voz a texto usa internet.
2. Contraseñas cifradas (PBKDF2-SHA256 con sal) y permisos por rol.
3. Las ventas son atómicas: se guarda todo o nada.
4. Se instala con `requirements.txt` en un entorno virtual y corre en Windows, macOS y Linux.
5. Interfaz usable en celular y que respeta la preferencia de movimiento reducido.

**6. Arquitectura**

Tres capas: interfaz (`ui/`), lógica de negocio (`app/services/`) y datos (SQLite). La lógica no importa Streamlit, por
eso se prueba sin abrir la interfaz. El diagrama, el modelo de datos y las decisiones están en
[ARQUITECTURA.md](ARQUITECTURA.md).

| Módulo | Responsabilidad |
|---|---|
| `ui/storefront.py` | Tienda para clientes |
| `ui/streamlit_app.py` | Panel del personal y navegación |
| `ui/voice.py` | Micrófono permanente y respuestas habladas |
| `ui/product_art.py` | Ilustraciones propias de cada producto en SVG (caja, frasco, tubo, inhalador, sobre) con el color de su categoría |
| `app/services/store.py` | Catálogo público y pedidos |
| `app/services/assistant.py` | Interpretación de frases del personal |
| `app/services/inventory.py`, `sales.py`, `customers.py` | Reglas del negocio |
| `app/services/forecast.py`, `analytics.py`, `reports.py` | Pronóstico, indicadores y PDF |
| `app/db.py` | Esquema, vista de existencias y migraciones |

**7. Diseño de la interfaz**

La aplicación abre en la **tienda**, porque la mayoría de personas que llegan a una farmacia son clientes. El personal
entra con el botón «Personal».

```
┌───────────────────────────────────────────────────────────────────────┐
│ [logo] Penguin Logistics │ Buscar medicamento o síntoma │ Sucursal │ Mi pedido (2) │ Personal │
├───────────────────────────────────────────────────────────────────────┤
│  Todas · Analgésicos · Antibióticos · Antialérgicos · Respiratorio …  │
├───────────────────────────────────────────────────────────────────────┤
│  Banner con video: «Pregunta en voz alta, sin escribir»  ● ○ ○        │
├───────────────────────────────────────────────────────────────────────┤
│                    ¿Cuál es tu necesidad?                             │
│  [Dolor y fiebre] [Gripe y tos] [Alergias] [Estómago]                 │
│  [Vitaminas] [Presión] [Diabetes] [Primeros auxilios]                 │
├───────────────────────────────────────────────────────────────────────┤
│  Lo más buscado                                                       │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐                          │
│  │ $2.50  │ │ $4.47  │ │ $7.00  │ │ $3.10  │                          │
│  │Ver│Agregar ...                                                     │
│                                                   ┌──────────────────┐│
│                                                   │ ● Escuchando…    ││
│                                                   └──────────────────┘│
└───────────────────────────────────────────────────────────────────────┘
```

Decisiones visuales:

- **Paleta**: negro azulado (#020409) con azules de la marca (#1456DC, #2276E9, #4C9BFF). En las gráficas se usa una
  paleta validada para daltonismo.
- **Jerarquía**: el precio es el dato más grande de cada tarjeta; la disponibilidad y la receta van como etiquetas de color.
- **Ubicación**: un mapa de nueve pasillos visto desde la entrada resalta el pasillo del medicamento.
- **Voz siempre a mano**: el micrófono flota en la esquina, como el botón de chat de una tienda en línea.
- **Imágenes propias**: cada medicamento tiene un dibujo según su presentación y el color de su categoría; no se usan
  fotos de marcas reales.
- **Página de producto**: galería a la izquierda (imagen principal, «para qué sirve», ficha rápida y mapa del pasillo) y a la derecha precio, compra y secciones desplegables, como en una tienda en línea.
- **Pedido sin cuenta**: solo se pide nombre y, opcionalmente, teléfono, para no frenar al cliente.

**8. Flujos principales**

Cliente que pregunta por voz:

1. Dice «jarabe para la tos».
2. El navegador convierte la voz en texto y lo envía a Python.
3. `store.search` separa el síntoma («tos») de lo que filtra («jarabe») y descarta palabras de relleno; si no
   encuentra nada, tolera nombres mal pronunciados con `difflib`.
4. Se muestran todas las opciones y se dice en voz alta cuántas hay. La app **no elige por el cliente**: él compara
   precios y presentaciones y abre la ficha de la que le interesa.

Pedido para recoger:

1. El cliente agrega productos y pulsa «Apartar»; `store.create_order` valida nombre, teléfono y existencias, y
   devuelve el turno PL-0007.
2. El cajero abre «Pedidos», escribe la receta si hace falta y pulsa «Cobrar y entregar».
3. `store.complete_order` llama a `sales.register_sale` (FEFO, receta, transacción) y marca el pedido como entregado.

**9. Validación y verificación**

El problema es verificable con criterios medibles:

| Criterio | Cómo se comprueba |
|---|---|
| Nunca se vende un lote vencido y se despacha primero el más próximo a vencer | Prueba automática de FEFO |
| No se vende un medicamento con receta sin número de receta | Prueba automática, también en el cobro de pedidos |
| La tienda no expone costos ni existencias exactas | Prueba automática del catálogo público |
| Un pedido solo descuenta existencias al cobrarse | Prueba automática del flujo de pedido |
| Búsqueda por síntoma y por nombre mal escrito | Pruebas del asistente y de la tienda |
| Entradas inválidas muestran un mensaje claro | Pruebas de validación (pedido vacío, nombre vacío, cantidad mayor al stock) |

Hay 33 pruebas en `tests/test_core.py` y se ejecutan en GitHub Actions con cada cambio.

**10. Riesgos y limitaciones**

- El reconocimiento de voz depende de Chrome o Edge y de internet; si falla, se puede escribir.
- La información de uso es orientativa y la app siempre recomienda consultar al farmacéutico o al médico.
- SQLite está pensada para una sucursal; varias sucursales requerirían un servidor de base de datos.

**11. Mejoras futuras**

Lectura de códigos de barras, avisos por SMS cuando el pedido esté listo, facturación electrónica y pronóstico por
medicamento.
