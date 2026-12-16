# S04 – Actividad 4 · Limpieza y rechazo justificado de registros

**Objetivo.** Aplicar reglas reproducibles para gestionar nulos, claves inválidas, duplicados y valores fuera de rango de las fuentes de Top Sport. Conservar los registros originales y separar en salidas identificables los datos aceptados y rechazados.

**Metodología.** Se ejecutó un script de Python 3 estándar sobre el XLSX original, extrayendo las hojas de productos, ventas, compras, gastos y proveedores. Se validaron unicidad de SKU/proveedor/folio, referencias a catálogos, obligatoriedad, tipos, rangos, coherencia de importes y fórmulas de inventario. Las fechas seriales de Excel se convirtieron a ISO (`AAAA-MM-DD`) en salidas nuevas. Cada registro conserva su fila de origen.

**Resultados.** Se aceptaron 688 productos, 286 líneas de ventas, 120 compras, 39 gastos y 12 proveedores. No se encontraron registros que infringieran las reglas implementadas; el archivo `registros_rechazados.csv` contiene únicamente encabezados. Esta salida es válida y evita inventar errores inexistentes.

**Limitaciones.** No se verifican hechos externos que el XLSX no documenta: autorizaciones, autenticidad de operaciones, stock histórico por fecha, datos bancarios ni un sistema transaccional independiente. Los umbrales de calidad son reglas documentadas para este ejercicio y pueden necesitar aprobación del equipo.

**Conclusión.** El conjunto supera las reglas aplicadas y queda preparado para integración. El proceso es reproducible mediante `07_CODIGO/generar_entregables.py`, sin cambios a las hojas originales.

**Evidencias:** `reglas_calidad.md`, archivos `*_aceptados.csv`, `registros_rechazados.csv`, `bitacora_calidad.csv`, `08_PRUEBAS/resultados_pruebas.csv`.
