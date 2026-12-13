
"""Interfaz de inventario Top Sport BI."""

import pandas as pd
import plotly.express as px
import streamlit as st

from inventario import (
    consultar_inventario,
    preparar_inventario,
    indicadores,
    controles
)


def mostrar_inventario():

    st.header("📦 Inventario Top Sport")

    st.caption(
        "Control y análisis de existencias | PostgreSQL"
    )

    # CONEXION AUTOMATICA

    actualizar = st.button(
        "🔄 Actualizar inventario",
        key="inv_actualizar"
    )

    if actualizar or "inv_datos_auto" not in st.session_state:

        st.session_state.pop("inv_datos_auto", None)

        try:
            config = dict(st.secrets["postgres"])

            with st.spinner("Consultando inventario..."):

                st.session_state["inv_datos_auto"] = (
                    consultar_inventario(**config)
                )

        except Exception as error:

            st.error(
                "No se pudo conectar a PostgreSQL. "
                f"Tipo de error: {type(error).__name__}. "
                "Revisa el archivo secrets.toml."
            )

            return

    datos = st.session_state["inv_datos_auto"]

    if datos.empty:
        st.warning("No hay registros en PostgreSQL.")
        return

    st.success(
        f"PostgreSQL conectado | "
        f"{len(datos):,} registros obtenidos"
    )

    # CORTE DE INVENTARIO

    cortes = sorted(
        datos["id_fecha"].dropna().unique().tolist()
    )

    if not cortes:
        st.error("No existen cortes de inventario válidos.")
        return

    corte = st.selectbox(
        "Corte de inventario",
        cortes,
        key="inv_corte_auto"
    )

    try:

        df = preparar_inventario(datos, corte)

    except Exception as error:

        st.error(
            f"Error al procesar el inventario: {error}"
        )

        return

    st.caption(
        f"Productos en el corte seleccionado: {len(df)}"
    )

    # FILTROS

    st.subheader("Filtros de inventario")

    a, b, c = st.columns(3)

    seccion = a.selectbox(
        "Sección",
        ["Todas"] + sorted(
            df["seccion"].dropna().astype(str)
            .unique().tolist()
        ),
        key="inv_seccion_auto"
    )

    marca = b.selectbox(
        "Marca",
        ["Todas"] + sorted(
            df["marca"].dropna().astype(str)
            .unique().tolist()
        ),
        key="inv_marca_auto"
    )

    estado = c.selectbox(
        "Estado",
        ["Todos", "Agotado", "Stock bajo",
         "Bien", "Dato inválido"],
        key="inv_estado_auto"
    )

    buscar = st.text_input(
        "Buscar producto por SKU o descripción",
        key="inv_buscar_auto"
    ).strip()

    vista = df.copy()

    if seccion != "Todas":
        vista = vista[
            vista["seccion"].astype(str) == seccion
        ]

    if marca != "Todas":
        vista = vista[
            vista["marca"].astype(str) == marca
        ]

    if estado != "Todos":
        vista = vista[
            vista["estado_calculado"] == estado
        ]

    if buscar:

        mascara = (
            vista["sku"].fillna("").astype(str)
            .str.contains(buscar, case=False, regex=False)

            | vista["descripcion"].fillna("").astype(str)
            .str.contains(buscar, case=False, regex=False)
        )

        vista = vista[mascara]

    st.info(
        f"Mostrando {len(vista)} de {len(df)} productos."
    )

    if vista.empty:
        st.warning("No hay productos con estos filtros.")
        return

    # INDICADORES

    kpi = indicadores(vista)

    def entero(valor):
        return (
            "N/A" if pd.isna(valor)
            else f"{valor:,.0f}"
        )

    def dinero(valor):
        return (
            "N/A" if pd.isna(valor)
            else f"${valor:,.2f}"
        )

    st.subheader("Resumen de inventario")

    a, b, c = st.columns(3)

    a.metric(
        "Total de productos",
        entero(kpi["productos"])
    )

    b.metric(
        "Unidades disponibles",
        entero(kpi["stock"])
    )

    c.metric(
        "Valor del inventario",
        dinero(kpi["valor"])
    )

    d, e, f = st.columns(3)

    d.metric(
        "Productos agotados",
        entero(kpi["agotados"])
    )

    e.metric(
        "Stock bajo",
        entero(kpi["bajo"])
    )

    f.metric(
        "Stock suficiente",
        entero(kpi["bien"])
    )

    g, h, i = st.columns(3)

    g.metric(
        "Stock inicial",
        entero(kpi["stock_inicial"])
    )

    h.metric(
        "Entradas",
        entero(kpi["entradas"])
    )

    i.metric(
        "Salidas",
        entero(kpi["salidas"])
    )

    porcentaje = kpi["porcentaje_agotado"]

    if porcentaje is not None:
        st.write(
            f"**Productos agotados: {porcentaje:.2f}%** "
            "de los productos con stock válido."
        )

    if kpi["invalidos"]:
        st.warning(
            f"Productos con datos inválidos: "
            f"{kpi['invalidos']}"
        )

    st.caption(
        "El valor del inventario se calcula al costo. "
        "Los registros inválidos se excluyen "
        "de los cálculos correspondientes."
    )

    # TABLA DE INVENTARIO

    st.divider()

    st.subheader("Detalle de productos")

    columnas = [
        "sku",
        "descripcion",
        "seccion",
        "marca",
        "stock_inicial",
        "entradas",
        "salidas",
        "stock_disponible",
        "stock_minimo",
        "costo_unitario",
        "precio_unitario",
        "valor_calculado",
        "situacion",
        "estado_calculado"
    ]

    tabla = vista[columnas].copy()

    tabla.columns = [
        "SKU",
        "Descripción",
        "Sección",
        "Marca",
        "Stock inicial",
        "Entradas",
        "Salidas",
        "Disponible",
        "Stock mínimo",
        "Costo unitario",
        "Precio unitario",
        "Valor al costo",
        "Situación registrada",
        "Estado calculado"
    ]

    st.dataframe(
        tabla,
        hide_index=True,
        use_container_width=True,
        height=400
    )

    st.download_button(
        "Descargar inventario CSV",
        tabla.to_csv(index=False).encode("utf-8-sig"),
        "inventario_top_sport.csv",
        "text/csv",
        key="inv_descargar_auto"
    )

    # GRAFICAS

    st.divider()
    st.subheader("Análisis de existencias")

    izquierda, derecha = st.columns(2)

    with izquierda:

        distribucion = (
            vista.groupby("estado_calculado")
            .size()
            .reset_index(name="Productos")
        )

        fig = px.pie(
            distribucion,
            names="estado_calculado",
            values="Productos",
            hole=0.45,
            title="Estado del inventario",
            color="estado_calculado",
            color_discrete_map={
                "Agotado": "#DC2626",
                "Stock bajo": "#F59E0B",
                "Bien": "#16A34A",
                "Dato inválido": "#777777"
            }
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with derecha:

        stock = (
            vista.loc[vista["stock_valido"]]
            .assign(
                seccion=lambda x:
                x["seccion"].fillna("Sin dato")
            )
            .groupby(
                "seccion",
                as_index=False
            )["stock_disponible"].sum()
        )

        if not stock.empty:

            fig = px.bar(
                stock.sort_values("stock_disponible"),
                x="stock_disponible",
                y="seccion",
                orientation="h",
                title="Existencias por sección",
                labels={
                    "stock_disponible": "Unidades",
                    "seccion": "Sección"
                },
                color_discrete_sequence=["#2563EB"]
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    # ALERTAS DE INVENTARIO

    st.divider()
    st.subheader("Alertas de inventario")

    alertas = vista[
        vista["estado_calculado"].isin(
            ["Agotado", "Stock bajo"]
        )
    ]

    if not alertas.empty:

        st.warning(
            f"{len(alertas)} productos requieren "
            "revisión de existencias."
        )

        st.dataframe(
            alertas[[
                "sku",
                "descripcion",
                "marca",
                "stock_disponible",
                "stock_minimo",
                "estado_calculado"
            ]],
            hide_index=True,
            use_container_width=True
        )

    else:
        st.success("No hay alertas de stock en esta selección.")

    # CALIDAD DEL INVENTARIO

    with st.expander("Control de calidad del inventario"):

        control = controles(df)

        st.caption("Validaciones del corte completo.")

        st.dataframe(
            pd.DataFrame(
                list(control.items()),
                columns=["Validación", "Observaciones"]
            ),
            hide_index=True,
            use_container_width=True
        )

        if any(control.values()):

            st.warning(
                "Se encontraron inconsistencias. "
                "Revisa los datos de origen."
            )

        else:

            st.success(
                "Sin inconsistencias en las "
                "validaciones realizadas."
            )
