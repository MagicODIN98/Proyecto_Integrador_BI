
from datetime import timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

import db


# ==================================================
# ENCABEZADO
# ==================================================

st.title("Resumen ejecutivo")

st.caption(
    "Panorama general del rendimiento comercial de Top Sport."
)


# ==================================================
# CONSULTAS ORIGINALES
# ==================================================

v = db.consultar("""
    SELECT v.fecha, v.piezas,
           v.importe::float AS importe,
           v.ganancia::float AS ganancia,
           p.seccion, p.marca
    FROM pos.v_ventas v
    JOIN pos.producto p USING (id_producto)
""")

c = db.consultar("""
    SELECT d.fecha,
           f.importe_compra::float AS importe,
           p.seccion, p.marca
    FROM fact_compras f
    JOIN dim_fecha d USING (id_fecha)
    JOIN dim_producto p USING (id_producto)
""")

inv = db.productos()

v["fecha"] = pd.to_datetime(v["fecha"])
c["fecha"] = pd.to_datetime(c["fecha"])

fechas = pd.concat([v.fecha, c.fecha]).dropna()


# ==================================================
# RESTABLECER FILTROS
# ==================================================

def restablecer():

    st.session_state["resumen_rango"] = "Todo el historial"
    st.session_state["resumen_seccion"] = []
    st.session_state["resumen_marca"] = []

    if not fechas.empty:

        st.session_state["resumen_desde"] = fechas.min().date()
        st.session_state["resumen_hasta"] = fechas.max().date()


# ==================================================
# FILTROS INTERACTIVOS
# ==================================================

with st.container(border=True):

    encabezado, boton = st.columns([4, 1])

    encabezado.markdown("#### Filtros de análisis")

    boton.button(
        "Restablecer",
        icon=":material/refresh:",
        on_click=restablecer,
        width="stretch"
    )

    periodo = ()

    if not fechas.empty:

        minimo = fechas.min().date()
        maximo = fechas.max().date()

        rango = st.radio(
            "Periodo de análisis",
            [
                "Todo el historial",
                "Últimos 30 días",
                "Últimos 90 días",
                "Personalizado"
            ],
            horizontal=True,
            key="resumen_rango"
        )

        if rango == "Últimos 30 días":

            inicio = max(
                minimo,
                maximo - timedelta(days=29)
            )

            fin = maximo

        elif rango == "Últimos 90 días":

            inicio = max(
                minimo,
                maximo - timedelta(days=89)
            )

            fin = maximo

        elif rango == "Personalizado":

            a, b = st.columns(2)

            inicio = a.date_input(
                "Fecha inicial",
                value=minimo,
                min_value=minimo,
                max_value=maximo,
                format="DD/MM/YYYY",
                key="resumen_desde"
            )

            fin = b.date_input(
                "Fecha final",
                value=maximo,
                min_value=minimo,
                max_value=maximo,
                format="DD/MM/YYYY",
                key="resumen_hasta"
            )

        else:

            inicio = minimo
            fin = maximo

        if inicio > fin:

            st.warning(
                "La fecha inicial no puede ser "
                "posterior a la fecha final."
            )

            st.stop()

        periodo = (inicio, fin)

        st.info(
            f"Periodo seleccionado: "
            f"{inicio.strftime('%d/%m/%Y')} al "
            f"{fin.strftime('%d/%m/%Y')} · "
            f"{(fin - inicio).days + 1} días",
            icon=":material/calendar_month:"
        )

        st.caption(
            "Los rangos rápidos se calculan desde "
            "la última fecha comercial registrada."
        )

    else:

        st.info("No hay fechas comerciales disponibles.")

    a, b = st.columns(2)

    secciones = a.multiselect(
        "Sección",
        sorted(inv.seccion.dropna().unique()),
        placeholder="Todas las secciones",
        key="resumen_seccion"
    )

    marcas = b.multiselect(
        "Marca",
        sorted(inv.marca.dropna().unique()),
        placeholder="Todas las marcas",
        key="resumen_marca"
    )


# ==================================================
# APLICACIÓN DE FILTROS
# ==================================================

def filtrar(df, con_fecha=True):

    if con_fecha and len(periodo) == 2:

        df = df[
            df.fecha.between(
                pd.Timestamp(periodo[0]),
                pd.Timestamp(periodo[1])
            )
        ]

    if secciones:
        df = df[df.seccion.isin(secciones)]

    if marcas:
        df = df[df.marca.isin(marcas)]

    return df


v = filtrar(v)
c = filtrar(c)
inv = filtrar(inv, con_fecha=False)


# ==================================================
# INDICADORES EJECUTIVOS
# ==================================================

ingresos = v.importe.sum()
ganancia = v.ganancia.sum()
unidades = v.piezas.sum()

margen = (
    100 * ganancia / ingresos
    if ingresos != 0 else None
)

valor_inventario = (
    inv.existencia * inv.costo
).sum()

stock = inv.existencia.sum()

SIN = "Sin datos"


def moneda(valor):
    return f"${valor:,.2f}"


st.subheader("Rendimiento comercial")

a, b, d = st.columns(3)

a.metric(
    "Ingresos por ventas",
    moneda(ingresos) if not v.empty else SIN,
    border=True,
    help="Importe cobrado después de descuentos."
)

b.metric(
    "Ganancia bruta",
    moneda(ganancia) if not v.empty else SIN,
    border=True,
    help="Ganancia antes de gastos operativos e impuestos."
)

d.metric(
    "Margen bruto",
    f"{margen:.2f}%" if margen is not None else SIN,
    border=True,
    help="Ganancia bruta dividida entre ingresos por ventas."
)


st.subheader("Operación e inventario")

a, b, d = st.columns(3)

a.metric(
    "Unidades vendidas",
    f"{unidades:,.0f}" if not v.empty else SIN,
    border=True
)

b.metric(
    "Valor del inventario al costo",
    moneda(valor_inventario) if not inv.empty else SIN,
    border=True
)

d.metric(
    "Stock disponible",
    f"{stock:,.0f} piezas" if not inv.empty else SIN,
    border=True
)

st.caption(
    "Las existencias actuales no se modifican "
    "con el filtro de fechas."
)


# ==================================================
# CONFIGURACIÓN VISUAL DE GRÁFICAS
# ==================================================

def mostrar_grafica(fig):

    fig.update_layout(
        height=380,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=65, b=25),
        title=dict(x=0.03, font=dict(size=18)),
        font=dict(size=12),
        legend=dict(
            orientation="h",
            y=1.02,
            x=0
        ),
        legend_title_text="",
        xaxis_title=None,
        yaxis_title=None
    )

    st.plotly_chart(
        fig,
        theme="streamlit",
        config={
            "displaylogo": False,
            "responsive": True
        }
    )


# ==================================================
# VISUALIZACIONES
# ==================================================

st.divider()

st.subheader("Panorama del negocio")

izquierda, derecha = st.columns([1.6, 1])


# ==================================================
# VENTAS Y COMPRAS
# ==================================================

with izquierda:

    if v.empty and c.empty:

        st.info(
            "No hay registros de ventas ni compras "
            "con los filtros seleccionados."
        )

    else:

        ventas_mes = (
            v.groupby(
                pd.Grouper(key="fecha", freq="MS")
            ).importe.sum().rename("Ventas")
        )

        compras_mes = (
            c.groupby(
                pd.Grouper(key="fecha", freq="MS")
            ).importe.sum().rename("Compras")
        )

        comparacion = pd.concat(
            [ventas_mes, compras_mes],
            axis=1
        ).sort_index()

        if len(periodo) == 2:

            meses = pd.date_range(
                pd.Timestamp(periodo[0])
                .to_period("M").start_time,
                pd.Timestamp(periodo[1])
                .to_period("M").start_time,
                freq="MS"
            )

            comparacion = comparacion.reindex(meses)

        comparacion = (
            comparacion.fillna(0)
            .rename_axis("Mes")
            .reset_index()
        )

        fig = px.bar(
            comparacion,
            x="Mes",
            y=["Ventas", "Compras"],
            barmode="group",
            title="Ventas y compras por mes (MXN)",
            color_discrete_sequence=[
                "#3B82F6",
                "#818CF8"
            ]
        )

        fig.update_traces(
            hovertemplate=(
                "%{x|%m/%Y}<br>"
                "$%{y:,.2f}"
                "<extra>%{fullData.name}</extra>"
            )
        )

        fig.update_yaxes(
            tickprefix="$",
            gridcolor="rgba(148,163,184,0.15)"
        )

        fig.update_xaxes(
            tickformat="%m/%Y",
            showgrid=False
        )

        mostrar_grafica(fig)

        st.caption(
            "Las compras corresponden al historial "
            "cargado desde Excel. Un cero indica que "
            "no hay importes registrados en ese mes. "
            "La diferencia entre ventas y compras "
            "no representa la ganancia."
        )


# ==================================================
# ESTADO DEL INVENTARIO
# ==================================================

with derecha:

    if inv.empty:

        st.info(
            "No hay productos con los filtros seleccionados."
        )

    else:

        disponibles = int(
            (inv.existencia > 0).sum()
        )

        agotados = int(
            (inv.existencia == 0).sum()
        )

        estado = pd.DataFrame({
            "Estado": [
                "Disponibles",
                "Agotadas"
            ],
            "Referencias": [
                disponibles,
                agotados
            ]
        })

        fig = px.pie(
            estado,
            names="Estado",
            values="Referencias",
            title="Estado del inventario",
            hole=0.70,
            color="Estado",
            color_discrete_map={
                "Disponibles": "#3B82F6",
                "Agotadas": "#F59E0B"
            }
        )

        fig.update_traces(
            textinfo="percent",
            hovertemplate=(
                "%{label}<br>"
                "%{value} referencias<br>"
                "%{percent}<extra></extra>"
            )
        )

        fig.add_annotation(
            text=(
                f"<b>{len(inv):,}</b>"
                "<br>Referencias"
            ),
            x=0.5,
            y=0.5,
            font=dict(
                size=20,
                color="#F1F5F9"
            ),
            showarrow=False
        )

        mostrar_grafica(fig)

        st.caption(
            "Distribución de referencias según "
            "su existencia actual."
        )


# ==================================================
# INFORMACIÓN DE LOS DATOS
# ==================================================

st.divider()

with st.expander("Información y alcance de los datos"):

    st.write("**Fuente:** PostgreSQL — Top Sport BI.")

    if len(periodo) == 2:

        st.write(
            "**Periodo seleccionado:** "
            f"{periodo[0].strftime('%d/%m/%Y')} al "
            f"{periodo[1].strftime('%d/%m/%Y')}"
        )

    else:

        st.write("**Periodo:** Sin fechas disponibles.")

    st.write(
        "**Unidades:** Pesos mexicanos (MXN), "
        "piezas, referencias y porcentajes."
    )

    st.write(
        "**Última carga:** No registrada en "
        "las fuentes consultadas."
    )

    if not fechas.empty:

        st.write(
            "**Última fecha comercial registrada:** "
            f"{fechas.max().strftime('%d/%m/%Y')}"
        )

    st.write(
        "**Limitación:** El inventario representa "
        "las existencias actuales, no un historial "
        "diario de existencias."
    )

    st.write(
        "**Modelo:** Ventas históricas, ventas POS, "
        "compras históricas y catálogo de productos."
    )
