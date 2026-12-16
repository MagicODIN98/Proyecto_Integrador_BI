import streamlit as st

import db

st.title("Calidad y limitaciones")
pruebas = db.consultar("""
    SELECT 'Existencia distinta a la suma de movimientos' AS prueba, COUNT(*) AS incidencias
    FROM (SELECT p.id_producto FROM pos.producto p
          LEFT JOIN pos.movimiento m USING (id_producto) GROUP BY p.id_producto
          HAVING p.existencia <> COALESCE(SUM(m.cantidad), 0)) x
    UNION ALL
    SELECT 'Ventas sin detalle', COUNT(*) FROM pos.venta v
    WHERE NOT EXISTS (SELECT 1 FROM pos.venta_detalle d WHERE d.id_venta = v.id_venta)
    UNION ALL
    SELECT 'Productos con precio menor al costo', COUNT(*) FROM pos.producto
    WHERE activo AND precio < costo""")
st.dataframe(pruebas, hide_index=True)
st.warning("No hay cierres diarios de inventario: los agotados de hoy no miden "
           "cuánto tiempo faltó un producto.")
st.warning("El historial tiene menos de 1,000 eventos. El equipo debe acordar la "
           "excepción con el docente.")
