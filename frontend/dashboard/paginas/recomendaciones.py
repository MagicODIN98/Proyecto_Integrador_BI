
from datetime import timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

import db


# ==================================================
# ENCABEZADO
# ==================================================

st.title("Recomendaciones")

st.caption(
    "Apoyo a la toma de decisiones y planificación "
    "del abastecimiento de Top Sport."
)


# ==================================================
# CONSULTAS
# ==================================================

inv = db.productos().copy()

ventas = db.consultar("""
    SELECT id_producto, fecha, piezas, ticket
    FROM pos.v_ventas
    WHERE COALESCE(ticket, '') NOT LIKE 'SIMV-%'
""")

ventas["fecha"] = pd.to_datetime(ventas["fecha"])
ventas["piezas"] = pd.to_numeric(ventas["piezas"])


# ==================================================
# RESTABLECER FILTROS
# ==================================================

def restablecer():

    st.session_state["rec_periodo"] = "Últimos 90 días"
    st.session_state["rec_seccion"] = []
    st.session_state["rec_marca"] = []
    st.session_state["rec_prioridad"] = "Todas"


# ==================================================
# FILTROS
# ==================================================

with st.container(border=True):

    encabezado, boton = st.columns([4, 1])

    encabezado.markdown("#### Configuración del análisis")

    boton.button(
        "Restablecer",
        icon=":material/refresh:",
        on_click=restablecer,
        width="stretch"
    )

    periodo = st.radio(
        "Historial de demanda",
        [
            "Últimos 30 días",
            "Últimos 90 días",
            "Últimos 180 días",
            "Todo el historial"
        ],
        index=1,
        horizontal=True,
        key="rec_periodo"
    )

    a, b = st.columns(2)

    secciones = a.multiselect(
        "Sección",
        sorted(inv.seccion.dropna().unique()),
        placeholder="Todas las secciones",
        key="rec_seccion"
    )

    marcas = b.multiselect(
        "Marca",
        sorted(inv.marca.dropna().unique()),
        placeholder="Todas las marcas",
        key="rec_marca"
    )


# ==================================================
# HISTORIAL DE DEMANDA
# ==================================================

historial = ventas.copy()

fechas = historial.fecha.dropna()

if not fechas.empty:

    minimo = fechas.min().date()
    fin = fechas.max().date()

    dias = {
        "Últimos 30 días": 30,
        "Últimos 90 días": 90,
        "Últimos 180 días": 180
    }.get(periodo)

    inicio = (
        minimo if dias is None
        else max(minimo, fin - timedelta(days=dias - 1))
    )

    historial = historial[
        historial.fecha.between(
            pd.Timestamp(inicio),
            pd.Timestamp(fin)
        )
    ]

    st.caption(
        f"Periodo de demanda: "
        f"{inicio.strftime('%d/%m/%Y')} al "
        f"{fin.strftime('%d/%m/%Y')}."
    )

else:

    st.warning(
        "No existe historial de ventas disponible "
        "para evaluar la demanda."
    )


# ==================================================
# DEMANDA POR PRODUCTO
# ==================================================

demanda = (
    historial.groupby("id_producto", as_index=False)
    .agg(
        unidades_vendidas=("piezas", "sum"),
        ultima_venta=("fecha", "max")
    )
)

vista = inv.merge(
    demanda,
    on="id_producto",
    how="left",
    validate="one_to_one"
)

vista["unidades_vendidas"] = (
    vista["unidades_vendidas"]
    .fillna(0)
    .astype(int)
)

if secciones:
    vista = vista[vista.seccion.isin(secciones)]

if marcas:
    vista = vista[vista.marca.isin(marcas)]

vista = vista.copy()


# ==================================================
# CLASIFICACIÓN DE PRIORIDADES
# ==================================================

def clasificar(producto):

    existencia = producto["existencia"]
    minimo = producto["stock_minimo"]
    demanda = producto["unidades_vendidas"]

    if existencia == 0 and demanda > 0:
        return "Prioridad alta"

    if existencia <= minimo and demanda > 0:
        return "Prioridad media"

    if existencia <= minimo:
        return "Revisar demanda"

    return "Stock suficiente"


vista["Prioridad"] = (
    vista.apply(clasificar, axis=1)
    if not vista.empty
    else pd.Series(dtype="str")
)

acciones = {
    "Prioridad alta": "Evaluar resurtido prioritario.",
    "Prioridad media": "Planificar próxima reposición.",
    "Revisar demanda": "Revisar rotación antes de comprar.",
    "Stock suficiente": "Mantener seguimiento del inventario."
}

vista["Recomendación"] = vista["Prioridad"].map(acciones)


# ==================================================
# INDICADORES
# ==================================================

conteos = vista["Prioridad"].value_counts()

alta = int(conteos.get("Prioridad alta", 0))
media = int(conteos.get("Prioridad media", 0))
revision = int(conteos.get("Revisar demanda", 0))
suficiente = int(conteos.get("Stock suficiente", 0))

st.subheader("Estado de abastecimiento")

a, b, c, d = st.columns(4)

a.metric("Prioridad alta", alta, border=True)
b.metric("Prioridad media", media, border=True)
c.metric("Revisar demanda", revision, border=True)
d.metric("Stock suficiente", suficiente, border=True)

if vista.empty:

    st.info("No hay productos con los filtros seleccionados.")

elif alta > 0:

    st.warning(
        f"Hay {alta} referencias agotadas con demanda "
        "registrada. Conviene revisar su resurtido."
    )

elif media > 0:

    st.info(
        f"Hay {media} referencias con stock bajo "
        "y demanda registrada."
    )

elif historial.empty:

    st.info(
        "No hay ventas en el periodo para determinar "
        "prioridades de resurtido según la demanda."
    )

else:

    st.success(
        "No se detectaron prioridades altas o medias "
        "con los criterios seleccionados."
    )


# ==================================================
# COLORES Y ESTILOS
# ==================================================

colores = {
    "Prioridad alta": "#F87171",
    "Prioridad media": "#FBBF24",
    "Revisar demanda": "#60A5FA",
    "Stock suficiente": "#34D399"
}


def mostrar_grafica(fig, altura=400):

    fig.update_layout(
        height=altura,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=15, r=25, t=65, b=50),
        title=dict(x=0.02, font=dict(size=18)),
        legend_title_text="",
        legend=dict(orientation="h", y=-0.15),
        xaxis_title=None,
        yaxis_title=None,
        font=dict(size=12)
    )

    fig.update_xaxes(
        gridcolor="rgba(148,163,184,0.15)",
        automargin=True
    )

    fig.update_yaxes(automargin=True)

    st.plotly_chart(
        fig,
        theme="streamlit",
        config={
            "displaylogo": False,
            "responsive": True
        }
    )


# ==================================================
# GRÁFICA DE PRIORIDADES
# ==================================================

st.divider()

st.subheader("Análisis de prioridades")

pendientes = vista[
    vista.Prioridad != "Stock suficiente"
]

if pendientes.empty:

    st.info("No hay referencias que requieran revisión.")

else:

    datos = (
        pendientes.groupby(
            ["seccion", "Prioridad"],
            as_index=False
        )
        .size()
        .rename(columns={"size": "Referencias"})
    )

    fig = px.bar(
        datos,
        x="Referencias",
        y="seccion",
        color="Prioridad",
        orientation="h",
        barmode="stack",
        title="Necesidades de abastecimiento por sección",
        color_discrete_map=colores,
        category_orders={
            "Prioridad": [
                "Prioridad alta",
                "Prioridad media",
                "Revisar demanda"
            ]
        }
    )

    fig.update_traces(
        hovertemplate=(
            "%{y}<br>"
            "%{x} referencias"
            "<extra>%{fullData.name}</extra>"
        )
    )

    mostrar_grafica(fig)


# ==================================================
# TABLA DE RECOMENDACIONES
# ==================================================

st.divider()

st.subheader("Recomendaciones por producto")

prioridad = st.selectbox(
    "Filtrar por prioridad",
    [
        "Todas",
        "Prioridad alta",
        "Prioridad media",
        "Revisar demanda",
        "Stock suficiente"
    ],
    key="rec_prioridad"
)

resultado = vista.copy()

if prioridad != "Todas":

    resultado = resultado[
        resultado.Prioridad == prioridad
    ].copy()

orden = {
    "Prioridad alta": 1,
    "Prioridad media": 2,
    "Revisar demanda": 3,
    "Stock suficiente": 4
}

resultado["orden"] = resultado.Prioridad.map(orden)

resultado = resultado.sort_values(
    ["orden", "unidades_vendidas"],
    ascending=[True, False]
)


def color_prioridad(valor):

    return (
        f"color: {colores.get(valor, '#F1F5F9')}; "
        "font-weight: bold;"
    )


if resultado.empty:

    st.info("No hay productos para esta prioridad.")

else:

    tabla = resultado[[
        "sku",
        "descripcion",
        "marca",
        "seccion",
        "existencia",
        "stock_minimo",
        "unidades_vendidas",
        "ultima_venta",
        "Prioridad",
        "Recomendación"
    ]].copy()

    tabla_estilizada = tabla.style.map(
        color_prioridad,
        subset=["Prioridad"]
    )

    st.caption(
        f"{len(tabla):,} referencias encontradas."
    )

    st.dataframe(
        tabla_estilizada,
        hide_index=True,
        width="stretch",
        height=480,
        column_config={
            "sku": "SKU",
            "descripcion": "Modelo",
            "marca": "Marca",
            "seccion": "Sección",
            "existencia": "Stock actual",
            "stock_minimo": "Stock mínimo",
            "unidades_vendidas": "Piezas vendidas",
            "ultima_venta": st.column_config.DatetimeColumn(
                "Última venta del periodo",
                format="DD/MM/YYYY"
            ),
            "Prioridad": "Prioridad",
            "Recomendación": "Acción sugerida"
        }
    )

    st.download_button(
        "Descargar recomendaciones CSV",
        tabla.to_csv(index=False).encode("utf-8-sig"),
        "recomendaciones.csv",
        "text/csv",
        icon=":material/download:"
    )


# ==================================================
# ACCIONES EMPRESARIALES
# ==================================================

st.divider()

st.subheader("Acciones sugeridas")

if alta > 0:

    with st.container(border=True):

        st.markdown("#### 🔴 Resurtido prioritario")

        st.write(
            f"Revisar las {alta} referencias agotadas "
            "que presentan demanda histórica."
        )

        st.caption(
            "Responsable sugerido: encargado de compras. "
            "Plazo: próxima revisión de abastecimiento."
        )

if media > 0:

    with st.container(border=True):

        st.markdown("#### 🟡 Prevenir agotamientos")

        st.write(
            f"Evaluar la reposición de {media} referencias "
            "con existencias bajas y ventas registradas."
        )

        st.caption(
            "Indicador de seguimiento: referencias agotadas."
        )

if revision > 0:

    with st.container(border=True):

        st.markdown("#### 🔵 Revisar la demanda")

        st.write(
            f"Analizar {revision} referencias con stock "
            "bajo o agotado, sin ventas registradas "
            "en el periodo seleccionado."
        )

        st.caption(
            "Considerar la demanda y temporada "
            "antes de realizar nuevas compras."
        )

if alta == 0 and media == 0 and revision == 0:

    st.info(
        "No hay acciones prioritarias con los filtros actuales."
    )


# ==================================================
# METODOLOGÍA
# ==================================================

with st.expander("¿Cómo se generan las recomendaciones?"):

    st.write(
        "**Prioridad alta:** producto agotado "
        "con demanda registrada."
    )

    st.write(
        "**Prioridad media:** existencia positiva "
        "igual o inferior al mínimo, con demanda."
    )

    st.write(
        "**Revisar demanda:** existencia igual o inferior "
        "al mínimo, sin ventas durante el periodo."
    )

    st.write(
        "**Stock suficiente:** existencia superior al mínimo."
    )

    st.write(
        "**Fuente:** PostgreSQL — Top Sport BI."
    )

    st.write(
        "**Alcance:** historial original de ventas "
        "y operaciones registradas en el punto de venta."
    )

    st.write(
        "**Unidades:** piezas y referencias."
    )

    st.write(
        "**Última carga:** no registrada."
    )

    st.write(
        "**Limitaciones:** las recomendaciones se basan "
        "en existencias actuales y demanda histórica. "
        "No constituyen predicciones de ventas."
    )

    st.write(
        "No se consideran tiempos de entrega, presupuestos, "
        "pedidos pendientes ni ventas perdidas por agotamiento."
    )

    st.write(
        "Las recomendaciones no generan compras "
        "ni modifican el inventario automáticamente."
    )
