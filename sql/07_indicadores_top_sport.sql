-- TOP SPORT BI | E06 | Paso 1: seis indicadores
-- Solo lectura. SQL compatible con PostgreSQL y MySQL 8.
-- Ejecutar todo el archivo para obtener una tabla de seis filas.
-- Definiciones provisionales: requieren aprobación del equipo.
-- Inventario: id_fecha = 0 (corte disponible sin fecha documentada).
-- Ventas/compras: todo el historial cargado; no sumar cortes de stock.
-- Sin filas: NULL (sin datos), no cero. Denominador cero: NULL.

-- KPI 1: unidades disponibles en el corte.
SELECT 1 AS numero, 'Stock disponible' AS indicador,
       CAST(SUM(stock_disponible) AS DECIMAL(18,2)) AS resultado,
       'piezas' AS unidad, COUNT(*) AS filas_base
FROM fact_inventario
WHERE id_fecha = 0

UNION ALL

-- KPI 2: porcentaje de SKU agotados en el corte (no frecuencia histórica).
SELECT 2, 'Referencias agotadas',
       CAST(ROUND(100.0 * SUM(CASE WHEN stock_disponible = 0 THEN 1 ELSE 0 END)
                  / NULLIF(COUNT(*), 0), 2) AS DECIMAL(18,2)),
       '%', COUNT(*)
FROM fact_inventario
WHERE id_fecha = 0

UNION ALL

-- KPI 3: valor de existencias al costo; reemplaza sobreinventario.
SELECT 3, 'Valor del inventario al costo',
       CAST(SUM(valor_inventario) AS DECIMAL(18,2)), 'MXN', COUNT(*)
FROM fact_inventario
WHERE id_fecha = 0

UNION ALL

-- KPI 4: unidades vendidas observadas; no estima ventas perdidas.
SELECT 4, 'Unidades vendidas',
       CAST(SUM(piezas) AS DECIMAL(18,2)), 'piezas', COUNT(*)
FROM fact_ventas

UNION ALL

-- KPI 5: importe de compras; no estima duración de reposición.
SELECT 5, 'Importe de compras a proveedores',
       CAST(SUM(importe_compra) AS DECIMAL(18,2)), 'MXN', COUNT(*)
FROM fact_compras

UNION ALL

-- KPI 6: margen bruto ponderado de las líneas con descuento.
-- No es promedio simple de porcentajes ni identifica liquidaciones.
SELECT 6, 'Margen bruto en ventas con descuento',
       CAST(ROUND(100.0 * SUM(ganancia_bruta)
                  / NULLIF(SUM(importe_cobrado), 0), 2) AS DECIMAL(18,2)),
       '%', COUNT(*)
FROM fact_ventas
WHERE descuento > 0
ORDER BY numero;
