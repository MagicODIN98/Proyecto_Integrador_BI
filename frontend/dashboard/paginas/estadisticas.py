import pandas as pd
import plotly.express as px
import streamlit as st

import db

st.title("Estadísticas")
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
if v.empty:
    st.info("Todavía no hay ventas.")
    st.stop()
v["fecha"], c["fecha"] = pd.to_datetime(v.fecha), pd.to_datetime(c.fecha)

a, b, col_marca, d = st.columns(4)
fechas = pd.concat([v.fecha, c.fecha])
minimo, maximo = fechas.min().date(), fechas.max().date()
periodo = a.date_input("Periodo", (minimo, maximo), min_value=minimo, max_value=maximo)
secciones = b.multiselect("Sección", sorted(inv.seccion.unique()), placeholder="Todas")
marcas = col_marca.multiselect("Marca", sorted(inv.marca.dropna().unique()), placeholder="Todas")
agrupar = d.selectbox("Agrupar por", ["Mes", "Semana", "Día"])


def filtrar(df, con_fecha=True):
    if con_fecha and len(periodo) == 2:
        df = df[df.fecha.between(pd.Timestamp(periodo[0]), pd.Timestamp(periodo[1]))]
    if secciones:
        df = df[df.seccion.isin(secciones)]
    if marcas:
        df = df[df.marca.isin(marcas)]
    return df


v, c, inv = filtrar(v), filtrar(c), filtrar(inv, con_fecha=False)
desc = v[v.descuento > 0]
SIN = "Sin datos"
kpis = [
    ("Stock disponible", f"{inv.existencia.sum():,.0f} piezas" if len(inv) else SIN),
    ("Referencias agotadas", f"{100 * (inv.existencia == 0).mean():.2f}%" if len(inv) else SIN),
    ("Valor del inventario al costo",
     f"${(inv.existencia * inv.costo).sum():,.2f}" if len(inv) else SIN),
    ("Unidades vendidas", f"{v.piezas.sum():,.0f}" if len(v) else SIN),
    ("Compras a proveedores", f"${c.importe.sum():,.2f}" if len(c) else SIN),
    ("Margen en ventas con descuento",
     f"{100 * desc.ganancia.sum() / desc.importe.sum():.2f}%" if desc.importe.sum() else SIN),
]
for fila in (kpis[:3], kpis[3:]):
    for col, (titulo, valor) in zip(st.columns(3), fila):
        col.metric(titulo, valor, border=True)
st.caption("Inventario: existencia actual, el periodo no lo afecta. "
           "Compras: solo el historial cargado desde el Excel.")
if v.empty:
    st.info("No hay ventas con estos filtros.")
    st.stop()


def barras(datos, x, y, titulo):
    st.plotly_chart(px.bar(datos, x=x, y=y, title=titulo,
                           orientation="h" if y in ("descripcion", "seccion", "marca") else "v"))


def total(campo):
    return v.groupby(campo, as_index=False).importe.sum().sort_values("importe")


regla = {"Mes": "MS", "Semana": "W-MON", "Día": "D"}[agrupar]
serie = v.resample(regla, on="fecha", label="left", closed="left").importe.sum().reset_index()
barras(serie, "fecha", "importe", f"Ventas por {agrupar.lower()} (MXN)")
a, b = st.columns(2)
with a:
    barras(total("seccion"), "importe", "seccion", "Ventas por sección")
    barras(total("descripcion").tail(10), "importe", "descripcion", "10 modelos con más ingresos")
with b:
    barras(total("marca"), "importe", "marca", "Ventas por marca")
    m = v.groupby("seccion", as_index=False)[["importe", "ganancia"]].sum()
    m["margen"] = 100 * m.ganancia / m.importe.where(m.importe != 0)
    barras(m.sort_values("margen"), "margen", "seccion", "Margen % por sección")
st.download_button("Descargar CSV", v.to_csv(index=False).encode("utf-8-sig"),
                   "ventas.csv", "text/csv")