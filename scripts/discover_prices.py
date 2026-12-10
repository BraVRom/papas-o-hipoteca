#!/usr/bin/env python3
"""Discover geographically scoped Open Prices observations; never auto-approve product equivalence."""
import argparse, datetime as dt, json, os, re, tempfile, urllib.request
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
URL = 'https://huggingface.co/datasets/openfoodfacts/open-prices/resolve/main/prices.parquet?download=true'
COLS = ['id','type','product_code','product_name','category_tag','price','price_per','currency','date','proof_id','duplicate_of','location_id','location_osm_name','location_osm_brand','location_osm_address_postcode','location_osm_address_country_code','location_osm_lat','location_osm_lon','product_product_name','product_product_quantity','product_product_quantity_unit','product_quantity','price_is_discounted','price_without_discount','discount_type']
# Postal prefixes refer to islands, not provinces. A geographic bounding box is a second check.
BOUNDS = {'Gran Canaria':(27.70,28.22,-15.86,-15.35),'Tenerife':(27.97,28.61,-16.93,-16.10),'Lanzarote':(28.82,29.24,-13.91,-13.40),'Fuerteventura':(28.01,28.77,-14.53,-13.78),'La Palma':(28.43,28.87,-18.04,-17.71),'La Gomera':(27.99,28.23,-17.37,-17.07),'El Hierro':(27.62,27.88,-18.19,-17.85),'La Graciosa':(29.20,29.33,-13.57,-13.43)}
def island(postcode, lat, lon):
    p=str(postcode or '')
    if not re.fullmatch(r'\d{5}',p):return None
    if p=='35540': name='La Graciosa'
    else:
        prefix=int(p[:3]); name=('Gran Canaria' if 350<=prefix<=354 else 'Tenerife' if 380<=prefix<=386 else {355:'Lanzarote',356:'Fuerteventura',387:'La Palma',388:'La Gomera',389:'El Hierro'}.get(prefix))
    if not name or lat is None or lon is None:return None
    a,b,c,d=BOUNDS[name]
    return name if a<=lat<=b and c<=lon<=d else None

def clean(row, today):
    if row.get('location_osm_address_country_code','').upper()!='ES' or row.get('currency')!='EUR' or row.get('duplicate_of') is not None:return None
    area=island(row.get('location_osm_address_postcode'),row.get('location_osm_lat'),row.get('location_osm_lon'))
    if not area or not row.get('proof_id') or not row.get('location_id'):return None
    try:
        date=dt.date.fromisoformat(str(row['date'])); price=Decimal(str(row['price']))
        if date>today or not price.is_finite() or not 0<price<=10000:return None
    except (ValueError,TypeError,InvalidOperation):return None
    code=str(row.get('product_code') or '')
    if row.get('type')=='PRODUCT' and not re.fullmatch(r'\d{8,14}',code):return None
    if row.get('type') not in ('PRODUCT','CATEGORY'):return None
    return {'id':int(row['id']),'date':date.isoformat(),'island':area,'location_id':int(row['location_id']),'store_name':row.get('location_osm_name'),'brand':row.get('location_osm_brand'),'postcode':row['location_osm_address_postcode'],'lat':row['location_osm_lat'],'lon':row['location_osm_lon'],'type':row['type'],'barcode':code or None,'name':row.get('product_product_name') or row.get('product_name'),'category':row.get('category_tag'),'price_eur':str(price),'price_per':row.get('price_per'),'quantity_metadata':row.get('product_product_quantity'),'unit_metadata':row.get('product_product_quantity_unit'),'quantity_text':row.get('product_quantity'),'discounted':row.get('price_is_discounted'),'regular_price_eur':str(row['price_without_discount']) if row.get('price_without_discount') is not None else None,'discount_type':row.get('discount_type'),'proof_id':int(row['proof_id']),'source':f"https://prices.openfoodfacts.org/api/v1/prices/{int(row['id'])}", 'status':'requires_review'}

def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
        json.dump(data,f,ensure_ascii=False,indent=2); name=f.name
    os.replace(name,path)

def scan(rows,today):
    observed={}; total=0
    for row in rows:
        total+=1
        try:r=clean(row,today)
        except (ValueError,TypeError,KeyError,AttributeError):continue
        if r:observed[r['id']]=r
    records=sorted(observed.values(),key=lambda x:(x['date'],x['id']),reverse=True)
    locations={}; pairs={}
    for r in records:
        loc=r['location_id']; l=locations.setdefault(loc,{'location_id':loc,'island':r['island'],'name':r['store_name'],'brand':r['brand'],'postcode':r['postcode'],'lat':r['lat'],'lon':r['lon'],'latest':r['date'],'observations':0,'recent_7d':0})
        l['observations']+=1;l['recent_7d']+=int((today-dt.date.fromisoformat(r['date'])).days<=7)
        if r['barcode']:
            p=pairs.setdefault((loc,r['barcode']),{'location_id':loc,'barcode':r['barcode'],'name':r['name'],'quantity_metadata':r['quantity_metadata'],'unit_metadata':r['unit_metadata'],'latest':r['date'],'observations':0,'example_source':r['source'],'reviewed':False})
            p['observations']+=1
    report={'source':URL,'license':'ODbL','scanned_rows':total,'canary_observations':len(records),'recent_7d':sum(l['recent_7d'] for l in locations.values()),'locations':len(locations),'product_location_pairs':len(pairs),'island_counts':dict(Counter(r['island'] for r in records)),'as_of':today.isoformat(),'publishable_comparison_records':0}
    return {'report':report,'locations':list(locations.values()),'pairs':list(pairs.values()),'observations':records}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--parquet',type=Path);ap.add_argument('--out',type=Path,default=ROOT/'data/open-prices-discovery.json');args=ap.parse_args()
    import pyarrow.parquet as pq
    with tempfile.TemporaryDirectory() as td:
        path=args.parquet or Path(td)/'prices.parquet'
        if not args.parquet:
            req=urllib.request.Request(URL,headers={'User-Agent':'PapasOHipoteca/0.3 (open data discovery)'})
            with urllib.request.urlopen(req,timeout=120) as src,path.open('wb') as dst:
                count=0
                while chunk:=src.read(1024*1024):
                    count+=len(chunk)
                    if count>500*1024*1024:raise ValueError('Snapshot exceeds 500 MiB')
                    dst.write(chunk)
        pf=pq.ParquetFile(path)
        missing=set(COLS)-set(pf.schema_arrow.names)
        if missing:raise ValueError(f'Schema changed: {missing}')
        def rows():
            for batch in pf.iter_batches(batch_size=8192,columns=COLS):yield from batch.to_pylist()
        report=scan(rows(),dt.datetime.now(dt.timezone.utc).date())
        if report['report']['scanned_rows']==0:raise ValueError('Empty snapshot')
        atomic(args.out,report);print(json.dumps(report['report'],ensure_ascii=False,indent=2))
if __name__=='__main__':main()
