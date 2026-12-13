"""Top Sport BI · MVP para el proyecto integrador.
Ejecutar: streamlit run dashboard/app.py
Los datos de demostración son 100% sintéticos. El Excel real se procesa en memoria.
"""
from __future__ import annotations

import random
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

CATEGORIAS = ["Mujer", "Hombre", "Tenis", "Tacos fútbol", "Jerseys", "Ropa interior", "Accesorios"]
MARCA_DEMO = ["Marca Norte", "Marca Sur", "Marca Este", "Marca Oeste"]


@st.cache_data(show_spinner=False)
def datos_demo():
    """Genera una simulación reproducible, sin datos de Top Sport."""
    rng = random.Random(20261211)
    productos = []
    for ci, categoria in enumerate(CATEGORIAS):
        for p in range(1, 23):
            productos.append({
                "SKU": f"DEMO-{ci+1:02}-{p:03}",
                "Tipo": categoria,
                "Marca": rng.choice(MARCA_DEMO),
                "Modelo / descripción": f"Artículo ficticio {ci+1}-{p}",
                "categoria_hoja": categoria,
                "Disponible": rng.randint(0, 28),
            })
    catalogo = pd.DataFrame(productos)
    ventas = []
    for i in range(1400):
        prod = rng.choice(productos)
        cantidad = rng.randint(1, 4)
        precio = rng.randrange(120, 2300, 20)
        descuento = rng.choice([0, 0, 0, 20, 50])
        cobrado = cantidad * precio - descuento
        costo = round(cobrado * rng.uniform(0.50, 0.82), 2)
        ventas.append({
            "Ticket": f"SIM-{(i//2)+1:05}",
            "Fecha": date(2025, 1, 1) + timedelta(days=rng.randint(0, 364)),
            "SKU": prod["SKU"],
            "Piezas": cantidad,
            "Cobrado": cobrado,
            "Ganancia bruta": round(cobrado-costo, 2),
        })
    return pd.DataFrame(ventas), catalogo


def leer_excel(archivo):
    """Lee exclusivamente en memoria las hojas autorizadas por el usuario."""
    hojas = pd.read_excel(archivo, sheet_name=CATEGORIAS + ["Ventas"], engine="openpyxl")
    catalogos = []
    for categoria in CATEGORIAS:
        tabla = hojas[categoria].copy()
        tabla["categoria_hoja"] = categoria
        catalogos.append(tabla)
    catalogo = pd.concat(catalogos, ignore_index=True)
    ventas = hojas["Ventas"].copy()
    requeridos_ventas = {"Ticket", "Fecha", "SKU", "Piezas", "Cobrado", "Ganancia bruta"}
    requeridos_catalogo = {"SKU", "Tipo", "Marca", "Modelo / descripción", "Disponible"}
    faltan_v = requeridos_ventas - set(ventas.columns)
    faltan_c = requeridos_catalogo - set(catalogo.columns)
    if faltan_v or faltan_c:
        raise ValueError(f"Faltan columnas. Ventas: {sorted(faltan_v)}; catálogo: {sorted(faltan_c)}")
    return ventas, catalogo


def preparar(ventas, catalogo):
    """Comprueba relaciones y produce una tabla analítica sin perder evidencias."""
    ventas = ventas.copy()
    catalogo = catalogo.copy()
    ventas["SKU"] = ventas["SKU"].astype("string").str.strip()
    catalogo["SKU"] = catalogo["SKU"].astype("string").str.strip()
    for col in ("Cobrado", "Ganancia bruta", "Piezas"):
        ventas[col] = pd.to_numeric(ventas[col], errors="coerce")
    catalogo["Disponible"] = pd.to_numeric(catalogo["Disponible"], errors="coerce")
    ventas["Fecha"] = pd.to_datetime(ventas["Fecha"], errors="coerce")
    duplicados = int(catalogo["SKU"].duplicated().sum())
    if duplicados:
        raise ValueError(f"Hay {duplicados} SKU duplicados en catálogo; no se puede unir con seguridad.")
    dimensiones = catalogo[["SKU", "Tipo", "Marca", "Modelo / descripción", "categoria_hoja"]]
    salida = ventas.merge(dimensiones, on="SKU", how="left", validate="many_to_one", indicator=True)
    controles = {
        "Filas en ventas": len(ventas),
        "Filas después del enlace": len(salida),
        "Productos en catálogo": len(catalogo),
        "SKU sin correspondencia": int((salida["_merge"] != "both").sum()),
        "Ventas con fecha inválida": int(ventas["Fecha"].isna().sum()),
        "Ventas con importes no numéricos": int(ventas[["Cobrado", "Ganancia bruta", "Piezas"]].isna().any(axis=1).sum()),
        "Inventario con existencias negativas": int((catalogo["Disponible"] < 0).sum()),
    }
    salida = salida.drop(columns=["_merge"])
    return salida, catalogo, controles


def pesos(valor):
    return "$" + f"{valor:,.2f}"


def grafica(bd, campo, medida, titulo, horizontal=False):
    if bd.empty:
        st.info("Sin registros para mostrar con los filtros seleccionados.")
        return
    if horizontal:
        fig = px.bar(bd, x=medida, y=campo, orientation="h", title=titulo)
    else:
        fig = px.bar(bd, x=campo, y=medida, title=titulo)
    fig.update_layout(height=350, margin=dict(l=10, r=10, t=55, b=10), legend_title_text="")
    st.plotly_chart(fig, use_container_width=True)


st.set_page_config(page_title="Top Sport | Inteligencia de Negocios", page_icon="📊", layout="wide")
st.markdown("""<style>
.block-container {max-width: 1440px; padding-top: 1.5rem;}
[data-testid="stMetric"] {background: #15263b; border: 1px solid #39546a; padding: 14px; border-radius: 12px;}
[data-testid="stMetricLabel"], [data-testid="stMetricValue"] {color: #f6faff;}
h1, h2, h3 {letter-spacing: -.025em;}
</style>""", unsafe_allow_html=True)
st.title("🏁 Top Sport · Inteligencia de Negocios")
st.caption("Sistema de apoyo a decisiones | Proyecto Integrador BI | Versión inicial para revisión del equipo")

with st.sidebar:
    st.header("Origen de datos")
    archivo = st.file_uploader("Excel de Top Sport (.xlsx)", type=["xlsx"], help="Ejecutar localmente. No publicar el archivo real.")
    if archivo is None:
        st.warning("DEMOSTRACIÓN: los datos actuales son 100% sintéticos y no describen a Top Sport.")
        ventas_raw, catalogo_raw = datos_demo()
        origen = "SINTÉTICO · DEMOSTRACIÓN"
    else:
        try:
            ventas_raw, catalogo_raw = leer_excel(archivo)
        except Exception as error:
            st.error(f"No se pudo leer el Excel: {error}")
            st.stop()
        origen = "EXCEL CARGADO POR EL USUARIO"
        st.info("Estos datos se utilizan en la sesión local. No subas el archivo real a GitHub.")

try:
    ventas, productos, control = preparar(ventas_raw, catalogo_raw)
except Exception as error:
    st.error(f"Error de integración: {error}")
    st.stop()

if control["SKU sin correspondencia"] or control["Ventas con fecha inválida"] or control["Ventas con importes no numéricos"]:
    st.error("La fuente tiene problemas de calidad. Consulta la página Calidad antes de tomar decisiones.")
    ventas_validas = ventas.dropna(subset=["Fecha", "Cobrado", "Ganancia bruta", "Piezas"])
    ventas_validas = ventas_validas.loc[ventas_validas["categoria_hoja"].notna()]
else:
    ventas_validas = ventas

fechas = ventas_validas["Fecha"].dropna()
if fechas.empty:
    st.error("No existen ventas con fechas válidas.")
    st.stop()
minimo, maximo = fechas.min().date(), fechas.max().date()
categorias = sorted(productos["categoria_hoja"].dropna().unique().tolist())
marcas = sorted(productos["Marca"].dropna().unique().tolist())
with st.sidebar:
    st.divider()
    st.subheader("Filtros")
    periodo = st.date_input("Periodo de ventas", value=(minimo, maximo), min_value=minimo, max_value=maximo)
    if isinstance(periodo, (list, tuple)) and len(periodo) == 2:
        desde, hasta = periodo
    else:
        desde, hasta = minimo, maximo
    filtro_cat = st.multiselect("Categoría", categorias, default=categorias)
    filtro_marca = st.multiselect("Marca", marcas, default=marcas)
    st.caption("El periodo afecta las ventas; el inventario representa únicamente el estado actual.")

vista = ventas_validas.loc[
    ventas_validas["Fecha"].dt.date.between(desde, hasta)
    & ventas_validas["categoria_hoja"].isin(filtro_cat)
    & ventas_validas["Marca"].isin(filtro_marca)
].copy()
inv = productos.loc[productos["categoria_hoja"].isin(filtro_cat) & productos["Marca"].isin(filtro_marca)].copy()
netas = float(vista["Cobrado"].sum())
margen = float(vista["Ganancia bruta"].sum())
tickets = int(vista["Ticket"].nunique())
piezas = float(vista["Piezas"].sum())
agotados = int((inv["Disponible"] == 0).sum())
porcentaje_agotados = 100*agotados/len(inv) if len(inv) else None

st.info(f"Origen seleccionado: {origen}. Registros visibles: {len(vista)} líneas de venta.")

resumen, detalle, calidad, inventario = st.tabs([
    "📊 Resumen ejecutivo",
    "🔍 Análisis detallado",
    "🛡️ Calidad y limitaciones",
    "📦 Inventario"
])
with resumen:
    a,b,c = st.columns(3)
    a.metric("Ventas netas", pesos(netas))
    b.metric("Margen bruto", pesos(margen))
    c.metric("Margen bruto %", f"{100*margen/netas:.2f}%" if netas else "N/A")
    d,e,f = st.columns(3)
    d.metric("Ticket promedio", pesos(netas/tickets) if tickets else "N/A")
    e.metric("Unidades vendidas", f"{piezas:,.0f}")
    f.metric("Productos agotados actuales", f"{porcentaje_agotados:.1f}%" if porcentaje_agotados is not None else "N/A")
    st.caption("El último KPI es inventario actual; NO equivale a cierres históricos sin existencias.")
    uno,dos = st.columns(2)
    with uno:
        por_mes = vista.assign(Mes=vista["Fecha"].dt.to_period("M").astype(str)).groupby("Mes", as_index=False)["Cobrado"].sum()
        grafica(por_mes, "Mes", "Cobrado", "Ventas por mes (MXN)")
    with dos:
        por_cat = vista.groupby("categoria_hoja", as_index=False)["Cobrado"].sum().sort_values("Cobrado")
        grafica(por_cat, "categoria_hoja", "Cobrado", "Ventas por categoría (MXN)", True)

with detalle:
    uno,dos = st.columns(2)
    with uno:
        por_producto = vista.groupby(["SKU","Modelo / descripción"], as_index=False)["Cobrado"].sum().nlargest(10, "Cobrado").sort_values("Cobrado")
        grafica(por_producto, "Modelo / descripción", "Cobrado", "10 artículos con más ingresos", True)
    with dos:
        rent = vista.groupby("categoria_hoja", as_index=False)[["Cobrado", "Ganancia bruta"]].sum()
        rent["Margen %"] = rent.apply(lambda r: 100*r["Ganancia bruta"]/r["Cobrado"] if r["Cobrado"] else 0, axis=1)
        grafica(rent.sort_values("Margen %"), "categoria_hoja", "Margen %", "Margen bruto por categoría", True)
    uno,dos = st.columns(2)
    with uno:
        marcas_ventas = vista.groupby("Marca", as_index=False)["Cobrado"].sum().sort_values("Cobrado")
        grafica(marcas_ventas, "Marca", "Cobrado", "Ventas por marca", True)
    with dos:
        stock = inv.assign(Estado=inv["Disponible"].map(lambda x: "Agotado" if x == 0 else "Con existencias"))
        estados = stock.groupby("Estado", as_index=False).size()
        if not estados.empty:
            st.plotly_chart(px.pie(estados, names="Estado", values="size", hole=.55, title="Inventario actual"), use_container_width=True)
    st.subheader("Consulta de ventas filtradas")
    columnas = ["Fecha", "Ticket", "SKU", "Modelo / descripción", "categoria_hoja", "Marca", "Piezas", "Cobrado", "Ganancia bruta"]
    st.dataframe(vista[columnas].sort_values("Fecha", ascending=False), use_container_width=True, hide_index=True)
    st.download_button("Exportar CSV filtrado", vista[columnas].to_csv(index=False).encode("utf-8-sig"), "ventas_filtradas.csv", "text/csv")

with calidad:
    st.subheader("Comprobaciones de integridad")
    st.dataframe(pd.DataFrame([{"Prueba": k, "Resultado": v} for k, v in control.items()]), use_container_width=True, hide_index=True)
    st.markdown("#### Preguntas de negocio orientadoras")
    preguntas = [
        "P01. ¿Qué categoría concentra más ventas?",
        "P02. ¿Qué categoría tiene menor margen bruto porcentual?",
        "P03. ¿Cuántos productos están agotados actualmente?",
        "P04. ¿Qué mes concentró mayores ventas?",
        "P05. ¿Cuáles son los 10 productos de mayor ingreso?",
        "P06. ¿Cuál es el margen bruto total?",
        "P07. ¿Cuál es el ticket promedio?",
        "P08. ¿Cómo se distribuyen las ventas por marca?",
    ]
    for pregunta in preguntas:
        st.write(pregunta)
    st.warning("Limitación: el archivo solo ofrece un inventario actual; no registra cierres diarios históricos. Los productos agotados actuales no son prueba de desabasto a lo largo del tiempo.")
    st.warning("Limitación: la fuente real contiene menos de 1,000 líneas de venta; el equipo deberá gestionar la excepción prevista en la guía.")
    if archivo is None:
        st.error("Este modo utiliza datos completamente ficticios. No atribuyas cifras o conclusiones al negocio real.")
with inventario:
    from vista_inventario import mostrar_inventario
    mostrar_inventario()
st.caption("Proyecto integrador de Inteligencia de Negocios · MVP en revisión · Sin login ni sistema de captura de ventas")
