
import psycopg
import streamlit as st

import db


# ==================================================
# FUNCIONES ORIGINALES
# ==================================================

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
        "descripcion": a.text_input(
            "Modelo", p.get("descripcion") or ""
        ),
        "marca": b.text_input(
            "Marca", p.get("marca") or ""
        ),
        "color": c.text_input(
            "Color", p.get("color") or ""
        ),
        "talla": d.text_input(
            "Talla", p.get("talla") or ""
        ),
    }

    a, b, c = st.columns(3)

    datos["costo"] = a.number_input(
        "Costo unitario ($)",
        0.0,
        value=float(p.get("costo", 0))
    )

    datos["precio"] = b.number_input(
        "Precio de venta ($)",
        0.0,
        value=float(p.get("precio", 0))
    )

    datos["stock_minimo"] = c.number_input(
        "Stock mínimo",
        0,
        value=int(p.get("stock_minimo", 1))
    )

    return datos


# ==================================================
# ENCABEZADO
# ==================================================

st.title("Inventario")

st.caption(
    "Control, administración y análisis "
    "de existencias de Top Sport."
)


# ==================================================
# CONSULTA ORIGINAL
# ==================================================

todos = db.productos(solo_activos=False)

activos = todos[todos.activo].copy()


# ==================================================
# INDICADORES DE INVENTARIO
# ==================================================

total_productos = len(activos)

total_piezas = int(
    activos.existencia.sum()
)

agotados = int(
    (activos.existencia == 0).sum()
)

disponibles = int(
    (activos.existencia > 0).sum()
)

por_resurtir = int(
    (activos.existencia <= activos.stock_minimo).sum()
)

valor_inventario = (
    activos.existencia * activos.costo
).sum()


a, b, c = st.columns(3)

a.metric(
    "Referencias activas",
    f"{total_productos:,}",
    border=True
)

b.metric(
    "Piezas disponibles",
    f"{total_piezas:,}",
    border=True
)

c.metric(
    "Valor del inventario al costo",
    f"${valor_inventario:,.2f}",
    border=True
)


a, b, c = st.columns(3)

a.metric(
    "Referencias disponibles",
    f"{disponibles:,}",
    border=True
)

b.metric(
    "Referencias agotadas",
    f"{agotados:,}",
    border=True
)

c.metric(
    "Referencias por resurtir",
    f"{por_resurtir:,}",
    border=True,
    help=(
        "Productos cuya existencia es igual "
        "o inferior al stock mínimo. "
        "Incluye productos agotados."
    )
)


st.caption(
    "Indicadores generales de productos activos. "
    "Las existencias corresponden al inventario actual."
)


# ==================================================
# PESTAÑAS ORIGINALES
# ==================================================

lista, mover, editar, nuevo = st.tabs([
    "Existencias",
    "Entrada o ajuste",
    "Editar o dar de baja",
    "Nuevo producto"
])


# ==================================================
# RESTABLECER FILTROS
# ==================================================

def restablecer():

    st.session_state["inv_busqueda"] = ""
    st.session_state["inv_secciones"] = []
    st.session_state["inv_marcas"] = []
    st.session_state["inv_estado"] = "Todos los estados"


# ==================================================
# ESTADO VISUAL DE LOS PRODUCTOS
# ==================================================

def color_estado(estado):

    colores = {
        "Agotado": "#F87171",
        "Por resurtir": "#FBBF24",
        "Disponible": "#34D399"
    }

    return (
        f"color: {colores.get(estado, '#F1F5F9')}; "
        "font-weight: bold;"
    )


# ==================================================
# PESTAÑA 1: EXISTENCIAS
# ==================================================

with lista:

    with st.container(border=True):

        encabezado, boton = st.columns([4, 1])

        encabezado.markdown("#### Filtros de inventario")

        boton.button(
            "Restablecer",
            icon=":material/refresh:",
            on_click=restablecer,
            width="stretch"
        )

        texto = st.text_input(
            "Buscar producto",
            placeholder="Escribe SKU, marca o modelo...",
            key="inv_busqueda"
        )

        a, b, c = st.columns(3)

        secciones = a.multiselect(
            "Sección",
            sorted(todos.seccion.dropna().unique()),
            placeholder="Todas las secciones",
            key="inv_secciones"
        )

        marcas = b.multiselect(
            "Marca",
            sorted(todos.marca.dropna().unique()),
            placeholder="Todas las marcas",
            key="inv_marcas"
        )

        estado = c.selectbox(
            "Estado del inventario",
            [
                "Todos los estados",
                "Disponibles",
                "Agotados",
                "Por resurtir"
            ],
            key="inv_estado"
        )


    # ----------------------------------------------
    # FILTRADO DE PRODUCTOS
    # ----------------------------------------------

    vista = activos.copy()

    if texto:

        junto = (
            vista.sku
            + " "
            + vista.marca.fillna("")
            + " "
            + vista.descripcion.fillna("")
        )

        vista = vista[
            junto.str.contains(
                texto,
                case=False,
                regex=False
            )
        ]

    if secciones:

        vista = vista[
            vista.seccion.isin(secciones)
        ]

    if marcas:

        vista = vista[
            vista.marca.isin(marcas)
        ]

    if estado == "Disponibles":

        vista = vista[
            vista.existencia > 0
        ]

    elif estado == "Agotados":

        vista = vista[
            vista.existencia == 0
        ]

    elif estado == "Por resurtir":

        vista = vista[
            vista.existencia <= vista.stock_minimo
        ]


    # ----------------------------------------------
    # RESULTADOS DE LOS FILTROS
    # ----------------------------------------------

    st.subheader("Existencias actuales")

    a, b, c = st.columns(3)

    a.metric(
        "Referencias encontradas",
        f"{len(vista):,}",
        border=True
    )

    b.metric(
        "Piezas encontradas",
        f"{int(vista.existencia.sum()):,}",
        border=True
    )

    c.metric(
        "Valor al costo",
        f"${(vista.existencia * vista.costo).sum():,.2f}",
        border=True
    )


    if vista.empty:

        st.info(
            "No se encontraron productos "
            "con los filtros seleccionados."
        )

    else:

        vista = vista.copy()

        vista["Estado"] = [
            "Agotado"
            if existencia == 0
            else "Por resurtir"
            if existencia <= minimo
            else "Disponible"
            for existencia, minimo in zip(
                vista.existencia,
                vista.stock_minimo
            )
        ]


        # ------------------------------------------
        # PRESENTACIÓN DE LA TABLA
        # ------------------------------------------

        tabla = vista.drop(
            columns=["id_producto", "activo"]
        )

        tabla_estilizada = tabla.style.map(
            color_estado,
            subset=["Estado"]
        )

        st.dataframe(
            tabla_estilizada,
            hide_index=True,
            width="stretch",
            height=480,
            column_config={
                "sku": "SKU",
                "seccion": "Sección",
                "descripcion": "Modelo",
                "marca": "Marca",
                "color": "Color",
                "talla": "Talla",

                "costo": st.column_config.NumberColumn(
                    "Costo unitario",
                    format="$ %.2f"
                ),

                "precio": st.column_config.NumberColumn(
                    "Precio de venta",
                    format="$ %.2f"
                ),

                "existencia": st.column_config.NumberColumn(
                    "Existencia",
                    format="%d"
                ),

                "stock_minimo": st.column_config.NumberColumn(
                    "Stock mínimo",
                    format="%d"
                ),

                "Estado": "Estado"
            }
        )

        st.caption(
            "Agotado: existencia igual a cero. "
            "Por resurtir: existencia positiva igual "
            "o inferior al mínimo. "
            "Disponible: existencia superior al mínimo."
        )


        # ------------------------------------------
        # EXPORTACIÓN DE INVENTARIO
        # ------------------------------------------

        st.download_button(
            "Descargar inventario CSV",
            tabla.to_csv(index=False).encode("utf-8-sig"),
            "inventario.csv",
            "text/csv",
            icon=":material/download:"
        )


# ==================================================
# ETIQUETAS ORIGINALES
# ==================================================

nombres = db.etiquetas(todos)


# ==================================================
# PESTAÑA 2: ENTRADA O AJUSTE
# ==================================================

with mover:

    st.subheader("Movimientos de inventario")

    st.caption(
        "Registra entradas de mercancía o corrige "
        "las existencias de un producto."
    )

    with st.container(border=True):

        pid = st.selectbox(
            "Seleccionar producto",
            list(nombres),
            format_func=nombres.get,
            index=None,
            placeholder="Busca un producto...",
            key="mover"
        )

        if pid is not None:

            producto = todos[
                todos.id_producto == pid
            ].iloc[0]

            a, b, c = st.columns(3)

            a.metric(
                "Existencia actual",
                int(producto.existencia),
                border=True
            )

            b.metric(
                "Stock mínimo",
                int(producto.stock_minimo),
                border=True
            )

            c.metric(
                "Precio de venta",
                f"${producto.precio:,.2f}",
                border=True
            )

        a, b = st.columns(2)

        tipo = a.radio(
            "Tipo de movimiento",
            ["entrada", "ajuste"],
            horizontal=True,
            format_func=lambda valor: valor.capitalize()
        )

        cantidad = b.number_input(
            "Cantidad de piezas",
            value=1,
            step=1,
            help="Los valores negativos solo se permiten en ajustes."
        )

        invalido = (
            pid is None
            or cantidad == 0
            or (tipo == "entrada" and cantidad < 0)
        )

        if pid is not None and not invalido:

            existencia_resultante = (
                int(producto.existencia) + int(cantidad)
            )

            if existencia_resultante < 0:

                st.warning(
                    "Este movimiento produciría "
                    "una existencia negativa."
                )

            else:

                st.info(
                    f"Existencia después del movimiento: "
                    f"{existencia_resultante} piezas."
                )

        if st.button(
            "Guardar movimiento",
            disabled=invalido,
            type="primary",
            icon=":material/save:"
        ):

            terminar(
                db.mover_existencia,
                pid,
                tipo,
                int(cantidad),
                mensaje="Existencia actualizada."
            )


# ==================================================
# PESTAÑA 3: EDITAR O DAR DE BAJA
# ==================================================

with editar:

    st.subheader("Administrar productos")

    st.caption(
        "Consulta y modifica la información de "
        "los productos existentes."
    )

    pid = st.selectbox(
        "Seleccionar producto",
        list(nombres),
        format_func=nombres.get,
        index=None,
        placeholder="Busca un producto...",
        key="editar"
    )

    if pid is not None:

        p = todos[
            todos.id_producto == pid
        ].iloc[0].to_dict()

        a, b, c = st.columns(3)

        a.metric(
            "SKU",
            p["sku"],
            border=True
        )

        b.metric(
            "Existencia",
            int(p["existencia"]),
            border=True
        )

        c.metric(
            "Estado",
            "Activo" if p["activo"] else "Inactivo",
            border=True
        )

        with st.form(f"editar_{pid}"):

            st.markdown("#### Información del producto")

            datos = campos(p)

            st.divider()

            datos["activo"] = st.checkbox(
                "Producto activo",
                p["activo"],
                help="Desmarca esta opción para dar de baja el producto."
            )

            if st.form_submit_button(
                "Guardar cambios",
                type="primary",
                icon=":material/save:"
            ):

                terminar(
                    db.editar_producto,
                    {
                        **datos,
                        "id_producto": pid
                    },
                    mensaje="Producto actualizado."
                )

    else:

        st.info(
            "Selecciona un producto para consultar "
            "o modificar su información."
        )


# ==================================================
# PESTAÑA 4: NUEVO PRODUCTO
# ==================================================

with nuevo:

    st.subheader("Registrar nuevo producto")

    st.caption(
        "Agrega una nueva referencia al catálogo "
        "de Top Sport."
    )

    with st.form("nuevo"):

        st.markdown("#### Identificación")

        a, b, c = st.columns(3)

        sku = a.text_input(
            "SKU",
            placeholder="Código único"
        )

        seccion = b.selectbox(
            "Sección",
            sorted(todos.seccion.unique())
        )

        existencia = c.number_input(
            "Existencia inicial",
            0,
            step=1
        )

        st.divider()

        st.markdown("#### Características y precios")

        datos = campos({})

        st.divider()

        if st.form_submit_button(
            "Crear producto",
            type="primary",
            icon=":material/add_circle:"
        ):

            if not sku.strip():

                st.error("Escribe el SKU.")

            else:

                terminar(
                    db.crear_producto,
                    {
                        **datos,
                        "sku": sku.strip().upper(),
                        "seccion": seccion,
                        "existencia": int(existencia)
                    },
                    mensaje="Producto creado."
                )


# ==================================================
# INFORMACIÓN DE LOS DATOS
# ==================================================

st.divider()

with st.expander("Información y alcance de los datos"):

    st.write(
        "**Fuente:** PostgreSQL — Top Sport BI."
    )

    st.write(
        "**Unidades:** Referencias, piezas "
        "y pesos mexicanos (MXN)."
    )

    st.write(
        "**Periodo:** Existencias actuales."
    )

    st.write(
        "**Última carga:** No registrada "
        "en las fuentes consultadas."
    )

    st.write(
        "**Criterio de resurtido:** Existencia igual "
        "o inferior al mínimo establecido "
        "para cada producto."
    )

    st.write(
        "**Limitación:** El nivel de existencias "
        "por sí solo no permite determinar "
        "la demanda futura de un producto."
    )
