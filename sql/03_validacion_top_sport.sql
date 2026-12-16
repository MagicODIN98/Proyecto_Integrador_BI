-- TOP SPORT BI | E05 | Paso 3: validaciones de carga
-- Consultas de solo lectura, portables PostgreSQL / MySQL 8.
-- Un resultado de cero significa ausencia de incidencias.
-- La fecha desconocida (id_fecha = 0) es una referencia valida.
-- Las pruebas N:1 verifican que los JOIN no pierden ni multiplican filas.
-- Complementan las restricciones PK, UNIQUE, NOT NULL y FK del script 01.
-- Ejecutar completo. Resultado: una tabla con 28 pruebas.
SELECT prueba, categoria, validacion, esperado, obtenido,
       obtenido - esperado AS diferencia,
       CASE WHEN obtenido = esperado THEN 'OK' ELSE 'REVISAR' END AS estado
FROM (
SELECT 1 AS prueba, '01 Claves primarias' AS categoria, 'dim_fecha' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM (SELECT id_fecha FROM dim_fecha GROUP BY id_fecha HAVING COUNT(*) > 1) AS duplicados) AS obtenido
UNION ALL
SELECT 2 AS prueba, '01 Claves primarias' AS categoria, 'dim_producto' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM (SELECT id_producto FROM dim_producto GROUP BY id_producto HAVING COUNT(*) > 1) AS duplicados) AS obtenido
UNION ALL
SELECT 3 AS prueba, '01 Claves primarias' AS categoria, 'dim_proveedor' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM (SELECT id_proveedor FROM dim_proveedor GROUP BY id_proveedor HAVING COUNT(*) > 1) AS duplicados) AS obtenido
UNION ALL
SELECT 4 AS prueba, '01 Claves primarias' AS categoria, 'dim_pago' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM (SELECT id_pago FROM dim_pago GROUP BY id_pago HAVING COUNT(*) > 1) AS duplicados) AS obtenido
UNION ALL
SELECT 5 AS prueba, '01 Claves primarias' AS categoria, 'fact_inventario' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM (SELECT id_fecha, id_producto FROM fact_inventario GROUP BY id_fecha, id_producto HAVING COUNT(*) > 1) AS duplicados) AS obtenido
UNION ALL
SELECT 6 AS prueba, '01 Claves primarias' AS categoria, 'fact_ventas' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM (SELECT id_venta FROM fact_ventas GROUP BY id_venta HAVING COUNT(*) > 1) AS duplicados) AS obtenido
UNION ALL
SELECT 7 AS prueba, '01 Claves primarias' AS categoria, 'fact_compras' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM (SELECT id_compra FROM fact_compras GROUP BY id_compra HAVING COUNT(*) > 1) AS duplicados) AS obtenido
UNION ALL
SELECT 8 AS prueba, '02 Claves naturales' AS categoria, 'dim_fecha.fecha' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM (SELECT fecha FROM dim_fecha WHERE fecha IS NOT NULL GROUP BY fecha HAVING COUNT(*) > 1) AS duplicados) AS obtenido
UNION ALL
SELECT 9 AS prueba, '02 Claves naturales' AS categoria, 'dim_producto.sku' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM (SELECT sku FROM dim_producto WHERE sku IS NOT NULL GROUP BY sku HAVING COUNT(*) > 1) AS duplicados) AS obtenido
UNION ALL
SELECT 10 AS prueba, '02 Claves naturales' AS categoria, 'dim_proveedor.nombre' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM (SELECT nombre FROM dim_proveedor WHERE nombre IS NOT NULL GROUP BY nombre HAVING COUNT(*) > 1) AS duplicados) AS obtenido
UNION ALL
SELECT 11 AS prueba, '02 Claves naturales' AS categoria, 'dim_pago.metodo_pago' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM (SELECT metodo_pago FROM dim_pago WHERE metodo_pago IS NOT NULL GROUP BY metodo_pago HAVING COUNT(*) > 1) AS duplicados) AS obtenido
UNION ALL
SELECT 12 AS prueba, '03 Referencias huerfanas' AS categoria, 'fact_inventario -> dim_fecha' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM fact_inventario f LEFT JOIN dim_fecha d ON f.id_fecha = d.id_fecha WHERE d.id_fecha IS NULL) AS obtenido
UNION ALL
SELECT 13 AS prueba, '03 Referencias huerfanas' AS categoria, 'fact_inventario -> dim_producto' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM fact_inventario f LEFT JOIN dim_producto d ON f.id_producto = d.id_producto WHERE d.id_producto IS NULL) AS obtenido
UNION ALL
SELECT 14 AS prueba, '03 Referencias huerfanas' AS categoria, 'fact_inventario -> dim_proveedor' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM fact_inventario f LEFT JOIN dim_proveedor d ON f.id_proveedor = d.id_proveedor WHERE d.id_proveedor IS NULL) AS obtenido
UNION ALL
SELECT 15 AS prueba, '03 Referencias huerfanas' AS categoria, 'fact_ventas -> dim_fecha' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM fact_ventas f LEFT JOIN dim_fecha d ON f.id_fecha = d.id_fecha WHERE d.id_fecha IS NULL) AS obtenido
UNION ALL
SELECT 16 AS prueba, '03 Referencias huerfanas' AS categoria, 'fact_ventas -> dim_producto' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM fact_ventas f LEFT JOIN dim_producto d ON f.id_producto = d.id_producto WHERE d.id_producto IS NULL) AS obtenido
UNION ALL
SELECT 17 AS prueba, '03 Referencias huerfanas' AS categoria, 'fact_ventas -> dim_pago' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM fact_ventas f LEFT JOIN dim_pago d ON f.id_pago = d.id_pago WHERE d.id_pago IS NULL) AS obtenido
UNION ALL
SELECT 18 AS prueba, '03 Referencias huerfanas' AS categoria, 'fact_compras -> dim_fecha' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM fact_compras f LEFT JOIN dim_fecha d ON f.id_fecha = d.id_fecha WHERE d.id_fecha IS NULL) AS obtenido
UNION ALL
SELECT 19 AS prueba, '03 Referencias huerfanas' AS categoria, 'fact_compras -> dim_producto' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM fact_compras f LEFT JOIN dim_producto d ON f.id_producto = d.id_producto WHERE d.id_producto IS NULL) AS obtenido
UNION ALL
SELECT 20 AS prueba, '03 Referencias huerfanas' AS categoria, 'fact_compras -> dim_proveedor' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM fact_compras f LEFT JOIN dim_proveedor d ON f.id_proveedor = d.id_proveedor WHERE d.id_proveedor IS NULL) AS obtenido
UNION ALL
SELECT 21 AS prueba, '03 Referencias huerfanas' AS categoria, 'fact_compras -> dim_pago' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM fact_compras f LEFT JOIN dim_pago d ON f.id_pago = d.id_pago WHERE d.id_pago IS NULL) AS obtenido
UNION ALL
SELECT 22 AS prueba, '04 Cardinalidad N:1' AS categoria, 'fact_inventario: diferencia de filas' AS validacion, 0 AS esperado, (SELECT ABS((SELECT COUNT(*) FROM fact_inventario f JOIN dim_fecha d0 ON f.id_fecha = d0.id_fecha JOIN dim_producto d1 ON f.id_producto = d1.id_producto JOIN dim_proveedor d2 ON f.id_proveedor = d2.id_proveedor) - (SELECT COUNT(*) FROM fact_inventario))) AS obtenido
UNION ALL
SELECT 23 AS prueba, '04 Cardinalidad N:1' AS categoria, 'fact_ventas: diferencia de filas' AS validacion, 0 AS esperado, (SELECT ABS((SELECT COUNT(*) FROM fact_ventas f JOIN dim_fecha d0 ON f.id_fecha = d0.id_fecha JOIN dim_producto d1 ON f.id_producto = d1.id_producto JOIN dim_pago d2 ON f.id_pago = d2.id_pago) - (SELECT COUNT(*) FROM fact_ventas))) AS obtenido
UNION ALL
SELECT 24 AS prueba, '04 Cardinalidad N:1' AS categoria, 'fact_compras: diferencia de filas' AS validacion, 0 AS esperado, (SELECT ABS((SELECT COUNT(*) FROM fact_compras f JOIN dim_fecha d0 ON f.id_fecha = d0.id_fecha JOIN dim_producto d1 ON f.id_producto = d1.id_producto JOIN dim_proveedor d2 ON f.id_proveedor = d2.id_proveedor JOIN dim_pago d3 ON f.id_pago = d3.id_pago) - (SELECT COUNT(*) FROM fact_compras))) AS obtenido
UNION ALL
SELECT 25 AS prueba, '05 Consistencia de medidas' AS categoria, 'Balance de existencias' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM fact_inventario WHERE stock_inicial + entradas - salidas <> stock_disponible) AS obtenido
UNION ALL
SELECT 26 AS prueba, '05 Consistencia de medidas' AS categoria, 'Valor de inventario' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM fact_inventario WHERE ROUND(stock_disponible * costo_unitario - valor_inventario, 2) <> 0) AS obtenido
UNION ALL
SELECT 27 AS prueba, '05 Consistencia de medidas' AS categoria, 'Ganancia bruta de ventas' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM fact_ventas WHERE ROUND(importe_cobrado - piezas * costo_unitario - ganancia_bruta, 2) <> 0) AS obtenido
UNION ALL
SELECT 28 AS prueba, '05 Consistencia de medidas' AS categoria, 'Importe de compras' AS validacion, 0 AS esperado, (SELECT COUNT(*) FROM fact_compras WHERE ROUND(piezas * costo_unitario - importe_compra, 2) <> 0) AS obtenido
) AS resultados
ORDER BY prueba;
