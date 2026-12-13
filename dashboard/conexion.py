
"""Conexión local a PostgreSQL; sin credenciales en el código."""


def conectar(
    password,
    host="localhost",
    port=5432,
    dbname="top_sport_bi",
    user="postgres"
):
    import psycopg

    return psycopg.connect(
        host=host,
        port=port,
        dbname=dbname,
        user=user,
        password=password,
        connect_timeout=5,
        options="-c statement_timeout=15000"
    )
