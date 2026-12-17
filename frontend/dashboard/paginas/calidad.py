
import streamlit as st

import db


# ==================================================
# ENCABEZADO
# ==================================================

st.title("Calidad y limitaciones")

st.caption(
    "Evaluación de la integridad, consistencia "
    "y confiabilidad de la información de Top Sport."
)


# ==================================================
# CONSULTAS ORIGINALES DE VALIDACIÓN
# ==================================================

pruebas = db.consultar("""
    SELECT 'Existencia distinta a la suma de movimientos'
           AS prueba, COUNT(*) AS incidencias
    FROM (
        SELECT p.id_producto
        FROM pos.producto p
        LEFT JOIN pos.movimiento m USING (id_producto)
        GROUP BY p.id_producto
        HAVING p.existencia <> COALESCE(SUM(m.cantidad), 0)
    ) x

    UNION ALL

    SELECT 'Ventas sin detalle', COUNT(*)
    FROM pos.venta v
    WHERE NOT EXISTS (
        SELECT 1
        FROM pos.venta_detalle d
        WHERE d.id_venta = v.id_venta
    )

    UNION ALL

    SELECT 'Productos con precio menor al costo', COUNT(*)
    FROM pos.producto
    WHERE activo AND precio < costo
""")


# ==================================================
# INDICADORES DE CALIDAD
# ==================================================

total_pruebas = len(pruebas)

correctas = int(
    (pruebas.incidencias == 0).sum()
)

con_incidencias = int(
    (pruebas.incidencias > 0).sum()
)

total_incidencias = int(
    pruebas.incidencias.sum()
)

st.subheader("Estado general de calidad")

a, b, c = st.columns(3)

a.metric(
    "Pruebas realizadas",
    total_pruebas,
    border=True
)

b.metric(
    "Pruebas sin incidencias",
    correctas,
    border=True
)

c.metric(
    "Incidencias detectadas",
    total_incidencias,
    border=True
)


# ==================================================
# RESULTADO GENERAL
# ==================================================

if pruebas.empty:

    st.warning(
        "No hay resultados de las comprobaciones."
    )

elif total_incidencias == 0:

    st.success(
        "Todas las comprobaciones finalizaron "
        "sin incidencias detectadas.",
        icon=":material/verified:"
    )

else:

    st.warning(
        f"{con_incidencias} de {total_pruebas} pruebas "
        f"requieren revisión. Se detectaron "
        f"{total_incidencias} incidencias.",
        icon=":material/warning:"
    )


# ==================================================
# TABLA DE RESULTADOS
# ==================================================

st.subheader("Resultados de validación")

tabla = pruebas.copy()

tabla["Resultado"] = tabla["incidencias"].apply(
    lambda cantidad:
    "Sin incidencias" if cantidad == 0
    else "Requiere revisión"
)


def color_resultado(resultado):

    colores = {
        "Sin incidencias": "#34D399",
        "Requiere revisión": "#F87171"
    }

    return (
        f"color: {colores.get(resultado, '#F1F5F9')}; "
        "font-weight: bold;"
    )


tabla_estilizada = tabla.style.map(
    color_resultado,
    subset=["Resultado"]
)

st.dataframe(
    tabla_estilizada,
    hide_index=True,
    width="stretch",
    column_config={
        "prueba": st.column_config.TextColumn(
            "Comprobación",
            width="large"
        ),
        "incidencias": st.column_config.NumberColumn(
            "Incidencias",
            format="%d"
        ),
        "Resultado": "Resultado"
    }
)


with st.expander("¿Qué comprueba cada prueba?"):

    st.markdown("**1. Consistencia de existencias**")

    st.write(
        "Verifica que las existencias coincidan "
        "con la suma de los movimientos registrados."
    )

    st.divider()

    st.markdown("**2. Ventas sin detalle**")

    st.write(
        "Identifica ventas que no tienen "
        "productos asociados."
    )

    st.divider()

    st.markdown("**3. Precio menor al costo**")

    st.write(
        "Identifica productos activos cuyo precio "
        "de venta es inferior a su costo unitario. "
        "Estos casos requieren revisión comercial."
    )


# ==================================================
# VOLUMEN DE INFORMACIÓN
# ==================================================

st.divider()

st.subheader("Volumen de información")

st.caption(
    "Cantidad de eventos comerciales históricos "
    "disponibles para el análisis."
)

eventos = db.consultar("""
    SELECT
        (SELECT COUNT(DISTINCT ticket)
         FROM public.fact_ventas) AS ventas,

        (SELECT COUNT(DISTINCT folio)
         FROM public.fact_compras) AS compras,

        (
            EXISTS (
                SELECT 1
                FROM public.fact_ventas
                WHERE ticket LIKE 'SIMV-A-%'
            )
            OR EXISTS (
                SELECT 1
                FROM public.fact_compras
                WHERE folio LIKE 'SIMC-A-%'
            )
        ) AS contiene_simulados
""")

ventas = int(eventos.iloc[0]["ventas"])
compras = int(eventos.iloc[0]["compras"])

contiene_simulados = bool(
    eventos.iloc[0]["contiene_simulados"]
)

total_eventos = ventas + compras

META = 1000

porcentaje = total_eventos / META * 100

a, b, c = st.columns(3)

a.metric(
    "Eventos de ventas",
    f"{ventas:,}",
    border=True
)

b.metric(
    "Eventos de compras",
    f"{compras:,}",
    border=True
)

c.metric(
    "Total de eventos",
    f"{total_eventos:,}",
    border=True
)


with st.container(border=True):

    if total_eventos >= META:

        st.success(
            "El volumen de información alcanza "
            "o supera los 1,000 eventos.",
            icon=":material/check_circle:"
        )

    else:

        st.warning(
            f"Faltan {META - total_eventos:,} eventos "
            "para alcanzar el objetivo de información.",
            icon=":material/warning:"
        )

    a, b = st.columns(2)

    a.markdown("**Objetivo de volumen**")

    b.markdown(f"**{porcentaje:.1f}%**")

    st.progress(
        min(total_eventos / META, 1.0)
    )

    st.caption(
        f"{total_eventos:,} eventos disponibles "
        f"de un objetivo de {META:,}."
    )

st.caption(
    "Se contabilizan tickets de venta y folios "
    "de compra únicos del historial comercial."
)

if contiene_simulados:

    st.caption(
        "Nota: el historial incluye datos simulados "
        "para evaluación académica. Los totales "
        "combinados no representan únicamente "
        "operaciones reales."
    )


# ==================================================
# LIMITACIONES DE LA INFORMACIÓN
# ==================================================

st.divider()

st.subheader("Limitaciones de la información")

with st.container(border=True):

    st.markdown("#### Historial de inventario")

    st.warning(
        "No se dispone de cierres diarios "
        "de inventario.",
        icon=":material/warning:"
    )

    st.caption(
        "Las existencias actuales permiten identificar "
        "productos agotados, pero no determinar "
        "cuánto tiempo permanecieron sin stock."
    )


with st.container(border=True):

    st.markdown("#### Alcance del análisis")

    st.info(
        "Los resultados dependen de la información "
        "registrada en las fuentes disponibles.",
        icon=":material/info:"
    )

    st.caption(
        "La ausencia de incidencias no garantiza "
        "que todos los datos sean completos "
        "o correctos."
    )


# ==================================================
# EXPORTACIÓN DE RESULTADOS
# ==================================================

st.divider()

with st.container(border=True):

    st.subheader("Exportar resultados")

    st.caption(
        "Descarga las comprobaciones de calidad "
        "para la documentación del proyecto."
    )

    st.download_button(
        "Descargar resultados CSV",
        tabla.to_csv(index=False).encode("utf-8-sig"),
        "calidad_datos.csv",
        "text/csv",
        icon=":material/download:"
    )


# ==================================================
# INFORMACIÓN DE LOS DATOS
# ==================================================

with st.expander("Información y alcance de los datos"):

    st.write(
        "**Fuente:** PostgreSQL — Top Sport BI."
    )

    st.write(
        "**Tablas consultadas:** pos.producto, "
        "pos.movimiento, pos.venta, pos.venta_detalle, "
        "fact_ventas y fact_compras."
    )

    st.write(
        "**Unidades:** Pruebas, incidencias "
        "y eventos comerciales."
    )

    st.write(
        "**Periodo:** Historial comercial disponible "
        "y estado actual de los registros."
    )

    st.write(
        "**Última carga:** No registrada "
        "en las fuentes consultadas."
    )

    if contiene_simulados:

        st.write(
            "**Naturaleza de los datos:** "
            "Historial original complementado "
            "con datos simulados."
        )
