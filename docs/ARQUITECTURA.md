**Arquitectura y decisiones de diseño — Penguin Logistics**

```mermaid
flowchart LR
    C[Cliente] -->|voz o texto| SF[ui/storefront.py: tienda]
    SF --> ST[store: catálogo público y pedidos]
    ST --> INV
    ST -->|al cobrar| SAL
    U[Personal] -->|voz o texto| UI[ui/streamlit_app.py]
    UI -->|audio WAV| SP[speech: voz a texto]
    SP --> AS[assistant: intención + búsqueda]
    UI --> AS
    UI --> INV[inventory] & SAL[sales] & CUS[customers] & AN[analytics] & FC[forecast] & REP[reports] & AU[auth]
    AS --> INV & AN & CUS
    INV & SAL & CUS & AN & FC & REP & AU & AS --> DB[(SQLite)]
    FC --> ML[scikit-learn]
    REP --> PDF[ReportLab]
```

**Modelo de datos**

| Tabla | Contenido |
|---|---|
| `users` | usuarios, rol (admin/cajero), hash PBKDF2 y sal |
| `suppliers` | proveedores |
| `products` | medicamentos: código, principio activo, presentación, categoría, indicación, precio, costo, receta, mínimo |
| `batches` | lotes: medicamento, número de lote, fecha de vencimiento, cantidad |
| `customers` | clientes |
| `sales` / `sale_items` | ventas y sus líneas (lote despachado, precio y costo del momento) |
| `orders` / `order_items` | pedidos apartados desde la tienda: turno (PL-0001), cliente, estado (pendiente, entregado, cancelado) y la venta con que se cobró |
| `drug_info` | información de uso por principio activo: cómo tomarlo, efectos, recomendaciones y uso médico |
| `voice_queries` | historial de consultas al asistente (texto, intención, resultados) |
| vista `product_stock` | existencias vigentes por medicamento (suma de lotes no vencidos) y próximo vencimiento |

**Decisiones**

1. **Capas separadas.** `app/` no importa Streamlit: toda la lógica se prueba sin interfaz.
2. **Existencias por lote.** El stock no es un número suelto: se calcula sumando lotes no vencidos. Así un lote vencido deja de contar solo, sin procesos manuales.
3. **Despacho FEFO** (*first expired, first out*): cada venta descuenta primero el lote que vence antes, para reducir pérdidas por vencimiento.
4. **Control de recetas.** Si un medicamento la exige, la venta no se registra sin número de receta.
5. **Ventas atómicas.** Venta, líneas y descuento de lotes ocurren en una transacción: o se guarda todo o nada.
6. **Asistente sin servicios de pago.** La interpretación de la petición se hace con reglas y vocabulario de farmacia (intenciones, sinónimos de síntomas, periodos de tiempo) y coincidencia difusa (`difflib`) para tolerar nombres mal pronunciados o mal escritos. Es rápido, gratuito, funciona sin internet y es explicable. Solo la conversión de voz a texto usa un servicio en línea (SpeechRecognition con el reconocedor web de Google).
7. **Seguridad.** Contraseñas con PBKDF2-SHA256 (200 000 iteraciones) y sal aleatoria; el mismo mensaje de error para usuario o contraseña incorrectos; permisos por rol; el explorador SQL solo acepta SELECT y activa `PRAGMA query_only`.
8. **Pronóstico explicable.** Regresión Ridge sobre tendencia y día de la semana, validada con los últimos 14 días (MAE/MAPE) y con banda de confianza de ~90 %.
9. **Dos caras, dos públicos.** El cliente y el personal necesitan cosas distintas. La tienda (`ui/storefront.py` y
   `app/services/store.py`) solo expone precio, disponibilidad (sí o no, nunca unidades), información de uso y ubicación.
   Costos, lotes, ventas y el explorador SQL quedan detrás del inicio de sesión. El micrófono de la tienda no pasa por el
   asistente del personal; así, una pregunta como «¿cuánto vendimos hoy?» no revela datos del negocio.
10. **Apartar no descuenta existencias.** Un pedido solo reserva la intención de compra. El stock baja cuando el cajero
   lo cobra con la misma venta FEFO (y control de receta), así un pedido abandonado no deja inventario fantasma.
11. **Interfaz.** Tema en `ui/theme.py` (fondo animado, tarjetas de cristal, intro, inicio de sesión) que respeta `prefers-reduced-motion`. Las gráficas usan una paleta validada para daltonismo.

**Mejoras futuras**

Lectura de códigos de barras, facturación electrónica, alertas por correo de vencimientos, pronóstico por medicamento y despliegue en la nube.
