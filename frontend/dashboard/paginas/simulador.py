
from decimal import Decimal, ROUND_HALF_UP

import pandas as pd
import plotly.express as px
import streamlit as st

import db


# ==================================================
# ENCABEZADO
# ==================================================

st.title("Simulador de decisiones")

st.caption(
    "Evalúa escenarios comerciales y de abastecimiento "
    "antes de tomar decisiones empresariales."
)


# ==================================================
# CONSULTA DE PRODUCTOS
# ==================================================

productos = db.productos().copy()

if productos.empty:
    st.warning("No hay productos disponibles.")
    st.stop()

if "activo" in productos.columns:
    productos = productos[productos["activo"]].copy()

if productos.empty:
    st.warning("No hay productos activos.")
    st.stop()


# ==================================================
# FUNCIONES GENERALES
# ==================================================

def decimal(valor):
    return Decimal(str(valor))


def redondear(valor):
    return decimal(valor).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def moneda(valor):
    return f"-${abs(valor):,.2f}" if valor < 0 else f"${valor:,.2f}"


def margen(ingresos, ganancia):

    if ingresos == 0:
        return "No definido"

    return f"{ganancia / ingresos * 100:.2f}%"


def mostrar_grafica(fig):

    fig.update_layout(
        height=420,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=15, r=20, t=65, b=40),
        title=dict(x=0.02, font=dict(size=18)),
        legend_title_text="",
        legend=dict(
            orientation="h",
            y=-0.15
        ),
        xaxis_title=None,
        yaxis_title=None
    )

    fig.update_yaxes(
        gridcolor="rgba(148,163,184,0.15)",
        tickprefix="$",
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
# SELECCIÓN DEL PRODUCTO
# ==================================================

with st.container(border=True):

    st.markdown("#### Seleccionar producto")

    nombres = {
        int(p.id_producto):
        f"{p.sku} — {p.descripcion} | "
        f"{p.marca} | Talla: {p.talla}"
        for p in productos.itertuples()
    }

    seleccionado = st.selectbox(
        "Producto",
        list(nombres.keys()),
        format_func=nombres.get,
        key="sim_producto"
    )

    producto = productos[
        productos.id_producto == seleccionado
    ].iloc[0]

    precio_actual = redondear(producto["precio"])
    costo = redondear(producto["costo"])

    existencia = int(producto["existencia"])
    minimo = int(producto["stock_minimo"])

    a, b, c, d = st.columns(4)

    a.metric(
        "Precio actual",
        moneda(precio_actual),
        border=True
    )

    b.metric(
        "Costo unitario",
        moneda(costo),
        border=True
    )

    c.metric(
        "Stock disponible",
        existencia,
        border=True
    )

    d.metric(
        "Stock mínimo",
        minimo,
        border=True
    )


# ==================================================
# PESTAÑAS
# ==================================================

ventas, resurtido = st.tabs([

    "Simulador de precios y descuentos",

    "Simulador de resurtido"

])


# ==================================================
# SIMULADOR DE PRECIOS
# ==================================================

with ventas:

    st.subheader("Escenario comercial")

    st.caption(
        "Modifica el precio, descuento y cantidad "
        "para evaluar su efecto financiero."
    )

    with st.container(border=True):

        a, b = st.columns(2)

        nuevo_precio = a.number_input(
            "Precio propuesto (MXN)",
            min_value=0.0,
            value=float(precio_actual),
            step=10.0,
            format="%.2f",
            key=f"sim_precio_{seleccionado}"
        )

        descuento = b.slider(
            "Descuento aplicado (%)",
            min_value=0,
            max_value=100,
            value=0,
            step=1,
            key=f"sim_descuento_{seleccionado}"
        )

        if existencia > 0:

            cantidad = st.number_input(
                "Unidades que se planea vender",
                min_value=0,
                max_value=existencia,
                value=1,
                step=1,
                key=f"sim_cantidad_{seleccionado}"
            )

        else:

            cantidad = 0

            st.warning(
                "El producto está agotado. "
                "Consulta el simulador de resurtido."
            )


    # ==============================================
    # CÁLCULOS DEL ESCENARIO
    # ==============================================

    precio_final = redondear(
        decimal(nuevo_precio)
        * (1 - decimal(descuento) / 100)
    )

    ingresos_actuales = precio_actual * cantidad

    ingresos_propuestos = precio_final * cantidad

    costo_total = costo * cantidad

    ganancia_actual = ingresos_actuales - costo_total

    ganancia_propuesta = ingresos_propuestos - costo_total

    diferencia = ganancia_propuesta - ganancia_actual


    # ==============================================
    # INDICADORES
    # ==============================================

    st.subheader("Resultados del escenario")

    a, b = st.columns(2)

    a.metric(
        "Precio final por unidad",
        moneda(precio_final),
        delta=moneda(precio_final - precio_actual),
        border=True
    )

    b.metric(
        "Ingresos estimados",
        moneda(ingresos_propuestos),
        delta=moneda(
            ingresos_propuestos - ingresos_actuales
        ),
        border=True
    )

    a, b = st.columns(2)

    a.metric(
        "Ganancia bruta estimada",
        moneda(ganancia_propuesta),
        delta=moneda(diferencia),
        border=True
    )

    b.metric(
        "Margen bruto estimado",
        margen(
            ingresos_propuestos,
            ganancia_propuesta
        ),
        border=True
    )


    # ==============================================
    # COMPARACIÓN
    # ==============================================

    comparacion = pd.DataFrame({

        "Indicador": [
            "Ingresos",
            "Costo total",
            "Ganancia bruta"
        ],

        "Escenario actual": [
            float(ingresos_actuales),
            float(costo_total),
            float(ganancia_actual)
        ],

        "Escenario propuesto": [
            float(ingresos_propuestos),
            float(costo_total),
            float(ganancia_propuesta)
        ]

    })

    datos = comparacion.melt(
        id_vars="Indicador",
        var_name="Escenario",
        value_name="Importe"
    )

    fig = px.bar(
        datos,
        x="Indicador",
        y="Importe",
        color="Escenario",
        barmode="group",
        title="Comparación financiera de escenarios (MXN)",
        color_discrete_map={
            "Escenario actual": "#64748B",
            "Escenario propuesto": "#3B82F6"
        }
    )

    fig.update_traces(
        hovertemplate=(
            "%{x}<br>"
            "$%{y:,.2f}"
            "<extra>%{fullData.name}</extra>"
        )
    )

    mostrar_grafica(fig)


    # ==============================================
    # TABLA COMPARATIVA
    # ==============================================

    st.dataframe(
        comparacion,
        hide_index=True,
        width="stretch",
        column_config={

            "Escenario actual":
                st.column_config.NumberColumn(
                    format="$ %.2f"
                ),

            "Escenario propuesto":
                st.column_config.NumberColumn(
                    format="$ %.2f"
                )
        }
    )


    # ==============================================
    # EVALUACIÓN AUTOMÁTICA
    # ==============================================

    st.subheader("Evaluación de la decisión")

    if precio_final < costo:

        st.error(
            "El precio final es inferior al costo "
            "unitario del producto. Cada unidad vendida "
            "generaría una pérdida bruta.",
            icon=":material/warning:"
        )

    elif cantidad == 0:

        st.info(
            "Selecciona una cantidad mayor a cero "
            "para evaluar los resultados de venta."
        )

    elif ganancia_propuesta == 0:

        st.warning(
            "El escenario permite recuperar el costo "
            "de la mercancía, pero no genera ganancia bruta."
        )

    elif diferencia < 0:

        st.warning(
            f"La promoción reduce la ganancia bruta "
            f"en {moneda(abs(diferencia))} "
            "respecto al precio actual."
        )

    elif diferencia > 0:

        st.success(
            f"El escenario incrementa la ganancia "
            f"bruta en {moneda(diferencia)}, "
            "si se vende la misma cantidad."
        )

    else:

        st.info(
            "La ganancia bruta se mantiene "
            "respecto al escenario actual."
        )


    if decimal(nuevo_precio) > 0:

        descuento_maximo = (
            1 - costo / decimal(nuevo_precio)
        ) * 100

        if descuento_maximo >= 0:

            st.caption(
                f"Descuento teórico máximo para "
                f"no vender por debajo del costo: "
                f"{descuento_maximo:.2f}%."
            )


    st.download_button(
        "Descargar comparación CSV",
        comparacion.to_csv(
            index=False
        ).encode("utf-8-sig"),
        "simulacion_comercial.csv",
        "text/csv",
        icon=":material/download:"
    )


# ==================================================
# SIMULADOR DE RESURTIDO
# ==================================================

with resurtido:

    st.subheader("Planificación de abastecimiento")

    st.caption(
        "Calcula la inversión necesaria para alcanzar "
        "una existencia objetivo."
    )

    with st.container(border=True):

        a, b = st.columns(2)

        objetivo = a.number_input(
            "Stock objetivo",
            min_value=0,
            value=max(existencia, minimo + 1),
            step=1,
            key=f"sim_objetivo_{seleccionado}"
        )

        presupuesto = b.number_input(
            "Presupuesto disponible (MXN)",
            min_value=0.0,
            value=1000.0,
            step=100.0,
            format="%.2f",
            key=f"sim_presupuesto_{seleccionado}"
        )

        costo_compra = st.number_input(
            "Costo estimado de compra por unidad (MXN)",
            min_value=0.0,
            value=float(costo),
            step=10.0,
            format="%.2f",
            key=f"sim_costo_{seleccionado}"
        )


    # ==============================================
    # CÁLCULOS DE RESURTIDO
    # ==============================================

    presupuesto = redondear(presupuesto)

    costo_compra = redondear(costo_compra)

    requeridas = max(objetivo - existencia, 0)

    inversion_necesaria = requeridas * costo_compra

    if costo_compra > 0:

        capacidad_compra = int(
            presupuesto // costo_compra
        )

    else:

        capacidad_compra = requeridas

    piezas_comprar = min(
        requeridas,
        capacidad_compra
    )

    inversion_realizable = (
        piezas_comprar * costo_compra
    )

    existencia_proyectada = (
        existencia + piezas_comprar
    )

    faltante = max(
        inversion_necesaria - presupuesto,
        Decimal("0")
    )

    saldo = presupuesto - inversion_realizable


    # ==============================================
    # INDICADORES DE RESURTIDO
    # ==============================================

    st.subheader("Resultados de abastecimiento")

    a, b, c = st.columns(3)

    a.metric(
        "Piezas necesarias",
        requeridas,
        border=True
    )

    b.metric(
        "Inversión requerida",
        moneda(inversion_necesaria),
        border=True
    )

    c.metric(
        "Piezas que permite comprar",
        piezas_comprar,
        border=True
    )

    a, b, c = st.columns(3)

    a.metric(
        "Stock proyectado",
        existencia_proyectada,
        delta=f"{piezas_comprar:+d} piezas",
        border=True
    )

    b.metric(
        "Inversión realizable",
        moneda(inversion_realizable),
        border=True
    )

    c.metric(
        "Presupuesto restante",
        moneda(saldo),
        border=True
    )


    # ==============================================
    # GRÁFICA DE EXISTENCIAS
    # ==============================================

    datos_stock = pd.DataFrame({

        "Estado": [
            "Stock actual",
            "Stock proyectado",
            "Stock objetivo"
        ],

        "Piezas": [
            existencia,
            existencia_proyectada,
            objetivo
        ]

    })

    fig = px.bar(
        datos_stock,
        x="Estado",
        y="Piezas",
        color="Estado",
        text_auto=True,
        title="Comparación de existencias (piezas)",
        color_discrete_sequence=[
            "#64748B",
            "#3B82F6",
            "#10B981"
        ]
    )

    fig.add_hline(
        y=minimo,
        line_dash="dash",
        line_color="#F59E0B",
        annotation_text="Stock mínimo"
    )

    fig.update_layout(
        height=380,
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=15, r=20, t=65, b=30),
        xaxis_title=None,
        yaxis_title="Piezas"
    )

    st.plotly_chart(
        fig,
        theme="streamlit",
        config={"displaylogo": False}
    )


    # ==============================================
    # EVALUACIÓN DEL PRESUPUESTO
    # ==============================================

    st.subheader("Evaluación del abastecimiento")

    if costo_compra == 0 and requeridas > 0:

        st.warning(
            "El costo de compra es cero. Verifica "
            "este valor antes de considerar el resultado."
        )

    elif requeridas == 0:

        st.info(
            "La existencia actual ya alcanza "
            "el objetivo seleccionado."
        )

    elif faltante > 0:

        st.warning(
            f"El presupuesto no es suficiente para "
            f"alcanzar el stock objetivo. "
            f"Se requieren {moneda(faltante)} adicionales."
        )

    else:

        st.success(
            "El presupuesto permite alcanzar "
            "el stock objetivo."
        )


    if existencia_proyectada <= minimo:

        st.warning(
            "La existencia proyectada permanece "
            "en el nivel mínimo o por debajo de él."
        )


    # ==============================================
    # EXPORTACIÓN
    # ==============================================

    plan = pd.DataFrame([{

        "SKU": producto["sku"],
        "Producto": producto["descripcion"],
        "Stock actual": existencia,
        "Stock objetivo": objetivo,
        "Piezas necesarias": requeridas,
        "Piezas a comprar": piezas_comprar,
        "Costo unitario": float(costo_compra),
        "Inversión requerida": float(inversion_necesaria),
        "Inversión realizable": float(inversion_realizable),
        "Presupuesto": float(presupuesto),
        "Presupuesto restante": float(saldo),
        "Stock proyectado": existencia_proyectada

    }])

    st.download_button(
        "Descargar plan de resurtido CSV",
        plan.to_csv(index=False).encode("utf-8-sig"),
        "plan_resurtido.csv",
        "text/csv",
        icon=":material/download:"
    )


# ==================================================
# METODOLOGÍA Y ALCANCE
# ==================================================

st.divider()

with st.expander("Información y metodología del simulador"):

    st.write(
        "**Fuente:** PostgreSQL — Top Sport BI."
    )

    st.write(
        "**Ingresos:** precio final multiplicado "
        "por unidades del escenario."
    )

    st.write(
        "**Ganancia bruta:** ingresos menos "
        "el costo de la mercancía."
    )

    st.write(
        "**Margen bruto:** ganancia bruta dividida "
        "entre ingresos, multiplicada por 100."
    )

    st.write(
        "**Resurtido:** diferencia positiva entre "
        "el stock objetivo y el stock disponible."
    )

    st.write(
        "**Unidades:** pesos mexicanos, piezas "
        "y porcentajes."
    )

    st.write(
        "**Limitaciones:** los escenarios no predicen "
        "la demanda ni consideran gastos operativos, "
        "impuestos adicionales, transporte o tiempos "
        "de entrega."
    )

    st.write(
        "Los resultados son hipotéticos y dependen "
        "de los valores introducidos por el usuario."
    )

    st.info(
        "Esta herramienta no registra operaciones "
        "ni modifica la base de datos.",
        icon=":material/info:"
    )
