#!/usr/bin/env python3
"""Top Sport: ETL del Excel original a PostgreSQL (modelo de sql/01).
Uso, desde la raíz:  python backend/etl/generar_entregables.py "ruta/al/Excel.xlsx"
Conexión: variable DB_URL o .streamlit/secrets.toml. Repetir la carga no duplica.
"""
from pathlib import Path
from decimal import Decimal, InvalidOperation
from datetime import date, datetime, timedelta
import csv, sys, json, os, tomllib
from xlsx_lector_stdlib import read_sheets

RAIZ=Path(__file__).resolve().parents[2]
SALIDA=RAIZ/'salidas'/'etl'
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


def validar(origen):
    if not origen.exists():
        raise FileNotFoundError(
            f'Fuente original no encontrada: {origen}'
        )

    inputs=read_sheets(origen,SHEETS)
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
    return inputs,accepted,rejected

def url_base():
    if os.environ.get('DB_URL'): return os.environ['DB_URL']
    with open(RAIZ/'.streamlit'/'secrets.toml','rb') as f: return tomllib.load(f)['db_url']

def cargar(con,ok):
    if con.execute("SELECT to_regclass('dim_fecha')").fetchone()[0] is None:
        con.execute((RAIZ/'sql'/'01_modelo_dimensional_top_sport.sql').read_text(encoding='utf-8'))
    resumen={};conflictos=[]
    def insertar(tabla,filas):
        nuevas=0
        for fila in filas:
            marcas=','.join(['%s']*len(fila))
            nuevas+=con.execute(f'INSERT INTO {tabla} VALUES ({marcas}) ON CONFLICT DO NOTHING',fila).rowcount
        resumen[tabla]={'leidas':len(filas),'insertadas':nuevas,'ya_existian':len(filas)-nuevas}
    def claves(tabla,columna,id_columna,valores):
        """Respeta los ID existentes y numera solo lo nuevo."""
        mapa=dict(con.execute(f'SELECT {columna},{id_columna} FROM {tabla}').fetchall())
        siguiente=max(mapa.values(),default=0);nuevos=[]
        for v in valores:
            if v not in mapa:
                siguiente+=1;mapa[v]=siguiente;nuevos.append(v)
        return mapa,nuevos

    movimientos=ok['Ventas']+ok['Compras']
    fechas=[date.fromisoformat(r['fecha_iso']) for r in movimientos+ok['Gastos']]
    dias=[(0,None,None,None,None,None)]
    d=min(fechas)
    while d<=max(fechas):
        dias.append((int(d.strftime('%Y%m%d')),d,d.year,d.month,d.day,(d.month-1)//3+1));d+=timedelta(days=1)
    insertar('dim_fecha',dias)

    productos=[r for hoja in CATNAMES for r in ok[hoja]]
    prov={r['Proveedor'].strip():r for r in ok['Proveedores']}
    id_prov,nuevos=claves('dim_proveedor','nombre','id_proveedor',prov)
    insertar('dim_proveedor',[(id_prov[n],n,prov[n].get('Línea que surte'),prov[n].get('Ubicación'),prov[n].get('Condición de pago')) for n in nuevos])
    id_pago,nuevos=claves('dim_pago','metodo_pago','id_pago',dict.fromkeys(r['Pago'] for r in movimientos))
    insertar('dim_pago',[(id_pago[n],n) for n in nuevos])
    por_sku={r['SKU']:r for r in productos}
    id_prod,nuevos=claves('dim_producto','sku','id_producto',por_sku)
    insertar('dim_producto',[(id_prod[k],k,por_sku[k]['categoria_hoja'],por_sku[k]['Tipo'],por_sku[k]['Marca'],por_sku[k]['Modelo / descripción'],por_sku[k].get('Color'),por_sku[k].get('Talla')) for k in nuevos])

    fecha=lambda r:int(r['fecha_iso'].replace('-',''))
    entero=lambda r,k:int(Decimal(r[k]))
    insertar('fact_inventario',[(0,id_prod[r['SKU']],id_prov[r['Proveedor'].strip()],money(Decimal(r['Costo'])),money(Decimal(r['Precio'])),
        entero(r,'Inicial'),entero(r,'Entradas'),entero(r,'Salidas'),entero(r,'Disponible'),money(Decimal(r['Valor inventario'])),entero(r,'Mínimo'),r.get('Situación')) for r in productos])
    ventas=[(r['_fila_excel']-1,r['Ticket'],fecha(r),id_prod[r['SKU']],id_pago[r['Pago']],entero(r,'Piezas'),r['Precio'],r['Descuento'],r['Cobrado'],r['Costo unit.'],r['Ganancia bruta'],r.get('Atendió')) for r in ok['Ventas']]
    compras=[(r['_fila_excel']-1,r['Folio'],fecha(r),id_prod[r['SKU']],id_prov[r['Proveedor']],id_pago[r['Pago']],entero(r,'Piezas'),r['Costo unit.'],r['Importe'],r.get('Recibió')) for r in ok['Compras']]
    insertar('fact_ventas',ventas);insertar('fact_compras',compras)
    # Un ID ya ocupado por otra operación no debe perderse en silencio.
    for tabla,clave,doc,filas in [('fact_ventas','id_venta','ticket',ventas),('fact_compras','id_compra','folio',compras)]:
        actual={i:(t,p) for i,t,p in con.execute(f'SELECT {clave},{doc},id_producto FROM {tabla}').fetchall()}
        conflictos+=[f'{tabla} id {f[0]} ({f[1]})' for f in filas if actual[f[0]]!=(f[1],f[3])]
    return resumen,conflictos

def main():
    if len(sys.argv)!=2: sys.exit(__doc__)
    import psycopg
    inputs,ok,rechazados=validar(Path(sys.argv[1]))
    SALIDA.mkdir(parents=True,exist_ok=True)
    with (SALIDA/'registros_rechazados.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=['fuente','fila_excel','identificador','motivo','datos_originales_json']);w.writeheader();w.writerows(rechazados)
    with psycopg.connect(url_base()) as con:   # todo o nada
        carga,conflictos=cargar(con,ok)
        # Conciliación: fuente, aceptados y lo que quedó en la base para esos ID.
        sumas={}
        for hoja,col,tabla,campo,clave in [('Ventas','Cobrado','fact_ventas','importe_cobrado','id_venta'),('Compras','Importe','fact_compras','importe_compra','id_compra')]:
            en_base=con.execute(f'SELECT SUM({campo}) FROM {tabla} WHERE {clave}=ANY(%s)',([r['_fila_excel']-1 for r in ok[hoja]],)).fetchone()[0]
            total=lambda filas:money(sum((Decimal(str(r[col])) for r in filas),Decimal(0)))
            sumas[hoja]={'fuente':total(inputs[hoja]),'aceptado':total(ok[hoja]),'en_base':str(en_base)}
        if conflictos: raise SystemExit('Carga cancelada, IDs en conflicto: '+'; '.join(conflictos[:10]))
    resumen={'ejecutado':datetime.now().isoformat(timespec='seconds'),
        'fuentes':{h:{'leidas':len(inputs[h]),'aceptadas':len(ok[h]),'rechazadas':len(inputs[h])-len(ok[h])} for h in SHEETS},
        'carga':carga,'conciliacion_MXN':sumas}
    (SALIDA/'resumen_carga.json').write_text(json.dumps(resumen,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(resumen,ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()