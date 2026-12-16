import pandas as pd
import plotly.express as px
import streamlit as st

import db

st.title("Estadísticas")
v = db.consultar("""
    SELECT v.fecha, v.piezas, v.importe::float, v.ganancia::float, v.ticket,
           p.sku, p.descripcion, p.seccion, p.marca
    FROM pos.v_ventas v JOIN pos.producto p USING (id_producto)""")
if v.empty:
    st.info("Todavía no hay ventas.")
    st.stop()
v["fecha"] = pd.to_datetime(v.fecha)

a, b, c, d = st.columns(4)
minimo, maximo = v.fecha.min().date(), v.fecha.max().date()
periodo = a.date_input("Periodo", (minimo, maximo), min_value=minimo, max_value=maximo)
secciones = b.multiselect("Sección", sorted(v.seccion.unique()), placeholder="Todas")
marcas = c.multiselect("Marca", sorted(v.marca.dropna().unique()), placeholder="Todas")
agrupar = d.selectbox("Agrupar por", ["Mes", "Semana", "Día"])
if len(periodo) == 2:
    v = v[v.fecha.between(pd.Timestamp(periodo[0]), pd.Timestamp(periodo[1]))]
if secciones:
    v = v[v.seccion.isin(secciones)]
if marcas:
    v = v[v.marca.isin(marcas)]
if v.empty:
    st.info("No hay ventas con estos filtros.")
    st.stop()

inv = db.productos()
if secciones:
    inv = inv[inv.seccion.isin(secciones)]
if marcas:
    inv = inv[inv.marca.isin(marcas)]
netas, margen, tickets = v.importe.sum(), v.ganancia.sum(), v.ticket.nunique()
kpis = [
    ("Ventas netas", f"${netas:,.2f}"),
    ("Margen bruto", f"${margen:,.2f}"),
    ("Margen %", f"{100 * margen / netas:.2f}%" if netas else "N/A"),
    ("Ticket promedio", f"${netas / tickets:,.2f}"),
    ("Unidades vendidas", f"{v.piezas.sum():,.0f}"),
    ("Agotados hoy", f"{100 * (inv.existencia == 0).mean():.1f}%" if len(inv) else "N/A"),
]
for fila in (kpis[:3], kpis[3:]):
    for col, (titulo, valor) in zip(st.columns(3), fila):
        col.metric(titulo, valor, border=True)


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
