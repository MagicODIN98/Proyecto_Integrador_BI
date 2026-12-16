import streamlit as st

import db

st.title("Vender")
carrito = st.session_state.setdefault("carrito", [])
df = db.productos()
df_stock = df[df.existencia > 0]
nombres = db.etiquetas(df_stock)

with st.form("agregar", clear_on_submit=True):
    pid = st.selectbox("Producto (escribe SKU, marca o modelo)", list(nombres),
                       format_func=nombres.get, index=None)
    a, b = st.columns(2)
    piezas = a.number_input("Piezas", min_value=1, step=1)
    descuento = b.number_input("Descuento total ($)", min_value=0.0, step=10.0)
    agregar = st.form_submit_button("Agregar al carrito")

if agregar and pid is not None:
    p = df_stock[df_stock.id_producto == pid].iloc[0]
    previo = next((i for i in carrito if i["id_producto"] == pid), None)
    total_piezas = int(piezas) + (previo["piezas"] if previo else 0)
    total_desc = descuento + (previo["descuento"] if previo else 0)
    if total_piezas > p.existencia:
        st.error(f"Solo quedan {p.existencia} piezas de {p.sku}.")
    elif total_desc > total_piezas * p.precio:
        st.error("El descuento es mayor que el importe.")
    else:
        if previo:
            carrito.remove(previo)
        carrito.append({"id_producto": pid, "sku": p.sku, "producto": p.descripcion,
                        "piezas": total_piezas, "precio": p.precio, "descuento": total_desc})

if carrito:
    st.dataframe(carrito, hide_index=True, column_order=[
        "sku", "producto", "piezas", "precio", "descuento"])
    total = sum(i["piezas"] * i["precio"] - i["descuento"] for i in carrito)
    st.metric("Total a cobrar", f"${total:,.2f}")
    a, b = st.columns(2)
    metodo = a.selectbox("Método de pago", ["Efectivo", "Tarjeta", "Transferencia"])
    atendio = b.text_input("Atendió")
    a, b = st.columns(2)
    if a.button("Cobrar", type="primary", disabled=not atendio.strip()):
        try:
            folio = db.registrar_venta(carrito, metodo, atendio.strip())
        except ValueError as error:
            st.error(str(error))
        else:
            carrito.clear()
            st.session_state.aviso = f"Venta POS-{folio} registrada por ${total:,.2f}."
            st.rerun()
    if b.button("Vaciar carrito"):
        carrito.clear()
        st.rerun()
else:
    st.info("Agrega productos para iniciar una venta.")

st.subheader("Ventas recientes")
recientes = db.consultar("""
    SELECT v.id_venta, v.fecha AT TIME ZONE 'America/Mexico_City' AS fecha, v.atendio,
           v.metodo_pago, SUM(d.piezas * d.precio - d.descuento)::float AS total, v.cancelada
    FROM pos.venta v JOIN pos.venta_detalle d USING (id_venta)
    GROUP BY v.id_venta ORDER BY v.id_venta DESC LIMIT 20""")
st.dataframe(recientes, hide_index=True)
activas = recientes[~recientes.cancelada.astype(bool)].id_venta.tolist()
if activas:
    folio = st.selectbox("Venta a cancelar", activas, index=None)
    seguro = st.checkbox("Confirmo que las piezas regresan al inventario")
    if st.button("Cancelar venta", disabled=folio is None or not seguro):
        db.cancelar_venta(int(folio))
        st.session_state.aviso = f"Venta POS-{folio} cancelada."
        st.rerun()
