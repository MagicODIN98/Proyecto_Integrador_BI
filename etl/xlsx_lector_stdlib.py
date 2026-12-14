"""Extrae hojas tabulares del XLSX original usando sólo la biblioteca estándar.
Conserva valores de celdas (incluidos resultados almacenados de fórmulas), no formatos.
Esta extracción está diseñada para las hojas y encabezados del libro Top Sport.
"""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import posixpath
import re

NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
RNS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKG = 'http://schemas.openxmlformats.org/package/2006/relationships'

def _colnum(cellref):
    s = re.match(r'[A-Z]+',cellref).group()
    num=0
    for c in s:
        num=num*26+ord(c)-64
    return num-1

def read_sheets(xlsx_path, wanted=None):
    with ZipFile(xlsx_path) as z:
        shared=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            root=ET.fromstring(z.read('xl/sharedStrings.xml'))
            for si in root.findall(f'{{{NS}}}si'):
                shared.append(''.join(t.text or '' for t in si.iter(f'{{{NS}}}t')))
        book=ET.fromstring(z.read('xl/workbook.xml'))
        relroot=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        rels={r.attrib['Id']:r.attrib['Target'] for r in relroot.findall(f'{{{PKG}}}Relationship')}
        output={}
        for sh in book.find(f'{{{NS}}}sheets'):
            name=sh.attrib['name']
            if wanted is not None and name not in wanted:
                continue
            relid=sh.attrib[f'{{{RNS}}}id']
            target=rels[relid]
            filename=target.lstrip('/') if target.startswith('/') else posixpath.normpath('xl/'+target)
            xml=ET.fromstring(z.read(filename))
            sheetdata=xml.find(f'{{{NS}}}sheetData')
            allrows=[]
            for row in sheetdata.findall(f'{{{NS}}}row'):
                data={}
                for c in row.findall(f'{{{NS}}}c'):
                    index=_colnum(c.attrib['r']); typ=c.attrib.get('t','')
                    v=c.find(f'{{{NS}}}v')
                    if typ=='inlineStr':
                        isnode=c.find(f'{{{NS}}}is')
                        value=''.join(x.text or '' for x in isnode.iter(f'{{{NS}}}t')) if isnode is not None else ''
                    elif v is None:
                        value=''
                    elif typ=='s': value=shared[int(v.text)]
                    elif typ=='b': value='1' if v.text=='1' else '0'
                    else: value=v.text or ''
                    data[index]=value
                if data:
                    width=max(data)+1
                    allrows.append((int(row.attrib['r']),[data.get(i,'') for i in range(width)]))
            if not allrows: continue
            headers=[str(x).strip() for x in allrows[0][1]]
            records=[]
            for number,rowvalues in allrows[1:]:
                if not any(str(x).strip() for x in rowvalues): continue
                rec={name: rowvalues[i] if i < len(rowvalues) else '' for i,name in enumerate(headers) if name}
                rec['_fila_excel']=number
                records.append(rec)
            output[name]=records
        return output

if __name__=='__main__':
    import sys
    sheets=read_sheets(sys.argv[1])
    for name,rows in sheets.items(): print(name,len(rows))
