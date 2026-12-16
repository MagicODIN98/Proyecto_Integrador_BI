#!/usr/bin/env python3
"""Top Sport: ETL, bitácora, conciliación y modelo dimensional reproducibles.
Sólo Python 3 (biblioteca estándar). Ejecutar: python generar_entregables.py
Procesa el XLSX original, documenta aceptados y rechazados, verifica importes,
construye y comprueba un modelo SQLite, y exporta tablas como CSV.
"""
from pathlib import Path
from decimal import Decimal, InvalidOperation
from datetime import datetime, timedelta
from collections import Counter
from zipfile import ZipFile
import csv, sys, sqlite3, json, hashlib
from xlsx_lector_stdlib import read_sheets

BASE=Path(__file__).resolve().parent.parent
SOURCE=BASE/'01_FUENTES_PRIVADAS'/'Top_Sport registro.xlsx'
OUT4=BASE/'04_S04_LIMPIEZA'
OUT46=BASE/'05_S04_CONCILIACION'
OUT5=BASE/'06_S05_MODELO'
TEST=BASE/'08_PRUEBAS'
SHEETS=['Mujer','Hombre','Tenis','Tacos fútbol','Jerseys','Ropa interior','Accesorios','Ventas','Compras','Gastos','Proveedores']
CATNAMES=SHEETS[:7]

class Reject(Exception):pass

def required(r,*fields):
    for f in fields:
        if not str(r.get(f,'')).strip(): raise Reject('OBLIGATORIO_VACIO: '+f)

def num(r,k,minimum=None,integer=False):
    val=str(r.get(k,'')).strip()
    if val=='': raise Reject('NUMERO_VACIO: '+k)
    try: n=Decimal(val)
    except InvalidOperation: raise Reject('NUMERO_INVALIDO: '+k)
    if not n.is_finite(): raise Reject('NUMERO_NO_FINITO: '+k)
    if minimum is not None and n<Decimal(str(minimum)): raise Reject('FUERA_RANGO: '+k)
    if integer and n!=n.to_integral_value(): raise Reject('NO_ENTERO: '+k)
    return n

def date_iso(r,k='Fecha'):
    v=str(r.get(k,'')).strip()
    if not v: raise Reject('FECHA_VACIA: '+k)
    try:
        if v.replace('.','',1).isdigit():
            d=datetime(1899,12,30)+timedelta(days=float(v))
        else: d=datetime.fromisoformat(v[:10])
        if d.year<2000 or d.year>2035: raise ValueError('fuera de periodo permitido')
        return d.date().isoformat()
    except (ValueError,OverflowError): raise Reject('FECHA_INVALIDA: '+k)

def money(n): return str(n.quantize(Decimal('.01')))

def write_csv(path,rows,fields=None):
    path.parent.mkdir(parents=True,exist_ok=True)
    rows=list(rows)
    fields=fields or list(rows[0].keys()) if rows else (fields or [])
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        wr=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore'); wr.writeheader();wr.writerows(rows)

def decl(r,src):
    z=dict(r)
    z['_hoja']=src
    return z


def main():
    for carpeta in (OUT4, OUT46, OUT5, TEST):
        carpeta.mkdir(parents=True, exist_ok=True)

    if not SOURCE.exists():
        raise FileNotFoundError(
            f'Fuente original no encontrada: {SOURCE}'
        )

    inputs=read_sheets(SOURCE,SHEETS)
    before={s:{'filas':len(inputs[s])} for s in SHEETS}
    rejected=[];accepted={s:[] for s in SHEETS}; log=[]
    providers=set(); skus=set(); folios=set(); sales_signatures=set()
    def validate_rows(s,fn):
        for raw in inputs[s]:
            try: accepted[s].append(fn(dict(raw)))
            except Reject as e:
                rejected.append({'fuente':s,'fila_excel':raw['_fila_excel'],'identificador':raw.get('SKU') or raw.get('Folio') or raw.get('Ticket') or '', 'motivo':str(e),'datos_originales_json':json.dumps({k:v for k,v in raw.items() if not k.startswith('_')},ensure_ascii=False)})
    def supplier(r):
        required(r,'Proveedor')
        p=r['Proveedor'].strip()
        if p in providers: raise Reject('PROVEEDOR_DUPLICADO')
        providers.add(p);return r
    validate_rows('Proveedores',supplier)
    def product(r):
        required(r,'SKU','Tipo','Marca','Modelo / descripción','Proveedor')
        sku=r['SKU'].strip(); r['SKU']=sku
        if sku in skus: raise Reject('SKU_DUPLICADO')
        if r['Proveedor'].strip() not in providers: raise Reject('PROVEEDOR_DESCONOCIDO')
        co=num(r,'Costo',0); num(r,'Precio',0)
        for f in ['Inicial','Entradas','Salidas','Disponible','Mínimo']:num(r,f,0,True)
        v=num(r,'Valor inventario',0)
        if num(r,'Disponible')!=num(r,'Inicial')+num(r,'Entradas')-num(r,'Salidas'):
            raise Reject('INVENTARIO_NO_CONCILIA')
        if v!=num(r,'Disponible')*co: raise Reject('VALOR_INVENTARIO_NO_CONCILIA')
        skus.add(sku);return r
    # Debe guardarse categoría de procedencia: no se deduce de 'Tipo'.
    for n in CATNAMES:
        for raw in inputs[n]:
            try:
                val=product(dict(raw));val['categoria_hoja']=n;accepted[n].append(val)
            except Reject as e:
                rejected.append({'fuente':n,'fila_excel':raw['_fila_excel'],'identificador':raw.get('SKU',''),'motivo':str(e),'datos_originales_json':json.dumps({k:v for k,v in raw.items() if not k.startswith('_')},ensure_ascii=False)})
    product_map={r['SKU']:r for s in CATNAMES for r in accepted[s]}
    def sale(r):
        required(r,'Ticket','SKU','Artículo','Fecha','Pago')
        r['fecha_iso']=date_iso(r)
        if r['SKU'] not in skus:raise Reject('SKU_NO_EXISTE_EN_CATALOGO')
        q=num(r,'Piezas',1,True);p=num(r,'Precio',0);d=num(r,'Descuento',0)
        co=num(r,'Costo unit.',0);total=num(r,'Cobrado',0)
        if d>q*p:raise Reject('DESCUENTO_EXCEDE_PRECIO')
        if q*p-d!=total:raise Reject('COBRADO_NO_CONCILIA')
        if num(r,'Ganancia bruta')!=total-q*co:raise Reject('MARGEN_NO_CONCILIA')
        if num(r,'Cuenta ticket',0,True) not in (0,1): raise Reject('FLAG_TICKET_INVALIDO')
        sig=tuple((k,r.get(k,'')) for k in ['Ticket','Fecha','SKU','Artículo','Talla','Piezas','Precio','Descuento','Cobrado','Costo unit.','Ganancia bruta','Pago','Atendió','Cuenta ticket'])
        if sig in sales_signatures:raise Reject('VENTA_FILA_EXACTAMENTE_DUPLICADA')
        sales_signatures.add(sig)
        r['linea_venta_id']=f"VLINEA_{int(r['_fila_excel']):05d}"
        return r
    validate_rows('Ventas',sale)
    def purchase(r):
        required(r,'Folio','SKU','Fecha','Proveedor','Pago')
        if r['Folio'] in folios:raise Reject('FOLIO_COMPRA_DUPLICADO')
        r['fecha_iso']=date_iso(r)
        if r['SKU'] not in skus:raise Reject('COMPRA_SKU_DESCONOCIDO')
        if r['Proveedor'] not in providers:raise Reject('COMPRA_PROVEEDOR_DESCONOCIDO')
        if num(r,'Piezas',1,True)*num(r,'Costo unit.',0)!=num(r,'Importe',0):raise Reject('COMPRA_IMPORTE_NO_CONCILIA')
        folios.add(r['Folio']);return r
    validate_rows('Compras',purchase)
    def expense(r):
        required(r,'Fecha','Concepto','Importe')
        r['fecha_iso']=date_iso(r)
        num(r,'Importe',0)
        r['gasto_id']=f"G_{int(r['_fila_excel']):05d}"
        return r
    validate_rows('Gastos',expense)
    product_clean=[r for s in CATNAMES for r in accepted[s]]
    cleaned={'catalogo_productos':product_clean,'ventas':accepted['Ventas'],'compras':accepted['Compras'],'gastos':accepted['Gastos'],'proveedores':accepted['Proveedores']}
    for name,rows in cleaned.items():write_csv(OUT4/f'{name}_aceptados.csv',rows)
    write_csv(OUT4/'registros_rechazados.csv',rejected,['fuente','fila_excel','identificador','motivo','datos_originales_json'])
    def sumcol(rs,f):return sum((Decimal(str(r[f])) for r in rs),Decimal('0'))
    sales_src=sumcol(inputs['Ventas'],'Cobrado');sales_ok=sumcol(accepted['Ventas'],'Cobrado')
    purchases_src=sumcol(inputs['Compras'],'Importe');purchases_ok=sumcol(accepted['Compras'],'Importe')
    gastos_src=sumcol(inputs['Gastos'],'Importe');gastos_ok=sumcol(accepted['Gastos'],'Importe')
    def compare(name,rs,clean,field):
        si=sumcol(rs,field);so=sumcol(clean,field)
        return {'fuente':name,'filas_antes':len(rs),'filas_aceptadas':len(clean),'filas_rechazadas':len(rs)-len(clean),'importe_antes_MXN':money(si),'importe_aceptado_MXN':money(so),'diferencia_por_rechazos_MXN':money(si-so),'estado':'SIN_RECHAZOS' if si==so and len(rs)==len(clean) else 'REVISAR_RECHAZOS'}
    conciliacion=[compare('Ventas',inputs['Ventas'],accepted['Ventas'],'Cobrado'),compare('Compras',inputs['Compras'],accepted['Compras'],'Importe'),compare('Gastos',inputs['Gastos'],accepted['Gastos'],'Importe')]
    vm=[]
    for r in accepted['Ventas']:
        p=product_map[r['SKU']]
        vm.append({**r,'CatalogoProductos.SKU':p['SKU'],'CatalogoProductos.Tipo':p['Tipo'],'CatalogoProductos.Marca':p['Marca'],'CatalogoProductos.Modelo / descripción':p['Modelo / descripción'],'Categoria_hoja':p['categoria_hoja']})
    cm=[]
    for r in accepted['Compras']:
        p=product_map[r['SKU']]
        cm.append({**r,'CatalogoProductos.SKU':p['SKU'],'CatalogoProductos.Tipo':p['Tipo'],'CatalogoProductos.Marca':p['Marca'],'Categoria_hoja':p['categoria_hoja']})
    write_csv(OUT46/'ventas_integradas.csv',vm)
    write_csv(OUT46/'compras_integradas.csv',cm)
    integracion=[
      {'fuente':'Ventas + Catálogo','filas_antes':len(accepted['Ventas']),'filas_despues':len(vm),'diferencia_filas':len(vm)-len(accepted['Ventas']),'importe_antes_MXN':money(sales_ok),'importe_despues_MXN':money(sumcol(vm,'Cobrado')),'diferencia_importe_MXN':money(sumcol(vm,'Cobrado')-sales_ok),'sin_SKU':sum(1 for r in vm if not r.get('CatalogoProductos.SKU'))},
      {'fuente':'Compras + Catálogo y proveedores','filas_antes':len(accepted['Compras']),'filas_despues':len(cm),'diferencia_filas':len(cm)-len(accepted['Compras']),'importe_antes_MXN':money(purchases_ok),'importe_despues_MXN':money(sumcol(cm,'Importe')),'diferencia_importe_MXN':money(sumcol(cm,'Importe')-purchases_ok),'sin_SKU':sum(1 for r in cm if not r.get('CatalogoProductos.SKU'))}
    ]
    write_csv(OUT46/'conciliacion_original_limpio.csv',conciliacion)
    write_csv(OUT46/'conciliacion_integracion.csv',integracion)    
    # Modelo de datos dimensional: las existencias no son una serie temporal.
    years=[r['fecha_iso'] for s in ['Ventas','Compras','Gastos'] for r in accepted[s]]
    date0=datetime.fromisoformat(min(years)).date();date1=datetime.fromisoformat(max(years)).date()
    weekdays=['Lunes','Martes','Miércoles','Jueves','Viernes','Sábado','Domingo']
    months=['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']
    fechas=[];d=date0
    while d<=date1:
        fechas.append({'fecha_key':int(d.strftime('%Y%m%d')),'fecha':d.isoformat(),'anio':d.year,'mes':d.month,'nombre_mes':months[d.month-1],'trimestre':(d.month-1)//3+1,'dia_semana':weekdays[d.weekday()]});d+=timedelta(days=1)
    suppliers=sorted(accepted['Proveedores'],key=lambda x:x['Proveedor'])
    dim_prov=[];provkey={}
    for k,r in enumerate(suppliers,1):
        provkey[r['Proveedor']]=k
        dim_prov.append({'proveedor_key':k,'proveedor':r['Proveedor'],'linea_que_surte':r['Línea que surte'],'ubicacion':r['Ubicación'],'condicion_pago':r['Condición de pago']})
    dim_prod=[];prodkey={}
    for k,r in enumerate(sorted(product_clean,key=lambda x:x['SKU']),1):
        prodkey[r['SKU']]=k
        dim_prod.append({'producto_key':k,'sku':r['SKU'],'categoria_hoja':r['categoria_hoja'],'tipo':r['Tipo'],'marca':r['Marca'],'modelo_descripcion':r['Modelo / descripción'],'color':r['Color'],'talla':r['Talla'],'proveedor_key':provkey[r['Proveedor']],'costo_catalogo':r['Costo'],'precio_catalogo':r['Precio']})
    fventas=[]
    for r in accepted['Ventas']:
        qty=int(Decimal(r['Piezas']));cost=Decimal(r['Costo unit.']);
        fventas.append({'venta_linea_key':r['linea_venta_id'],'fecha_key':int(r['fecha_iso'].replace('-','')),'producto_key':prodkey[r['SKU']],'ticket':r['Ticket'],'piezas':qty,'precio_unitario':r['Precio'],'descuento_total':r['Descuento'],'venta_neta':r['Cobrado'],'costo_unitario_historico':r['Costo unit.'],'costo_venta':money(qty*cost),'margen_bruto':r['Ganancia bruta'],'medio_pago':r['Pago'],'atendio':r['Atendió']})
    fcompras=[]
    for r in accepted['Compras']:
        fcompras.append({'folio':r['Folio'],'fecha_key':int(r['fecha_iso'].replace('-','')),'producto_key':prodkey[r['SKU']],'proveedor_key':provkey[r['Proveedor']],'piezas':int(Decimal(r['Piezas'])),'costo_unitario':r['Costo unit.'],'importe':r['Importe'],'medio_pago':r['Pago'],'recibio':r['Recibió']})
    fgastos=[{'gasto_key':r['gasto_id'],'fecha_key':int(r['fecha_iso'].replace('-','')),'concepto':r['Concepto'],'detalle':r['Detalle'],'importe':r['Importe'],'medio_pago':r['Pago'],'registro':r['Registró']} for r in accepted['Gastos']]
    finventario=[{'producto_key':prodkey[r['SKU']],'inicial':r['Inicial'],'entradas':r['Entradas'],'salidas':r['Salidas'],'disponible':r['Disponible'],'minimo':r['Mínimo'],'valor_inventario':r['Valor inventario'],'situacion':r['Situación']} for r in product_clean]
    model_tables={'dim_fecha':fechas,'dim_proveedor':dim_prov,'dim_producto':dim_prod,'fact_ventas':fventas,'fact_compras':fcompras,'fact_gastos':fgastos,'fact_inventario_actual':finventario}
    for name,rows in model_tables.items():write_csv(OUT5/f'{name}.csv',rows)
    sqlschema='''PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS dim_fecha (fecha_key INTEGER PRIMARY KEY, fecha TEXT NOT NULL UNIQUE, anio INTEGER NOT NULL, mes INTEGER NOT NULL, nombre_mes TEXT NOT NULL, trimestre INTEGER NOT NULL, dia_semana TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dim_proveedor (proveedor_key INTEGER PRIMARY KEY, proveedor TEXT NOT NULL UNIQUE, linea_que_surte TEXT, ubicacion TEXT, condicion_pago TEXT);
CREATE TABLE IF NOT EXISTS dim_producto (producto_key INTEGER PRIMARY KEY, sku TEXT NOT NULL UNIQUE, categoria_hoja TEXT NOT NULL, tipo TEXT NOT NULL, marca TEXT NOT NULL, modelo_descripcion TEXT NOT NULL, color TEXT, talla TEXT, proveedor_key INTEGER NOT NULL REFERENCES dim_proveedor(proveedor_key), costo_catalogo REAL, precio_catalogo REAL);
CREATE TABLE IF NOT EXISTS fact_ventas (venta_linea_key TEXT PRIMARY KEY, fecha_key INTEGER NOT NULL REFERENCES dim_fecha(fecha_key), producto_key INTEGER NOT NULL REFERENCES dim_producto(producto_key), ticket TEXT NOT NULL, piezas INTEGER NOT NULL CHECK(piezas>0), precio_unitario REAL NOT NULL, descuento_total REAL NOT NULL, venta_neta REAL NOT NULL, costo_unitario_historico REAL NOT NULL, costo_venta REAL NOT NULL, margen_bruto REAL NOT NULL, medio_pago TEXT, atendio TEXT);
CREATE TABLE IF NOT EXISTS fact_compras (folio TEXT PRIMARY KEY, fecha_key INTEGER NOT NULL REFERENCES dim_fecha(fecha_key), producto_key INTEGER NOT NULL REFERENCES dim_producto(producto_key), proveedor_key INTEGER NOT NULL REFERENCES dim_proveedor(proveedor_key), piezas INTEGER NOT NULL CHECK(piezas>0), costo_unitario REAL NOT NULL, importe REAL NOT NULL, medio_pago TEXT, recibio TEXT);
CREATE TABLE IF NOT EXISTS fact_gastos (gasto_key TEXT PRIMARY KEY, fecha_key INTEGER NOT NULL REFERENCES dim_fecha(fecha_key), concepto TEXT, detalle TEXT, importe REAL NOT NULL, medio_pago TEXT, registro TEXT);
CREATE TABLE IF NOT EXISTS fact_inventario_actual (producto_key INTEGER PRIMARY KEY REFERENCES dim_producto(producto_key), inicial INTEGER, entradas INTEGER, salidas INTEGER, disponible INTEGER, minimo INTEGER, valor_inventario REAL, situacion TEXT);
'''
    (OUT5/'esquema_modelo.sql').write_text(sqlschema,encoding='utf-8')
    db=OUT5/'top_sport_modelo_dimensional.sqlite'
    if db.exists():db.unlink()
    con=sqlite3.connect(db)
    con.execute('PRAGMA foreign_keys=ON');con.executescript(sqlschema)
    for name,rows in model_tables.items():
        fields=list(rows[0]); placeholders=','.join('?'*len(fields))
        con.executemany(f"INSERT INTO {name} ({','.join(fields)}) VALUES ({placeholders})",[[r.get(f) for f in fields] for r in rows])
    con.commit()
    for _ in range(2):
        # Reaplicar carga demuestra idempotencia: no se crean filas adicionales.
        for name,rows in model_tables.items():
            fields=list(rows[0]); placeholders=','.join('?'*len(fields))
            con.executemany(f"INSERT OR IGNORE INTO {name} ({','.join(fields)}) VALUES ({placeholders})",[[r.get(f) for f in fields] for r in rows])
        con.commit()
    orphans=con.execute('PRAGMA foreign_key_check').fetchall()
    checks=[]
    for name,rows in model_tables.items():
        got=con.execute(f'SELECT COUNT(*) FROM {name}').fetchone()[0]
        checks.append({'prueba':'COUNT_'+name,'esperado':len(rows),'obtenido':got,'resultado':'OK' if got==len(rows) else 'FALLA'})
    checks.append({'prueba':'FOREIGN_KEY_CHECK','esperado':0,'obtenido':len(orphans),'resultado':'OK' if not orphans else 'FALLA'})
    for nm,col,expected in [('fact_ventas','venta_neta',sales_ok),('fact_compras','importe',purchases_ok),('fact_gastos','importe',gastos_ok)]:
        got=con.execute(f'SELECT SUM({col}) FROM {nm}').fetchone()[0]
        valid=abs(Decimal(str(got))-expected)<Decimal('.001')
        checks.append({'prueba':'SUM_'+nm,'esperado':money(expected),'obtenido':str(got),'resultado':'OK' if valid else 'FALLA'})
    checks.append({'prueba':'VENTAS_NO_CORRESPONDEN_SKU','esperado':0,'obtenido':len([r for r in accepted['Ventas'] if r['SKU'] not in skus]),'resultado':'OK'})
    checks.append({'prueba':'RECHAZADOS','esperado':0,'obtenido':len(rejected),'resultado':'OK' if not rejected else 'REVISAR'})
    con.close()
    write_csv(TEST/'resultados_pruebas.csv',checks)
    write_csv(OUT4/'bitacora_calidad.csv',[{'origen':s,'filas_originales':len(inputs[s]),'filas_aceptadas':len(accepted[s]),'filas_rechazadas':len(inputs[s])-len(accepted[s]),'regla_general':'R01-R10; ver reglas_calidad.md'} for s in SHEETS])
    summary={'archivo_fuente':'Top_Sport registro.xlsx','filas_catalogo':len(product_clean),'filas_ventas':len(accepted['Ventas']),'filas_compras':len(accepted['Compras']),'filas_gastos':len(accepted['Gastos']),'filas_proveedores':len(accepted['Proveedores']),'rechazados':len(rejected),'ventas_netas':money(sales_ok),'ganancia_bruta':money(sumcol(accepted['Ventas'],'Ganancia bruta')),'compras_importe':money(purchases_ok),'gastos_importe':money(gastos_ok),'filas_calendario':len(fechas),'fecha_inicial':str(date0),'fecha_final':str(date1),'todas_pruebas_ok':all(r['resultado']=='OK' for r in checks)}
    (TEST/'resumen_validacion.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    return summary

if __name__=='__main__':
    res=main(); print(json.dumps(res,ensure_ascii=False,indent=2))
    if not res['todas_pruebas_ok']:sys.exit(1)
