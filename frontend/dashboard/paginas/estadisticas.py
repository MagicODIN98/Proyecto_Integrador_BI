
from datetime import timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

import db


# ==================================================
# ENCABEZADO
# ==================================================

st.title("Estadísticas")

st.caption(
    "Análisis detallado de ventas, rentabilidad e inventario."
)


# ==================================================
# CONSULTAS ORIGINALES
# ==================================================

v = db.consultar("""
    SELECT v.*, p.sku, p.descripcion, p.seccion, p.marca FROM (
        SELECT d.fecha, f.id_producto, f.piezas, f.descuento::float,
               f.importe_cobrado::float AS importe, f.ganancia_bruta::float AS ganancia
        FROM fact_ventas f JOIN dim_fecha d USING (id_fecha)
        UNION ALL
        SELECT (v.fecha AT TIME ZONE 'America/Mexico_City')::date, x.id_producto, x.piezas,
               x.descuento::float, (x.piezas * x.precio - x.descuento)::float,
               (x.piezas * (x.precio - x.costo) - x.descuento)::float
        FROM pos.venta v JOIN pos.venta_detalle x USING (id_venta) WHERE NOT v.cancelada
    ) v JOIN pos.producto p USING (id_producto)""")

c = db.consultar("""
    SELECT d.fecha, f.importe_compra::float AS importe, p.seccion, p.marca
    FROM fact_compras f JOIN dim_fecha d USING (id_fecha)
    JOIN dim_producto p USING (id_producto)""")

inv = db.productos()

v["fecha"] = pd.to_datetime(v.fecha)
c["fecha"] = pd.to_datetime(c.fecha)

fechas = pd.concat([v.fecha, c.fecha]).dropna()


# ==================================================
# RESTABLECER FILTROS
# ==================================================

def restablecer():

    st.session_state["est_rango"] = "Todo el historial"
    st.session_state["est_seccion"] = []
    st.session_state["est_marca"] = []
    st.session_state["est_agrupar"] = "Mes"

    if not fechas.empty:

        st.session_state["est_desde"] = fechas.min().date()
        st.session_state["est_hasta"] = fechas.max().date()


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
            key="est_rango"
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
                key="est_desde"
            )

            fin = b.date_input(
                "Fecha final",
                value=maximo,
                min_value=minimo,
                max_value=maximo,
                format="DD/MM/YYYY",
                key="est_hasta"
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

    a, b, d = st.columns(3)

    secciones = a.multiselect(
        "Sección",
        sorted(inv.seccion.dropna().unique()),
        placeholder="Todas las secciones",
        key="est_seccion"
    )

    marcas = b.multiselect(
        "Marca",
        sorted(inv.marca.dropna().unique()),
        placeholder="Todas las marcas",
        key="est_marca"
    )

    agrupar = d.selectbox(
        "Agrupar gráficas por",
        ["Mes", "Semana", "Día"],
        key="est_agrupar"
    )


# ==================================================
# FILTRADO ORIGINAL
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


v, c, inv = (
    filtrar(v),
    filtrar(c),
    filtrar(inv, con_fecha=False)
)

desc = v[v.descuento > 0]

SIN = "Sin datos"


# ==================================================
# SEIS INDICADORES ORIGINALES
# ==================================================

kpis = [
    (
        "Stock disponible",
        f"{inv.existencia.sum():,.0f} piezas"
        if len(inv) else SIN
    ),
    (
        "Referencias agotadas",
        f"{100 * (inv.existencia == 0).mean():.2f}%"
        if len(inv) else SIN
    ),
    (
        "Valor del inventario al costo",
        f"${(inv.existencia * inv.costo).sum():,.2f}"
        if len(inv) else SIN
    ),
    (
        "Unidades vendidas",
        f"{v.piezas.sum():,.0f}"
        if len(v) else SIN
    ),
    (
        "Compras a proveedores",
        f"${c.importe.sum():,.2f}"
        if len(c) else SIN
    ),
    (
        "Margen en ventas con descuento",
        f"{100 * desc.ganancia.sum() / desc.importe.sum():.2f}%"
        if desc.importe.sum() else SIN
    ),
]


st.subheader("Indicadores de inventario")

for col, (titulo, valor) in zip(st.columns(3), kpis[:3]):
    col.metric(titulo, valor, border=True)


st.subheader("Indicadores comerciales")

for col, (titulo, valor) in zip(st.columns(3), kpis[3:]):
    col.metric(titulo, valor, border=True)


st.caption(
    "Inventario: existencia actual, el periodo no lo afecta. "
    "Compras: solo el historial cargado desde el Excel."
)


# ==================================================
# ESTILO GENERAL DE GRÁFICAS
# ==================================================

def mostrar_grafica(fig, altura=380, leyenda=False):

    fig.update_layout(
        height=altura,
        title=dict(
            x=0.02,
            font=dict(size=18)
        ),
        margin=dict(l=15, r=25, t=65, b=30),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=leyenda,
        legend_title_text="",
        legend=dict(
            orientation="h",
            y=1.02,
            x=0
        ),
        xaxis_title=None,
        yaxis_title=None,
        font=dict(size=12),
        hoverlabel=dict(namelength=-1),
        bargap=0.30
    )

    fig.update_xaxes(
        gridcolor="rgba(148,163,184,0.15)",
        automargin=True
    )

    fig.update_yaxes(
        gridcolor="rgba(148,163,184,0.15)",
        automargin=True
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
# GRÁFICAS ORIGINALES REDISEÑADAS
# ==================================================

def barras(datos, x, y, titulo):

    horizontal = y in (
        "descripcion",
        "seccion",
        "marca"
    )

    if datos.empty:

        st.info(f"Sin datos para: {titulo}")
        return

    if x == "fecha":

        fig = px.line(
            datos,
            x=x,
            y=y,
            title=titulo,
            markers=True
        )

        fig.update_traces(
            line=dict(color="#3B82F6", width=3),
            marker=dict(size=7, color="#60A5FA"),
            fill="tozeroy",
            fillcolor="rgba(59,130,246,0.15)",
            hovertemplate=(
                "%{x|%d/%m/%Y}<br>"
                "Ventas: $%{y:,.2f}<extra></extra>"
            )
        )

        fig.update_yaxes(tickprefix="$")

    else:

        color = {
            "seccion": "#3B82F6",
            "marca": "#818CF8",
            "descripcion": "#06B6D4"
        }.get(y, "#3B82F6")

        fig = px.bar(
            datos,
            x=x,
            y=y,
            title=titulo,
            orientation="h" if horizontal else "v",
            color_discrete_sequence=[color]
        )

        if x == "margen":

            colores = [
                "#94A3B8" if pd.isna(valor)
                else "#10B981" if valor >= 0
                else "#EF4444"
                for valor in datos[x]
            ]

            fig.update_traces(
                marker_color=colores,
                hovertemplate=(
                    "%{y}<br>"
                    "Margen: %{x:.2f}%<extra></extra>"
                )
            )

            fig.update_xaxes(ticksuffix="%")

        elif x == "piezas":

            fig.update_traces(
                hovertemplate=(
                    "%{y}<br>"
                    "Unidades: %{x:,.0f}<extra></extra>"
                )
            )

            fig.update_xaxes(tickformat=",.0f")

        elif horizontal:

            fig.update_traces(
                hovertemplate=(
                    "%{y}<br>"
                    "Ingresos: $%{x:,.2f}<extra></extra>"
                )
            )

            fig.update_xaxes(tickprefix="$")

        if horizontal:

            fig.update_yaxes(
                categoryorder="array",
                categoryarray=datos[y].tolist(),
                showgrid=False
            )

    altura = (
        max(350, 100 + len(datos) * 30)
        if horizontal else 400
    )

    mostrar_grafica(fig, altura)


def total(campo):

    return (
        v.groupby(campo, as_index=False)
        .importe.sum()
        .sort_values("importe")
    )


# ==================================================
# ANÁLISIS COMERCIAL
# ==================================================

st.divider()

st.subheader("Comportamiento comercial")

if v.empty:

    st.info(
        "No hay ventas con los filtros seleccionados."
    )

else:

    regla = {
        "Mes": "MS",
        "Semana": "W-MON",
        "Día": "D"
    }[agrupar]

    serie = (
        v.resample(
            regla,
            on="fecha",
            label="left",
            closed="left"
        )
        .importe.sum()
        .reset_index()
    )

    barras(
        serie,
        "fecha",
        "importe",
        f"Ventas por {agrupar.lower()} (MXN)"
    )


    # ==============================================
    # INGRESOS Y GANANCIAS
    # ==============================================

    rendimiento = (
        v.resample(
            regla,
            on="fecha",
            label="left",
            closed="left"
        )[["importe", "ganancia"]]
        .sum()
        .reset_index()
        .rename(columns={
            "importe": "Ingresos",
            "ganancia": "Ganancia bruta"
        })
    )

    fig = px.bar(
        rendimiento,
        x="fecha",
        y=["Ingresos", "Ganancia bruta"],
        barmode="group",
        title=f"Ingresos y ganancias por {agrupar.lower()} (MXN)",
        color_discrete_sequence=[
            "#3B82F6",
            "#10B981"
        ]
    )

    fig.update_yaxes(tickprefix="$")

    fig.update_traces(
        hovertemplate=(
            "%{x|%d/%m/%Y}<br>"
            "$%{y:,.2f}<extra>%{fullData.name}</extra>"
        )
    )

    mostrar_grafica(fig, 400, leyenda=True)

    st.caption(
        "La ganancia bruta no incluye gastos operativos "
        "ni impuestos."
    )


    # ==============================================
    # DISTRIBUCIÓN DE INGRESOS
    # ==============================================

    st.subheader("Distribución de ingresos")

    a, b = st.columns(2)

    with a:

        barras(
            total("seccion"),
            "importe",
            "seccion",
            "Ventas por sección"
        )

    with b:

        barras(
            total("marca"),
            "importe",
            "marca",
            "Ventas por marca"
        )


    # ==============================================
    # ANÁLISIS DE PRODUCTOS
    # ==============================================

    st.subheader("Rendimiento de productos")

    a, b = st.columns(2)

    with a:

        barras(
            total("descripcion").tail(10),
            "importe",
            "descripcion",
            "10 modelos con más ingresos"
        )

    with b:

        productos = (
            v.groupby("descripcion", as_index=False)
            .piezas.sum()
            .sort_values("piezas")
            .tail(10)
        )

        barras(
            productos,
            "piezas",
            "descripcion",
            "10 modelos más vendidos"
        )


    # ==============================================
    # RENTABILIDAD
    # ==============================================

    st.subheader("Rentabilidad")

    m = v.groupby(
        "seccion",
        as_index=False
    )[["importe", "ganancia"]].sum()

    m["margen"] = (
        100 * m.ganancia /
        m.importe.where(m.importe != 0)
    )

    barras(
        m.sort_values("margen"),
        "margen",
        "seccion",
        "Margen bruto (%) por sección"
    )


# ==================================================
# DISPONIBILIDAD POR SECCIÓN
# ==================================================

st.divider()

st.subheader("Análisis de inventario")

if inv.empty:

    st.info(
        "No hay productos con los filtros seleccionados."
    )

else:

    estado = inv.copy()

    estado["Estado"] = estado["existencia"].apply(
        lambda cantidad:
        "Disponibles" if cantidad > 0 else "Agotadas"
    )

    estado = (
        estado.groupby(
            ["seccion", "Estado"],
            as_index=False
        )
        .size()
        .rename(columns={"size": "Referencias"})
    )

    fig = px.bar(
        estado,
        x="Referencias",
        y="seccion",
        color="Estado",
        orientation="h",
        barmode="stack",
        title="Disponibilidad de referencias por sección",
        color_discrete_map={
            "Disponibles": "#3B82F6",
            "Agotadas": "#F59E0B"
        },
        category_orders={
            "Estado": ["Disponibles", "Agotadas"]
        }
    )

    fig.update_traces(
        hovertemplate=(
            "%{y}<br>"
            "%{x} referencias"
            "<extra>%{fullData.name}</extra>"
        )
    )

    mostrar_grafica(fig, 420, leyenda=True)

    st.caption(
        "Cada referencia corresponde a un producto del "
        "catálogo. El filtro de fechas no modifica "
        "las existencias actuales."
    )


# ==================================================
# EXPORTACIÓN ORIGINAL
# ==================================================

st.divider()

with st.container(border=True):

    st.subheader("Exportar información")

    st.caption(
        "Descarga los registros de ventas "
        "correspondientes a los filtros seleccionados."
    )

    st.download_button(
        "Descargar CSV",
        v.to_csv(index=False).encode("utf-8-sig"),
        "ventas.csv",
        "text/csv",
        icon=":material/download:"
    )


# ==================================================
# INFORMACIÓN Y LIMITACIONES
# ==================================================

with st.expander("Información y alcance de los datos"):

    st.write(
        "**Fuente:** PostgreSQL — Top Sport BI."
    )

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
        "**Limitación:** No se dispone de cierres "
        "diarios de inventario."
    )

    st.write(
        "**Compras:** Corresponden únicamente al "
        "historial cargado desde Excel."
    )
