"""Acceso a PostgreSQL. Cada función de escritura es una sola transacción."""
import pandas as pd
import psycopg
import streamlit as st


def conectar():
    return psycopg.connect(st.secrets["db_url"])


def consultar(sql, params=None):
    with conectar() as con:
        cur = con.execute(sql, params)
        return pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])


def productos(solo_activos=True):
    df = consultar(
        "SELECT * FROM pos.producto WHERE activo OR NOT %s ORDER BY sku", (solo_activos,))
    return df.astype({"costo": float, "precio": float})


def etiquetas(df):
    """{id_producto: texto para buscar en un selectbox}"""
    return {
        int(r.id_producto): f"{r.sku} | {r.marca or ''} {r.descripcion or ''} | "
        f"{r.color or ''} talla {r.talla or '-'} | quedan {r.existencia}"
        for r in df.itertuples()
    }


def _movimiento(con, id_producto, tipo, cantidad):
    con.execute(
        "INSERT INTO pos.movimiento (id_producto, tipo, cantidad) VALUES (%s, %s, %s)",
        (id_producto, tipo, cantidad))


def registrar_venta(carrito, metodo_pago, atendio):
    with conectar() as con:
        id_venta = con.execute(
            "INSERT INTO pos.venta (metodo_pago, atendio) VALUES (%s, %s) RETURNING id_venta",
            (metodo_pago, atendio)).fetchone()[0]
        for item in carrito:
            fila = con.execute(
                """UPDATE pos.producto SET existencia = existencia - %(piezas)s
                   WHERE id_producto = %(id_producto)s AND activo AND existencia >= %(piezas)s
                   RETURNING precio, costo""", item).fetchone()
            if fila is None:
                raise ValueError(f"Sin existencias suficientes de {item['sku']}.")
            con.execute(
                """INSERT INTO pos.venta_detalle
                   (id_venta, id_producto, piezas, precio, costo, descuento)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (id_venta, item["id_producto"], item["piezas"], *fila, item["descuento"]))
            _movimiento(con, item["id_producto"], "venta", -item["piezas"])
    return id_venta


def cancelar_venta(id_venta):
    with conectar() as con:
        ok = con.execute(
            "UPDATE pos.venta SET cancelada = TRUE WHERE id_venta = %s AND NOT cancelada "
            "RETURNING id_venta", (id_venta,)).fetchone()
        if not ok:
            raise ValueError("Esa venta no existe o ya estaba cancelada.")
        for id_producto, piezas in con.execute(
                "SELECT id_producto, piezas FROM pos.venta_detalle WHERE id_venta = %s",
                (id_venta,)).fetchall():
            con.execute("UPDATE pos.producto SET existencia = existencia + %s "
                        "WHERE id_producto = %s", (piezas, id_producto))
            _movimiento(con, id_producto, "cancelacion", piezas)


def crear_producto(d):
    with conectar() as con:
        nuevo = con.execute(
            """INSERT INTO pos.producto (sku, seccion, descripcion, marca, color, talla,
                 costo, precio, existencia, stock_minimo)
               VALUES (%(sku)s, %(seccion)s, %(descripcion)s, %(marca)s, %(color)s, %(talla)s,
                 %(costo)s, %(precio)s, %(existencia)s, %(stock_minimo)s)
               RETURNING id_producto""", d).fetchone()[0]
        _movimiento(con, nuevo, "inicial", d["existencia"])


def editar_producto(d):
    with conectar() as con:
        con.execute(
            """UPDATE pos.producto SET descripcion=%(descripcion)s, marca=%(marca)s,
                 color=%(color)s, talla=%(talla)s, costo=%(costo)s, precio=%(precio)s,
                 stock_minimo=%(stock_minimo)s, activo=%(activo)s
               WHERE id_producto=%(id_producto)s""", d)


def mover_existencia(id_producto, tipo, cantidad):
    with conectar() as con:
        ok = con.execute(
            "UPDATE pos.producto SET existencia = existencia + %s "
            "WHERE id_producto = %s AND existencia + %s >= 0 RETURNING id_producto",
            (cantidad, id_producto, cantidad)).fetchone()
        if not ok:
            raise ValueError("La existencia no puede quedar en negativo.")
        _movimiento(con, id_producto, tipo, cantidad)
