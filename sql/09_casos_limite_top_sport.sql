-- TOP SPORT BI | E06 | Pruebas de situaciones limite
-- Solo lectura. SQL portable PostgreSQL / MySQL 8.
-- NULL significa sin datos o division indefinida; 0 es un resultado valido.
-- El escenario sintetico solo existe durante la consulta; no altera las tablas.
WITH inv_vacio AS (
    SELECT stock_disponible, valor_inventario FROM fact_inventario WHERE 1 = 0
), ventas_vacias AS (
    SELECT piezas, descuento, importe_cobrado, ganancia_bruta FROM fact_ventas WHERE 1 = 0
), compras_vacias AS (
    SELECT importe_compra FROM fact_compras WHERE 1 = 0
), venta_sintetica AS (
    SELECT CAST(100.00 AS DECIMAL(14,2)) AS descuento,
           CAST(0.00 AS DECIMAL(14,2)) AS importe_cobrado,
           CAST(-50.00 AS DECIMAL(14,2)) AS ganancia_bruta
), inv_filtrado AS (
    SELECT f.stock_disponible FROM fact_inventario f
    JOIN dim_producto p ON f.id_producto = p.id_producto
    WHERE f.id_fecha = 0 AND p.seccion = 'Jerseys' AND p.marca = 'Pirma'
), ventas_filtradas AS (
    SELECT f.piezas FROM fact_ventas f
    JOIN dim_producto p ON f.id_producto = p.id_producto
    JOIN dim_fecha d ON f.id_fecha = d.id_fecha
    JOIN dim_pago m ON f.id_pago = m.id_pago
    WHERE p.seccion = 'Tenis' AND d.fecha = '2025-01-13' AND m.metodo_pago = 'Efectivo'
), pruebas AS (
    SELECT 1 AS prueba, 'Ausencia de datos' AS caso, 'Stock disponible' AS indicador,
           'Filtro sin filas' AS entrada, CAST(NULL AS DECIMAL(18,2)) AS esperado,
           SUM(stock_disponible) AS obtenido, 0 AS filas_esperadas, COUNT(*) AS filas_obtenidas
    FROM inv_vacio
    UNION ALL
    SELECT 2, 'Ausencia de datos', 'Referencias agotadas', 'Filtro sin filas', NULL,
           ROUND(100.0 * SUM(CASE WHEN stock_disponible = 0 THEN 1 ELSE 0 END) / NULLIF(COUNT(*),0),2), 0, COUNT(*) FROM inv_vacio
    UNION ALL
    SELECT 3, 'Ausencia de datos', 'Valor del inventario', 'Filtro sin filas', NULL,
           SUM(valor_inventario), 0, COUNT(*) FROM inv_vacio
    UNION ALL
    SELECT 4, 'Ausencia de datos', 'Unidades vendidas', 'Filtro sin filas', NULL,
           SUM(piezas), 0, COUNT(*) FROM ventas_vacias
    UNION ALL
    SELECT 5, 'Ausencia de datos', 'Importe de compras', 'Filtro sin filas', NULL,
           SUM(importe_compra), 0, COUNT(*) FROM compras_vacias
    UNION ALL
    SELECT 6, 'Ausencia de datos', 'Margen con descuento', 'Filtro sin filas', NULL,
           ROUND(100.0 * SUM(ganancia_bruta) / NULLIF(SUM(importe_cobrado),0),2), 0, COUNT(*) FROM ventas_vacias WHERE descuento > 0
    UNION ALL
    SELECT 7, 'Denominador cero', 'Margen con descuento', 'Sintetico: 100 * (-50) / 0', NULL,
           ROUND(100.0 * SUM(ganancia_bruta) / NULLIF(SUM(importe_cobrado),0),2), 1, COUNT(*) FROM venta_sintetica WHERE descuento > 0
    UNION ALL
    SELECT 8, 'Filtros combinados', 'Stock disponible', 'Jerseys / Pirma / corte 0: 0 + 0 + 0', 0.00,
           SUM(stock_disponible), 3, COUNT(*) FROM inv_filtrado
    UNION ALL
    SELECT 9, 'Filtros combinados', 'Referencias agotadas', 'Jerseys / Pirma / corte 0: 100 * 3 / 3', 100.00,
           ROUND(100.0 * SUM(CASE WHEN stock_disponible = 0 THEN 1 ELSE 0 END) / NULLIF(COUNT(*),0),2), 3, COUNT(*) FROM inv_filtrado
    UNION ALL
    SELECT 10, 'Filtros combinados', 'Unidades vendidas', 'Tenis / 2025-01-13 / Efectivo: 1 + 1', 2.00,
           SUM(piezas), 2, COUNT(*) FROM ventas_filtradas
)
SELECT prueba, caso, indicador, entrada,
       CAST(esperado AS DECIMAL(18,2)) AS esperado,
       CAST(obtenido AS DECIMAL(18,2)) AS obtenido,
       CAST(ROUND(obtenido - esperado,2) AS DECIMAL(18,2)) AS diferencia,
       filas_esperadas, filas_obtenidas,
       CASE WHEN (obtenido = esperado OR (obtenido IS NULL AND esperado IS NULL))
                 AND filas_obtenidas = filas_esperadas THEN 'OK' ELSE 'REVISAR' END AS estado
FROM pruebas ORDER BY prueba;
