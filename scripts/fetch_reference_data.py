#!/usr/bin/env python3
"""Download licensed reference statistics. These are aggregate datasets, not store observations."""
import argparse, csv, datetime as dt, hashlib, io, json, os, tempfile, urllib.request
from decimal import Decimal, InvalidOperation
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCES={
 'tutandem-cesta':('https://tutandem.es/datos/cesta-diaria.csv','CC BY 4.0','https://tutandem.es/datos'),
 'istac-ppa':('https://datos.canarias.es/api/estadisticas/statistical-resources/v1.0/datasets/ISTAC/C00011B_000001/~latest.jsonstat','Aviso legal ISTAC','https://datos.canarias.es/catalogos/estadisticas/dataset/urn-siemac-org-siemac-metamac-infomodel-statisticalresources-dataset-istac-c00011b_000001')}
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'PapasOHipoteca/0.3 (open data)','Accept':'*/*'}),timeout=45) as f:
        raw=f.read(20*1024*1024+1)
    if len(raw)>20*1024*1024:raise ValueError('File too large')
    return raw

def parse_cesta(raw,today):
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))); expected={'fecha','producto','nombre','grupo','unidad','cadena','precio_por_unidad_eur'}
    if not expected.issubset(reader.fieldnames or []):raise ValueError('CSV schema changed')
    records={}
    for r in reader:
        date=dt.date.fromisoformat(r['fecha']); price=Decimal(r['precio_por_unidad_eur'])
        if date>today or not price.is_finite() or not 0<price<=10000 or not all(r[k].strip() for k in expected):raise ValueError('Invalid reference record')
        key=(r['fecha'],r['producto'],r['cadena']);value={k:r[k] for k in sorted(expected)}
        if key in records and records[key]!=value:raise ValueError('Conflicting aggregate values')
        records[key]=value
    if not records:raise ValueError('No aggregate records')
    return {'records':list(records.values()),'latest_observation':max(k[0] for k in records),'territorial_scope':'unknown within each chain; not island data','metric':'median unit price','eligible_for_store_ranking':False}

def parse_ppa(raw):
    data=json.loads(raw); cube=data.get('dataset',data)
    if isinstance(cube,dict) and cube.get('class')=='dataset' and all(k in cube for k in ('id','size','dimension','value')) and cube['value']:
        return {'cube':cube,'eligible_for_store_ranking':False,'metric':'annual relative price index','territorial_scope':'Canarias vs rest of Spain'}
    raise ValueError('Unexpected JSON-stat response')

def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
        json.dump(data,f,ensure_ascii=False,indent=2);name=f.name
    os.replace(name,path)

def run(out,fetcher=fetch):
    statuses={};today=dt.datetime.now(dt.timezone.utc).date()
    for key,(url,license,attribution) in SOURCES.items():
        try:
            raw=fetcher(url);payload=parse_cesta(raw,today) if key=='tutandem-cesta' else parse_ppa(raw)
            result={'source':url,'license':license,'attribution':attribution,'sha256':hashlib.sha256(raw).hexdigest(),'retrieved_at':dt.datetime.now(dt.timezone.utc).isoformat(),**payload}
            write(out/(key+'.json'),result);statuses[key]={'status':'ok','latest_observation':result.get('latest_observation')}
        except Exception as e:statuses[key]={'status':'failed','error':str(e)[:300]}
    write(out/'status.json',statuses);print(json.dumps(statuses,ensure_ascii=False));return all(x['status']=='ok' for x in statuses.values())
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=ROOT/'data/reference');args=parser.parse_args();raise SystemExit(0 if run(args.out) else 1)
