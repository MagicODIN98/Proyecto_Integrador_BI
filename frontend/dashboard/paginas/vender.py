
import pandas as pd
import streamlit as st

import db


# ==================================================
# ENCABEZADO
# ==================================================

st.title("Vender")

st.caption(
    "Registro y administración de ventas de Top Sport."
)


# ==================================================
# CONSULTAS Y CARRITO ORIGINAL
# ==================================================

carrito = st.session_state.setdefault("carrito", [])

df = db.productos()

df_stock = df[df.existencia > 0]

nombres = db.etiquetas(df_stock)


# ==================================================
# DISTRIBUCIÓN PRINCIPAL
# ==================================================

izquierda, derecha = st.columns([1.2, 1])


# ==================================================
# AGREGAR PRODUCTOS
# ==================================================

with izquierda:

    st.subheader("Agregar producto")

    with st.form("agregar", clear_on_submit=True):

        pid = st.selectbox(
            "Buscar producto",
            list(nombres),
            format_func=nombres.get,
            index=None,
            placeholder="Escribe SKU, marca o modelo..."
        )

        a, b = st.columns(2)

        piezas = a.number_input(
            "Cantidad de piezas",
            min_value=1,
            step=1
        )

        descuento = b.number_input(
            "Descuento total ($)",
            min_value=0.0,
            step=10.0
        )

        agregar = st.form_submit_button(
            "Agregar al carrito",
            type="primary",
            icon=":material/add_shopping_cart:",
            width="stretch"
        )

    if df_stock.empty:

        st.warning(
            "No hay productos con existencias disponibles."
        )


    # ==============================================
    # VALIDACIONES ORIGINALES
    # ==============================================

    if agregar and pid is None:

        st.warning("Selecciona un producto.")

    if agregar and pid is not None:

        p = df_stock[
            df_stock.id_producto == pid
        ].iloc[0]

        previo = next(
            (
                i for i in carrito
                if i["id_producto"] == pid
            ),
            None
        )

        total_piezas = (
            int(piezas)
            + (previo["piezas"] if previo else 0)
        )

        total_desc = (
            descuento
            + (previo["descuento"] if previo else 0)
        )

        if total_piezas > p.existencia:

            st.error(
                f"Solo quedan {p.existencia} "
                f"piezas de {p.sku}."
            )

        elif total_desc > total_piezas * p.precio:

            st.error(
                "El descuento es mayor que el importe."
            )

        else:

            if previo:
                carrito.remove(previo)

            carrito.append({
                "id_producto": pid,
                "sku": p.sku,
                "producto": p.descripcion,
                "piezas": total_piezas,
                "precio": p.precio,
                "descuento": total_desc
            })

            st.success("Producto agregado al carrito.")


# ==================================================
# RESUMEN DE VENTA
# ==================================================

with derecha:

    st.subheader("Resumen de venta")

    with st.container(border=True):

        subtotal = sum(
            i["piezas"] * i["precio"]
            for i in carrito
        )

        descuentos = sum(
            i["descuento"]
            for i in carrito
        )

        total = sum(
            i["piezas"] * i["precio"] - i["descuento"]
            for i in carrito
        )

        total_unidades = sum(
            i["piezas"] for i in carrito
        )

        a, b = st.columns(2)

        a.metric(
            "Productos",
            len(carrito)
        )

        b.metric(
            "Piezas",
            total_unidades
        )

        st.divider()

        a, b = st.columns(2)

        a.caption("Subtotal")
        b.markdown(f"**${subtotal:,.2f}**")

        a, b = st.columns(2)

        a.caption("Descuentos")
        b.markdown(f"**${descuentos:,.2f}**")

        st.divider()

        st.metric(
            "Total a cobrar",
            f"${total:,.2f}",
            border=True
        )


        # ==========================================
        # COBRO ORIGINAL
        # ==========================================

        if carrito:

            metodo = st.selectbox(
                "Método de pago",
                [
                    "Efectivo",
                    "Tarjeta",
                    "Transferencia"
                ]
            )

            atendio = st.text_input(
                "Atendió",
                placeholder="Nombre del responsable"
            )

            a, b = st.columns(2)

            if a.button(
                "Cobrar",
                type="primary",
                icon=":material/payments:",
                disabled=not atendio.strip(),
                width="stretch"
            ):

                try:

                    folio = db.registrar_venta(
                        carrito,
                        metodo,
                        atendio.strip()
                    )

                except ValueError as error:

                    st.error(str(error))

                else:

                    carrito.clear()

                    st.session_state.aviso = (
                        f"Venta POS-{folio} registrada "
                        f"por ${total:,.2f}."
                    )

                    st.rerun()

            if b.button(
                "Vaciar carrito",
                icon=":material/delete:",
                width="stretch"
            ):

                carrito.clear()

                st.rerun()

        else:

            st.caption(
                "Agrega productos para iniciar una venta."
            )


# ==================================================
# CARRITO DE PRODUCTOS
# ==================================================

st.subheader("Carrito de productos")

with st.container(border=True):

    if carrito:

        tabla = pd.DataFrame(carrito)

        tabla["importe"] = (
            tabla["piezas"] * tabla["precio"]
            - tabla["descuento"]
        )

        st.dataframe(
            tabla,
            hide_index=True,
            width="stretch",
            column_order=[
                "sku",
                "producto",
                "piezas",
                "precio",
                "descuento",
                "importe"
            ],
            column_config={

                "sku": "SKU",

                "producto": "Producto",

                "piezas": st.column_config.NumberColumn(
                    "Piezas",
                    format="%d"
                ),

                "precio": st.column_config.NumberColumn(
                    "Precio unitario",
                    format="$ %.2f"
                ),

                "descuento": st.column_config.NumberColumn(
                    "Descuento",
                    format="$ %.2f"
                ),

                "importe": st.column_config.NumberColumn(
                    "Importe",
                    format="$ %.2f"
                )
            }
        )

    else:

        st.info(
            "El carrito está vacío. "
            "Selecciona un producto para comenzar.",
            icon=":material/shopping_cart:"
        )


# ==================================================
# CONSULTA ORIGINAL DE VENTAS RECIENTES
# ==================================================

st.divider()

st.subheader("Ventas recientes")

st.caption(
    "Consulta las últimas 20 ventas registradas "
    "desde el punto de venta."
)

recientes = db.consultar("""
    SELECT v.id_venta,
           v.fecha AT TIME ZONE 'America/Mexico_City' AS fecha,
           v.atendio,
           v.metodo_pago,
           SUM(d.piezas * d.precio - d.descuento)::float AS total,
           v.cancelada
    FROM pos.venta v
    JOIN pos.venta_detalle d USING (id_venta)
    GROUP BY v.id_venta
    ORDER BY v.id_venta DESC
    LIMIT 20
""")


# ==================================================
# PRESENTACIÓN DE VENTAS RECIENTES
# ==================================================

if recientes.empty:

    st.info(
        "Todavía no hay ventas registradas "
        "desde el punto de venta."
    )

else:

    historial = recientes.copy()

    historial["Estado"] = historial["cancelada"].apply(
        lambda cancelada:
        "Cancelada" if cancelada else "Registrada"
    )

    def color_estado(estado):

        if estado == "Cancelada":

            return (
                "color: #F87171; "
                "font-weight: bold;"
            )

        return (
            "color: #34D399; "
            "font-weight: bold;"
        )

    tabla_historial = historial.style.map(
        color_estado,
        subset=["Estado"]
    )

    st.dataframe(
        tabla_historial,
        hide_index=True,
        width="stretch",
        column_order=[
            "id_venta",
            "fecha",
            "atendio",
            "metodo_pago",
            "total",
            "Estado"
        ],
        column_config={

            "id_venta": "Folio",

            "fecha": st.column_config.DatetimeColumn(
                "Fecha y hora",
                format="DD/MM/YYYY HH:mm"
            ),

            "atendio": "Atendió",

            "metodo_pago": "Método de pago",

            "total": st.column_config.NumberColumn(
                "Total",
                format="$ %.2f"
            ),

            "Estado": "Estado"
        }
    )


# ==================================================
# CANCELACIÓN ORIGINAL DE VENTAS
# ==================================================

activas = recientes[
    ~recientes.cancelada.astype(bool)
].id_venta.tolist()

if activas:

    with st.expander(
        "Cancelar una venta",
        icon=":material/cancel:"
    ):

        folio = st.selectbox(
            "Venta a cancelar",
            activas,
            index=None,
            format_func=lambda valor: f"POS-{valor}",
            placeholder="Selecciona el folio"
        )

        seguro = st.checkbox(
            "Confirmo que las piezas "
            "regresan al inventario"
        )

        if st.button(
            "Cancelar venta",
            disabled=folio is None or not seguro,
            icon=":material/cancel:"
        ):

            db.cancelar_venta(int(folio))

            st.session_state.aviso = (
                f"Venta POS-{folio} cancelada."
            )

            st.rerun()
