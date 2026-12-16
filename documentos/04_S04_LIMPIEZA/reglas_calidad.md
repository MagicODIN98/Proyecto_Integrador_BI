# S04-4 · Reglas justificadas de calidad

## Propósito

Separar registros aceptados y rechazados del libro Top Sport, sin modificar los originales. La salida de rechazados incluye hoja, número de fila, identificador, motivo y valores originales para garantizar trazabilidad.

| Regla | Aplicación | Tratamiento |
|---|---|---|
| R01 | Campos obligatorios (SKU, producto, ticket, fecha, proveedor) | Rechazar cuando falten |
| R02 | SKU único en catálogo | Rechazar SKU duplicado dentro del catálogo |
| R03 | Proveedores de catálogo y compras deben existir en lista de proveedores | Rechazar referencias huérfanas |
| R04 | Números enteros positivos/no negativos según su significado | Rechazar cantidad no entera, negativa o fuera de rango |
| R05 | Fechas válidas entre 2000 y 2035 (límite técnico explícito del ejercicio) | Rechazar fechas faltantes o inválidas |
| R06 | `Cobrado = Piezas * Precio - Descuento` y descuento dentro del subtotal | Rechazar importes incoherentes |
| R07 | `Ganancia bruta = Cobrado - Piezas * Costo unit.` | Rechazar margen incoherente |
| R08 | `Importe compra = Piezas * Costo unit.` | Rechazar importes de compras incoherentes |
| R09 | `Disponible = Inicial + Entradas - Salidas`; `Valor inventario = Disponible * Costo` | Rechazar saldos que no concilien |
| R10 | Duplicados reales: filas de ventas exactamente iguales; folios repetidos en compras; proveedor repetido | Rechazar duplicados identificados; **ticket repetido por varias líneas es válido** |

## Decisiones sobre transformaciones

- La talla se conserva como texto, incluso cuando procede de un valor decimal del catálogo.
- La fecha en número serial de Excel se normaliza a `AAAA-MM-DD`, sin cambiar el dato original.
- Las categorías se asignan según la hoja de procedencia, no según el campo `Tipo`.
- La etiqueta de situación de inventario se conserva tal como viene; no inventamos histórico.
- Se genera un ID determinista por número de fila de origen para identificar cada línea de venta; **no supone que Ticket sea único**.
- La validación es conservadora: 0 rechazados en la fuente actual significa que no se observaron violaciones de estas reglas, no que los datos sean perfectos.

## Evidencias

`catalogo_productos_aceptados.csv`, `ventas_aceptados.csv`, `compras_aceptados.csv`, `gastos_aceptados.csv`, `proveedores_aceptados.csv`, `registros_rechazados.csv`, `bitacora_calidad.csv`, script reproducible en `07_CODIGO` y pruebas en `08_PRUEBAS`.
