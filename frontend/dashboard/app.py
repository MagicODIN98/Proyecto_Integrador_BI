
import streamlit as st
import db

st.set_page_config(
    page_title="Top Sport BI",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# DISEÑO GENERAL
# ==================================================

st.markdown("""
<style>

    .block-container {
        padding: 2rem 1.2rem;
        max-width: 1600px;
    }

    /* Controles del menú lateral */

    [data-testid="stSidebarCollapsedControl"],
    [data-testid="collapsedControl"],
    [data-testid="stExpandSidebarButton"],
    [data-testid="stSidebarCollapseButton"] {
        display: flex !important;
        visibility: visible !important;
        opacity: 1 !important;
        pointer-events: auto !important;
        z-index: 999999 !important;
        color: #F1F5F9 !important;
    }

    /* Menú lateral */

    [data-testid="stSidebar"] {
        background-color: #111827;
        border-right: 1px solid #263449;
    }

    [data-testid="stSidebarNav"] {
        display: block !important;
        visibility: visible !important;
    }

    [data-testid="stSidebarNav"] a {
        border-radius: 9px;
        padding: 10px 12px;
        margin-bottom: 3px;
    }

    [data-testid="stSidebarNav"] a:hover {
        background-color: #1E293B;
    }

    [data-testid="stSidebarNav"] a[aria-current="page"] {
        background-color: #2563EB;
        color: #FFFFFF;
        font-weight: 600;
    }

    /* Títulos */

    h1 {
        font-size: 2.2rem !important;
        font-weight: 750 !important;
    }

    h2 {
        font-size: 1.6rem !important;
    }

    h3 {
        font-size: 1.2rem !important;
    }

    /* Tarjetas */

    [data-testid="stMetric"] {
        background-color: #172033;
        border: 1px solid #263449;
        border-radius: 12px;
        padding: 10px;
        min-width: 0;
        min-height: 110px;
    }

    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] p {
        font-size: 0.85rem !important;
        color: #CBD5E1;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: unset !important;
        overflow-wrap: anywhere;
        line-height: 1.4;
    }

    [data-testid="stMetricValue"],
    [data-testid="stMetricValue"] div {
        font-size: 1.35rem !important;
        font-weight: 700;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: unset !important;
        overflow-wrap: anywhere;
    }

    /* Botones */

    .stButton button,
    .stDownloadButton button,
    .stFormSubmitButton button {
        border-radius: 8px;
        font-weight: 600;
    }

    .stButton button:hover,
    .stDownloadButton button:hover,
    .stFormSubmitButton button:hover {
        border-color: #3B82F6;
        color: #60A5FA;
    }

    /* Tablas */

    [data-testid="stDataFrame"] {
        border-radius: 10px;
        overflow: hidden;
        border: 1px solid #263449;
    }

    /* Gráficas */

    [data-testid="stPlotlyChart"] {
        background-color: #172033;
        border: 1px solid #263449;
        border-radius: 12px;
        padding: 10px;
    }

    /* Pestañas */

    [data-baseweb="tab-list"] {
        gap: 12px;
    }

    [data-baseweb="tab"] {
        font-weight: 600;
    }

</style>
""", unsafe_allow_html=True)


# ==================================================
# PÁGINAS DEL SISTEMA
# ==================================================

paginas = [

    st.Page(
        "paginas/resumen.py",
        title="Resumen ejecutivo",
        icon=":material/dashboard:",
        default=True
    ),

    st.Page(
        "paginas/vender.py",
        title="Vender",
        icon=":material/shopping_cart:"
    ),

    st.Page(
        "paginas/inventario.py",
        title="Inventario",
        icon=":material/inventory_2:"
    ),

    st.Page(
        "paginas/estadisticas.py",
        title="Estadísticas",
        icon=":material/monitoring:"
    ),

    st.Page(
        "paginas/proveedores.py",
        title="Proveedores",
        icon=":material/local_shipping:"
    ),

    st.Page(
        "paginas/recomendaciones.py",
        title="Recomendaciones",
        icon=":material/lightbulb:"
    ),

    st.Page(
        "paginas/simulador.py",
        title="Simulador",
        icon=":material/calculate:"
    ),

    st.Page(
        "paginas/calidad.py",
        title="Calidad",
        icon=":material/verified_user:"
    ),

]


# ==================================================
# NAVEGACIÓN LATERAL
# ==================================================

pagina = st.navigation(
    paginas,
    position="sidebar",
    expanded=True
)


# ==================================================
# MENÚ DE RESPALDO
# ==================================================

with st.popover("☰ Menú de navegación"):

    for opcion in paginas:
        st.page_link(opcion)


# ==================================================
# CONEXIÓN ORIGINAL
# ==================================================

try:

    db.consultar("SELECT 1 FROM pos.producto LIMIT 1")

except Exception as error:

    st.error(
        "No hay conexión con la base. "
        "Revisa .streamlit/secrets.toml "
        f"y los scripts de PostgreSQL.\n\n{error}"
    )

    st.stop()


# ==================================================
# EJECUCIÓN
# ==================================================

if aviso := st.session_state.pop("aviso", None):

    st.success(aviso)

pagina.run()
