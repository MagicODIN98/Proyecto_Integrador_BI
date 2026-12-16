"""Top Sport. Ejecutar desde la raíz: streamlit run frontend/dashboard/app.py"""
import streamlit as st

import db

st.set_page_config(page_title="Top Sport", page_icon="🏁", layout="wide")
pagina = st.navigation([
    st.Page("paginas/vender.py", title="Vender", icon="🛒", default=True),
    st.Page("paginas/inventario.py", title="Inventario", icon="📦"),
    st.Page("paginas/estadisticas.py", title="Estadísticas", icon="📊"),
    st.Page("paginas/calidad.py", title="Calidad", icon="🛡️"),
])
try:
    db.consultar("SELECT 1 FROM pos.producto LIMIT 1")
except Exception as error:
    st.error("No hay conexión con la base. Revisa .streamlit/secrets.toml y que hayas "
             f"ejecutado los scripts 01, 02 y 10.\n\n{error}")
    st.stop()
if aviso := st.session_state.pop("aviso", None):
    st.success(aviso)
pagina.run()
