-- TOP SPORT BI | E05 | Tres preguntas prioritarias (propuesta)
-- Solo lectura. Compatible con PostgreSQL y MySQL 8.
-- En pgAdmin, seleccionar y ejecutar cada SELECT por separado.
-- id_fecha = 0: corte de inventario sin fecha documentada.

-- 1. ¿Cuál es el stock por producto, talla y color?
SELECT p.seccion, p.sku, p.tipo, p.marca, p.talla, p.color,
       SUM(i.stock_disponible) AS stock_disponible
FROM fact_inventario i
JOIN dim_producto p ON p.id_producto = i.id_producto
WHERE i.id_fecha = 0
GROUP BY p.seccion, p.sku, p.tipo, p.marca, p.talla, p.color
ORDER BY p.seccion, p.sku;

-- 2. ¿Qué proporción de referencias está agotada en el corte?
-- Aproximación al problema de quiebres: no mide frecuencia histórica
-- ni duración o tiempo de reacción; requiere historial adicional.
SELECT p.seccion,
       COUNT(*) AS referencias,
       SUM(CASE WHEN i.stock_disponible = 0 THEN 1 ELSE 0 END) AS agotadas,
       ROUND(100.0 * SUM(CASE WHEN i.stock_disponible = 0 THEN 1 ELSE 0 END)
             / NULLIF(COUNT(*), 0), 2) AS porcentaje_agotadas
FROM fact_inventario i
JOIN dim_producto p ON p.id_producto = i.id_producto
WHERE i.id_fecha = 0
GROUP BY p.seccion
ORDER BY porcentaje_agotadas DESC, p.seccion;

-- 3. ¿Cómo se compara el margen bruto de ventas con y sin descuento?
-- No demuestra causalidad ni identifica liquidaciones por separado.
-- Margen ponderado: ganancia bruta total / importe cobrado total.
SELECT CASE WHEN descuento > 0 THEN 'Con descuento' ELSE 'Sin descuento' END AS grupo,
       COUNT(*) AS lineas_venta,
       SUM(importe_cobrado) AS ingreso,
       SUM(ganancia_bruta) AS ganancia_bruta,
       ROUND(100.0 * SUM(ganancia_bruta) / NULLIF(SUM(importe_cobrado), 0), 2) AS margen_pct
FROM fact_ventas
GROUP BY CASE WHEN descuento > 0 THEN 'Con descuento' ELSE 'Sin descuento' END
ORDER BY grupo;
