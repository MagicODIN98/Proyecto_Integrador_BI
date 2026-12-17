
from datetime import timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

import db


# ==================================================
# ENCABEZADO
# ==================================================

st.title("Proveedores")
st.caption("Análisis de compras, proveedores y abastecimiento de Top Sport.")


# ==================================================
# CONSULTAS DE SOLO LECTURA
# ==================================================

catalogo = db.consultar("""
    SELECT id_proveedor, nombre, linea_surtida,
           ubicacion, condicion_pago
    FROM public.dim_proveedor
    ORDER BY nombre
""")

compras = db.consultar("""
    SELECT
        f.id_compra,
        f.folio,
        d.fecha,
        pr.id_proveedor,
        pr.nombre AS proveedor,
        p.sku,
        p.descripcion,
        p.seccion,
        p.marca,
        f.piezas,
        f.costo_unitario::float AS costo_unitario,
        f.importe_compra::float AS importe
    FROM public.fact_compras f
    JOIN public.dim_fecha d USING (id_fecha)
    JOIN public.dim_proveedor pr USING (id_proveedor)
    JOIN public.dim_producto p USING (id_producto)
    ORDER BY d.fecha
""")

compras["fecha"] = pd.to_datetime(compras["fecha"])

contiene_simulados = compras["folio"].astype(str).str.startswith(
    "SIMC-A-"
).any()

fechas = compras["fecha"].dropna()

nombres = {
    int(p.id_proveedor): p.nombre
    for p in catalogo.itertuples()
}

if catalogo["nombre"].duplicated().any():
    nombres = {
        identificador: f"{nombre} ({identificador})"
        for identificador, nombre in nombres.items()
    }

compras["proveedor"] = compras["id_proveedor"].map(nombres)


# ==================================================
# RESTABLECER FILTROS
# ==================================================

def restablecer():

    st.session_state["prov_rango"] = "Todo el historial"
    st.session_state["prov_proveedores"] = []
    st.session_state["prov_secciones"] = []
    st.session_state["prov_marcas"] = []

    if not fechas.empty:
        st.session_state["prov_desde"] = fechas.min().date()
        st.session_state["prov_hasta"] = fechas.max().date()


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
            key="prov_rango"
        )

        inicio, fin = minimo, maximo

        if rango == "Últimos 30 días":
            inicio = max(minimo, maximo - timedelta(days=29))

        elif rango == "Últimos 90 días":
            inicio = max(minimo, maximo - timedelta(days=89))

        elif rango == "Personalizado":

            a, b = st.columns(2)

            inicio = a.date_input(
                "Fecha inicial",
                value=minimo,
                min_value=minimo,
                max_value=maximo,
                format="DD/MM/YYYY",
                key="prov_desde"
            )

            fin = b.date_input(
                "Fecha final",
                value=maximo,
                min_value=minimo,
                max_value=maximo,
                format="DD/MM/YYYY",
                key="prov_hasta"
            )

        if inicio > fin:

            st.warning(
                "La fecha inicial no puede ser posterior a la final."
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
            "la última fecha de compra registrada."
        )

    else:

        st.info("No hay fechas de compra disponibles.")

    a, b, c = st.columns(3)

    proveedores = a.multiselect(
        "Proveedor",
        list(nombres),
        format_func=nombres.get,
        placeholder="Todos los proveedores",
        key="prov_proveedores"
    )

    secciones = b.multiselect(
        "Sección",
        sorted(compras.seccion.dropna().unique()),
        placeholder="Todas las secciones",
        key="prov_secciones"
    )

    marcas = c.multiselect(
        "Marca",
        sorted(compras.marca.dropna().unique()),
        placeholder="Todas las marcas",
        key="prov_marcas"
    )


# ==================================================
# APLICACIÓN DE FILTROS
# ==================================================

vista = compras.copy()

if len(periodo) == 2:

    vista = vista[
        vista.fecha.between(
            pd.Timestamp(periodo[0]),
            pd.Timestamp(periodo[1])
        )
    ]

if proveedores:
    vista = vista[vista.id_proveedor.isin(proveedores)]

if secciones:
    vista = vista[vista.seccion.isin(secciones)]

if marcas:
    vista = vista[vista.marca.isin(marcas)]


# ==================================================
# INDICADORES DE COMPRAS
# ==================================================

total_proveedores = len(catalogo)

proveedores_con_compras = vista.id_proveedor.nunique()

eventos = vista.folio.nunique()

inversion = vista.importe.sum()

piezas = vista.piezas.sum()

promedio = inversion / eventos if eventos else None


st.subheader("Indicadores de abastecimiento")

a, b, c = st.columns(3)

a.metric(
    "Proveedores del catálogo",
    f"{total_proveedores:,}",
    border=True
)

b.metric(
    "Proveedores con compras",
    f"{proveedores_con_compras:,}",
    border=True
)

c.metric(
    "Eventos de compra",
    f"{eventos:,}",
    border=True
)

a, b, c = st.columns(3)

a.metric(
    "Inversión en compras",
    f"${inversion:,.2f}",
    border=True
)

b.metric(
    "Piezas adquiridas",
    f"{piezas:,.0f}",
    border=True
)

c.metric(
    "Compra promedio por folio",
    f"${promedio:,.2f}" if promedio is not None else "Sin datos",
    border=True
)

st.caption(
    "Los indicadores responden a los filtros seleccionados, "
    "excepto el total de proveedores del catálogo."
)

if contiene_simulados:
    st.caption(
        "El historial de compras incluye datos simulados "
        "para evaluación académica."
    )


# ==================================================
# ESTILO DE GRÁFICAS
# ==================================================

def mostrar_grafica(fig, altura=380, leyenda=False):

    fig.update_layout(
        height=altura,
        title=dict(
            x=0.03,
            font=dict(size=18)
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=15, r=25, t=65, b=30),
        showlegend=leyenda,
        legend_title_text="",
        legend=dict(
            orientation="h",
            y=-0.12,
            x=0
        ),
        font=dict(size=12),
        xaxis_title=None,
        yaxis_title=None,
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
# ANÁLISIS DE PROVEEDORES
# ==================================================

st.divider()

st.subheader("Rendimiento de compras")

if vista.empty:

    st.info(
        "No hay compras con los filtros seleccionados."
    )

else:

    ranking = (
        vista.groupby(
            ["id_proveedor", "proveedor"],
            as_index=False
        )
        .agg(
            importe=("importe", "sum"),
            piezas=("piezas", "sum"),
            eventos=("folio", "nunique")
        )
        .sort_values("importe", ascending=False)
    )

    ranking["participacion"] = (
        ranking.importe / inversion * 100
        if inversion != 0 else float("nan")
    )


    # ==============================================
    # COMPRAS POR PROVEEDOR
    # ==============================================

    izquierda, derecha = st.columns([1.3, 1])

    with izquierda:

        datos = ranking.sort_values("importe")

        fig = px.bar(
            datos,
            x="importe",
            y="proveedor",
            orientation="h",
            title="Compras por proveedor (MXN)",
            color_discrete_sequence=["#3B82F6"]
        )

        fig.update_traces(
            hovertemplate=(
                "%{y}<br>"
                "Compras: $%{x:,.2f}<extra></extra>"
            )
        )

        fig.update_xaxes(tickprefix="$")

        fig.update_yaxes(
            categoryorder="array",
            categoryarray=datos.proveedor.tolist(),
            showgrid=False
        )

        mostrar_grafica(
            fig,
            altura=max(380, 100 + len(datos) * 28)
        )


    # ==============================================
    # PARTICIPACIÓN DE PROVEEDORES
    # ==============================================

    with derecha:

        if inversion > 0 and (ranking.importe >= 0).all():

            participacion = ranking[
                ["proveedor", "importe"]
            ].head(5).copy()

            restantes = ranking.iloc[5:].importe.sum()

            if restantes > 0:

                participacion = pd.concat([
                    participacion,
                    pd.DataFrame({
                        "proveedor": ["Otros proveedores"],
                        "importe": [restantes]
                    })
                ], ignore_index=True)

            fig = px.pie(
                participacion,
                names="proveedor",
                values="importe",
                hole=0.65,
                title="Participación en compras",
                color_discrete_sequence=[
                    "#3B82F6",
                    "#818CF8",
                    "#06B6D4",
                    "#10B981",
                    "#F59E0B",
                    "#64748B"
                ]
            )

            fig.update_traces(
                textinfo="percent",
                hovertemplate=(
                    "%{label}<br>"
                    "$%{value:,.2f}<br>"
                    "%{percent}<extra></extra>"
                )
            )

            fig.add_annotation(
                text=f"<b>{proveedores_con_compras}</b><br>Proveedores",
                x=0.5,
                y=0.5,
                showarrow=False,
                font=dict(size=17, color="#F1F5F9")
            )

            mostrar_grafica(
                fig,
                altura=420,
                leyenda=True
            )

        else:

            st.info(
                "No hay importes adecuados para calcular "
                "la participación porcentual."
            )


    # ==============================================
    # EVOLUCIÓN DE COMPRAS
    # ==============================================

    st.subheader("Evolución de compras")

    serie = (
        vista.groupby(pd.Grouper(key="fecha", freq="MS"))
        .importe.sum()
    )

    if len(periodo) == 2:

        meses = pd.date_range(
            pd.Timestamp(periodo[0]).to_period("M").start_time,
            pd.Timestamp(periodo[1]).to_period("M").start_time,
            freq="MS"
        )

        serie = serie.reindex(meses, fill_value=0)

    serie = serie.rename_axis("fecha").reset_index()

    if not serie.empty:

        fig = px.bar(
            serie,
            x="fecha",
            y="importe",
            title="Compras por mes (MXN)",
            color_discrete_sequence=["#818CF8"]
        )

        fig.update_traces(
            hovertemplate=(
                "%{x|%m/%Y}<br>"
                "Compras: $%{y:,.2f}<extra></extra>"
            )
        )

        fig.update_yaxes(tickprefix="$")
        fig.update_xaxes(tickformat="%m/%Y", showgrid=False)

        mostrar_grafica(fig, altura=400)

        st.caption(
            "Un mes con importe cero no contiene "
            "compras registradas para los filtros seleccionados."
        )


    # ==============================================
    # COMPRAS POR SECCIÓN
    # ==============================================

    st.subheader("Distribución de mercancía")

    izquierda, derecha = st.columns(2)

    with izquierda:

        seccion_compras = (
            vista.groupby("seccion", as_index=False)
            .importe.sum()
            .sort_values("importe")
        )

        fig = px.bar(
            seccion_compras,
            x="importe",
            y="seccion",
            orientation="h",
            title="Inversión por sección (MXN)",
            color_discrete_sequence=["#06B6D4"]
        )

        fig.update_xaxes(tickprefix="$")

        fig.update_traces(
            hovertemplate=(
                "%{y}<br>"
                "$%{x:,.2f}<extra></extra>"
            )
        )

        mostrar_grafica(fig)


    with derecha:

        modelos = (
            vista.groupby("descripcion", as_index=False)
            .piezas.sum()
            .sort_values("piezas")
            .tail(10)
        )

        fig = px.bar(
            modelos,
            x="piezas",
            y="descripcion",
            orientation="h",
            title="10 modelos más adquiridos",
            color_discrete_sequence=["#10B981"]
        )

        fig.update_traces(
            hovertemplate=(
                "%{y}<br>"
                "%{x:,.0f} piezas<extra></extra>"
            )
        )

        mostrar_grafica(fig)


    # ==============================================
    # COMPARATIVA DE PROVEEDORES
    # ==============================================

    st.divider()

    st.subheader("Comparativa de proveedores")

    st.dataframe(
        ranking.drop(columns=["id_proveedor"]),
        hide_index=True,
        width="stretch",
        column_config={

            "proveedor": "Proveedor",

            "importe": st.column_config.NumberColumn(
                "Inversión total",
                format="$ %.2f"
            ),

            "piezas": st.column_config.NumberColumn(
                "Piezas adquiridas",
                format="%d"
            ),

            "eventos": "Folios de compra",

            "participacion": st.column_config.NumberColumn(
                "Participación",
                format="%.2f%%"
            )
        }
    )

    st.caption(
        "La participación indica el porcentaje del importe "
        "de compras filtrado correspondiente a cada proveedor."
    )


    # ==============================================
    # DETALLE DE PRODUCTOS ADQUIRIDOS
    # ==============================================

    with st.expander("Ver productos adquiridos"):

        detalle = (
            vista.groupby(
                ["proveedor", "sku", "descripcion"],
                as_index=False,
                dropna=False
            )
            .agg(
                piezas=("piezas", "sum"),
                importe=("importe", "sum")
            )
            .sort_values("importe", ascending=False)
        )

        st.dataframe(
            detalle,
            hide_index=True,
            width="stretch",
            column_config={
                "proveedor": "Proveedor",
                "sku": "SKU",
                "descripcion": "Modelo",
                "piezas": "Piezas adquiridas",
                "importe": st.column_config.NumberColumn(
                    "Importe",
                    format="$ %.2f"
                )
            }
        )


# ==================================================
# CATÁLOGO DE PROVEEDORES
# ==================================================

st.divider()

with st.expander("Consultar catálogo de proveedores"):

    st.dataframe(
        catalogo.drop(columns=["id_proveedor"]),
        hide_index=True,
        width="stretch",
        column_config={
            "nombre": "Proveedor",
            "linea_surtida": "Línea surtida",
            "ubicacion": "Ubicación",
            "condicion_pago": "Condición de pago"
        }
    )


# ==================================================
# EXPORTACIÓN
# ==================================================

with st.container(border=True):

    st.subheader("Exportar información")

    st.caption(
        "Descarga los registros de compras "
        "correspondientes a los filtros seleccionados."
    )

    st.download_button(
        "Descargar compras CSV",
        vista.to_csv(index=False).encode("utf-8-sig"),
        "compras_proveedores.csv",
        "text/csv",
        icon=":material/download:",
        disabled=vista.empty
    )


# ==================================================
# INFORMACIÓN Y LIMITACIONES
# ==================================================

with st.expander("Información y alcance de los datos"):

    st.write("**Fuente:** PostgreSQL — Top Sport BI.")

    st.write(
        "**Tablas:** fact_compras, dim_proveedor, "
        "dim_producto y dim_fecha."
    )

    st.write("**Unidades:** MXN, piezas, folios y porcentajes.")

    if len(periodo) == 2:

        st.write(
            "**Periodo seleccionado:** "
            f"{periodo[0].strftime('%d/%m/%Y')} al "
            f"{periodo[1].strftime('%d/%m/%Y')}"
        )

    if not fechas.empty:

        st.write(
            "**Última compra registrada:** "
            f"{fechas.max().strftime('%d/%m/%Y')}"
        )

    st.write(
        "**Última carga:** No registrada "
        "en las fuentes consultadas."
    )

    st.write(
        "**Limitaciones:** Los importes de compra no "
        "permiten determinar por sí solos la calidad "
        "de un proveedor, sus tiempos de entrega "
        "ni su cumplimiento comercial."
    )

    st.write(
        "**Eventos:** Se contabilizan folios de "
        "compra únicos dentro de los filtros aplicados."
    )
