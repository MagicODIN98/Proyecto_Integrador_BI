# S04 – Actividad 6 · Integración y conciliación antes/después

**Objetivo.** Relacionar ventas y compras con el catálogo y los proveedores y demostrar que las uniones no producen filas ficticias, omisiones silenciosas ni importes multiplicados.

## Integración ejecutada

- Ventas → Catálogo: SKU (cardinalidad N:1, una fila de catálogo por producto).
- Compras → Catálogo: SKU (N:1).
- Compras → Proveedores: nombre exacto de proveedor (N:1).
- Las ventas y las compras NO se cruzan directamente entre sí.

## Conciliación observada

| Flujo | Filas antes | Filas después | Importe antes | Importe después | Diferencia |
|---|---:|---:|---:|---:|---:|
| Ventas + catálogo | 286 | 286 | $341,240.00 | $341,240.00 | $0.00 |
| Compras + catálogo/proveedores | 120 | 120 | $117,585.00 | $117,585.00 | $0.00 |

Las 39 filas de gastos también se conservan al limpiarse (importe $42,814.00); no se les asigna SKU porque no corresponden necesariamente a productos.

**Pruebas:** `conciliacion_original_limpio.csv`, `conciliacion_integracion.csv`, `ventas_integradas.csv`, `compras_integradas.csv` y pruebas automáticas.

**Conclusión:** para los registros actuales y claves comprobadas, las uniones conservaron conteos e importes. El resultado no demuestra que todas las posibles fuentes futuras estén libres de problemas.
