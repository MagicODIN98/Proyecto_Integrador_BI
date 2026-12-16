# Top Sport BI — Interfaz del sistema (MVP)

Esta carpeta contiene una **primera interfaz funcional** del Sistema de Inteligencia de Negocios de Top Sport.

## Ejecutar

En Windows, instalar Python 3.11 o superior, abrir una terminal en la raíz del repositorio y ejecutar:

    py -3 -m pip install -r requirements.txt
    py -3 -m streamlit run frontend/dashboard/app.py

Se abrirá una página local (normalmente http://localhost:8501).

## Fuentes de datos

- **Sin Excel**: genera datos **100% sintéticos** para visualizar el diseño y los filtros. Estas cifras NO representan operaciones reales.
- **Con Excel local**: desde la barra lateral cargar el archivo original de Top Sport; el procesamiento se realiza en memoria en la sesión local. No subir datos privados al repositorio público.
- Hojas esperadas: Mujer, Hombre, Tenis, Tacos fútbol, Jerseys, Ropa interior, Accesorios y Ventas.

## Secciones

1. **Resumen ejecutivo:** seis indicadores y ventas por mes/categoría.
2. **Análisis detallado:** productos, marcas, márgenes, inventario y descarga de CSV filtrado.
3. **Calidad y limitaciones:** integración por SKU, problemas detectados, preguntas de negocio y advertencias metodológicas.

Filtros por periodo, categoría y marca. La fecha NO filtra existencias actuales.

## Alcance y pendientes

Es una **versión inicial para revisión del equipo**, no la entrega final acreditada. Antes de entregar, deben completar:
- ETL formal, rechazados y bitácora de cambios;
- modelo dimensional documentado, fichas y pruebas manuales de KPI;
- segunda carga, recarga idempotente y reproducción por otro integrante;
- revisión de preguntas/metas con propietario y situación del mínimo de 1,000 eventos;
- informe, evidencia de aceptación y protección de datos.

No se requiere un sistema de caja, registro de ventas, login, facturación ni tiempo real, según la guía del profesor.

## Base de datos (PostgreSQL)

1. Crear la base `top_sport` y ejecutar, en orden, los scripts 01, 02 (datos privados, no subir) y `sql/10_punto_de_venta.sql`.
2. Copiar `.streamlit/secrets.toml.example` como `.streamlit/secrets.toml` y escribir la contraseña.
3. Instalar y ejecutar desde la raíz del repositorio.

La app ahora lee PostgreSQL, ya no el Excel, y tiene las páginas Vender, Inventario, Estadísticas y Calidad.
