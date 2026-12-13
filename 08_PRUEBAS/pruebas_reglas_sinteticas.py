"""Pruebas unitarias de 5 reglas elementales con datos ficticios inválidos.
NO se mezclan estas filas sintéticas con el dataset real ni con rechazados reales.
"""
import csv
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'07_CODIGO'))
from generar_entregables import required,num,date_iso,Reject

cases=[
 ('Campo obligatorio vacío',lambda:required({'SKU':''},'SKU')),
 ('Piezas negativas',lambda:num({'Piezas':'-2'},'Piezas',1,True)),
 ('Piezas no enteras',lambda:num({'Piezas':'1.5'},'Piezas',1,True)),
 ('Importe no numérico',lambda:num({'Importe':'xxx'},'Importe',0)),
 ('Fecha imposible',lambda:date_iso({'Fecha':'2026-02-30'})),
 ('Fecha fuera de rango',lambda:date_iso({'Fecha':'1995-01-01'}))
]
results=[]
for name,fn in cases:
    try:fn();got='FALLA: dato inválido aceptado'
    except Reject as e:got='OK: rechazado ('+str(e)+')'
    results.append({'caso_sintetico':name,'resultado':got})
p=Path(__file__).parent/'pruebas_sinteticas_resultados.csv'
with p.open('w',encoding='utf-8-sig',newline='') as f:
    wr=csv.DictWriter(f,fieldnames=list(results[0]));wr.writeheader();wr.writerows(results)
for x in results:print(x)
assert all(x['resultado'].startswith('OK') for x in results)
