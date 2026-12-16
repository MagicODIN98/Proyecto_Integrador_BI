import psycopg
import streamlit as st

import db


def terminar(accion, *args, mensaje):
    try:
        accion(*args)
    except ValueError as error:
        st.error(str(error))
    except psycopg.errors.UniqueViolation:
        st.error("Ya existe un producto con ese SKU.")
    else:
        st.session_state.aviso = mensaje
        st.rerun()


def campos(p):
    a, b, c, d = st.columns(4)
    datos = {
        "descripcion": a.text_input("Modelo", p.get("descripcion") or ""),
        "marca": b.text_input("Marca", p.get("marca") or ""),
        "color": c.text_input("Color", p.get("color") or ""),
        "talla": d.text_input("Talla", p.get("talla") or ""),
    }
    a, b, c = st.columns(3)
    datos["costo"] = a.number_input("Costo", 0.0, value=float(p.get("costo", 0)))
    datos["precio"] = b.number_input("Precio", 0.0, value=float(p.get("precio", 0)))
    datos["stock_minimo"] = c.number_input("Mínimo", 0, value=int(p.get("stock_minimo", 1)))
    return datos


st.title("Inventario")
todos = db.productos(solo_activos=False)
lista, mover, editar, nuevo = st.tabs(
    ["Existencias", "Entrada o ajuste", "Editar o dar de baja", "Nuevo producto"])

with lista:
    texto = st.text_input("Buscar por SKU, marca o modelo")
    secciones = st.multiselect("Sección", sorted(todos.seccion.unique()))
    solo_bajos = st.toggle("Solo por resurtir (en el mínimo o menos)")
    vista = todos[todos.activo]
    if texto:
        junto = vista.sku + " " + vista.marca.fillna("") + " " + vista.descripcion.fillna("")
        vista = vista[junto.str.contains(texto, case=False, regex=False)]
    if secciones:
        vista = vista[vista.seccion.isin(secciones)]
    if solo_bajos:
        vista = vista[vista.existencia <= vista.stock_minimo]
    st.caption(f"{len(vista)} productos, {int(vista.existencia.sum())} piezas")
    st.dataframe(vista.drop(columns=["id_producto", "activo"]), hide_index=True)

nombres = db.etiquetas(todos)
with mover:
    pid = st.selectbox("Producto", list(nombres), format_func=nombres.get,
                       index=None, key="mover")
    tipo = st.radio("Movimiento", ["entrada", "ajuste"], horizontal=True)
    cantidad = st.number_input("Piezas (negativo solo en ajustes)", value=1, step=1)
    invalido = pid is None or cantidad == 0 or (tipo == "entrada" and cantidad < 0)
    if st.button("Guardar movimiento", disabled=invalido):
        terminar(db.mover_existencia, pid, tipo, int(cantidad),
                 mensaje="Existencia actualizada.")

with editar:
    pid = st.selectbox("Producto", list(nombres), format_func=nombres.get,
                       index=None, key="editar")
    if pid is not None:
        p = todos[todos.id_producto == pid].iloc[0].to_dict()
        with st.form(f"editar_{pid}"):
            datos = campos(p)
            datos["activo"] = st.checkbox("Activo (desmarca para dar de baja)", p["activo"])
            if st.form_submit_button("Guardar cambios"):
                terminar(db.editar_producto, {**datos, "id_producto": pid},
                         mensaje="Producto actualizado.")

with nuevo:
    with st.form("nuevo"):
        a, b, c = st.columns(3)
        sku = a.text_input("SKU")
        seccion = b.selectbox("Sección", sorted(todos.seccion.unique()))
        existencia = c.number_input("Existencia inicial", 0, step=1)
        datos = campos({})
        if st.form_submit_button("Crear producto"):
            if not sku.strip():
                st.error("Escribe el SKU.")
            else:
                terminar(db.crear_producto, {**datos, "sku": sku.strip().upper(),
                         "seccion": seccion, "existencia": int(existencia)},
                         mensaje="Producto creado.")
