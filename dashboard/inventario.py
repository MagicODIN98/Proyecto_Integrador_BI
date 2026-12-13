
"""Backend de inventario de Top Sport BI."""

from contextlib import closing

import pandas as pd

from conexion import conectar


# CONSULTA SQL A POSTGRESQL

SQL_INVENTARIO = """
SELECT
    i.id_fecha,
    i.id_producto,
    i.id_proveedor,
    p.sku,
    p.seccion,
    p.tipo,
    p.marca,
    p.descripcion,
    i.costo_unitario,
    i.precio_unitario,
    i.stock_inicial,
    i.entradas,
    i.salidas,
    i.stock_disponible,
    i.valor_inventario,
    i.stock_minimo,
    i.situacion
FROM public.fact_inventario AS i
LEFT JOIN public.dim_producto AS p
    ON p.id_producto = i.id_producto
ORDER BY i.id_fecha, i.id_producto
"""


# CONSULTAR INVENTARIO

def consultar_inventario(password, **config):
    """Consulta PostgreSQL en modo de solo lectura."""

    with closing(conectar(password, **config)) as conn:

        with conn.transaction():

            conn.execute("SET TRANSACTION READ ONLY")

            with conn.cursor() as cur:

                cur.execute(SQL_INVENTARIO)

                columnas = [
                    columna.name
                    for columna in cur.description
                ]

                registros = cur.fetchall()

                return pd.DataFrame(
                    registros,
                    columns=columnas
                )


# PREPARAR Y VALIDAR LOS DATOS

def preparar_inventario(datos, corte):
    """Procesa un único corte de inventario."""

    df = datos.loc[
        datos["id_fecha"].eq(corte)
    ].copy()

    if df["id_producto"].duplicated().any():
        raise ValueError(
            "Hay productos duplicados "
            "en el corte seleccionado."
        )

    numericas = [
        "costo_unitario",
        "precio_unitario",
        "stock_inicial",
        "entradas",
        "salidas",
        "stock_disponible",
        "valor_inventario",
        "stock_minimo"
    ]

    for columna in numericas:

        df[columna] = pd.to_numeric(
            df[columna],
            errors="coerce"
        )

        df[columna] = df[columna].where(
            df[columna].abs().lt(float("inf"))
        )

    stock = df["stock_disponible"]
    minimo = df["stock_minimo"]

    stock_valido = (
        stock.notna()
        & stock.ge(0)
        & stock.mod(1).eq(0)
    )

    minimo_valido = (
        minimo.notna()
        & minimo.ge(0)
        & minimo.mod(1).eq(0)
    )

    # CLASIFICACIÓN DE EXISTENCIAS

    df["estado_calculado"] = "Dato inválido"

    df.loc[
        stock_valido & stock.eq(0),
        "estado_calculado"
    ] = "Agotado"

    df.loc[
        stock_valido
        & stock.gt(0)
        & minimo_valido
        & stock.lt(minimo),
        "estado_calculado"
    ] = "Stock bajo"

    df.loc[
        stock_valido
        & stock.gt(0)
        & minimo_valido
        & stock.ge(minimo),
        "estado_calculado"
    ] = "Bien"

    # VALIDAR MOVIMIENTOS

    movimientos = df[
        ["stock_inicial", "entradas", "salidas"]
    ]

    movimientos_validos = (
        movimientos.notna().all(axis=1)
        & movimientos.ge(0).all(axis=1)
        & movimientos.mod(1).eq(0).all(axis=1)
    )

    df["stock_calculado"] = (
        df["stock_inicial"]
        + df["entradas"]
        - df["salidas"]
    ).where(movimientos_validos)

    df["diferencia_stock"] = (
        stock - df["stock_calculado"]
    ).where(stock_valido)

    # CALCULAR VALOR ECONÓMICO

    costo_valido = (
        df["costo_unitario"].notna()
        & df["costo_unitario"].ge(0)
    )

    df["valor_calculado"] = (
        stock * df["costo_unitario"]
    ).where(
        stock_valido & costo_valido
    ).round(2)

    df["diferencia_valor"] = (
        df["valor_inventario"]
        - df["valor_calculado"]
    )

    df["stock_valido"] = stock_valido
    df["minimo_valido"] = minimo_valido

    return df


# INDICADORES DE INVENTARIO

def indicadores(df):

    stock = df.loc[
        df["stock_valido"],
        "stock_disponible"
    ]

    agotados = int(
        df["estado_calculado"]
        .eq("Agotado")
        .sum()
    )

    def suma_valida(columna):

        valores = df[columna]

        return valores.where(
            valores.ge(0)
            & valores.mod(1).eq(0)
        ).sum(min_count=1)

    return {

        "productos": len(df),

        "stock_inicial": suma_valida(
            "stock_inicial"
        ),

        "entradas": suma_valida(
            "entradas"
        ),

        "salidas": suma_valida(
            "salidas"
        ),

        "stock": stock.sum(min_count=1),

        "agotados": agotados,

        "bajo": int(
            df["estado_calculado"]
            .eq("Stock bajo")
            .sum()
        ),

        "bien": int(
            df["estado_calculado"]
            .eq("Bien")
            .sum()
        ),

        "invalidos": int(
            df["estado_calculado"]
            .eq("Dato inválido")
            .sum()
        ),

        "porcentaje_agotado": (
            100 * agotados / len(stock)
            if len(stock)
            else None
        ),

        "valor": df["valor_calculado"].sum(
            min_count=1
        )
    }


# CONTROLES DE CALIDAD

def controles(df):

    return {

        "SKU ausente": int(
            df["sku"]
            .fillna("")
            .astype(str)
            .str.strip()
            .eq("")
            .sum()
        ),

        "Stock inválido": int(
            (~df["stock_valido"]).sum()
        ),

        "Stock mínimo inválido": int(
            (~df["minimo_valido"]).sum()
        ),

        "Stock no conciliable": int(
            df["diferencia_stock"]
            .isna()
            .sum()
        ),

        "Diferencias de stock": int(
            df["diferencia_stock"]
            .fillna(0)
            .ne(0)
            .sum()
        ),

        "Valor no conciliable": int(
            df["diferencia_valor"]
            .isna()
            .sum()
        ),

        "Diferencias de valor": int(
            df["diferencia_valor"]
            .abs()
            .gt(0.01001)
            .sum()
        )
    }
