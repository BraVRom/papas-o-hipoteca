#!/usr/bin/env python3
"""Publish reviewed product/location pairs from the discovered snapshot, preserving historical records."""
import argparse, datetime as dt, json
from pathlib import Path
from discover_prices import atomic
from update_prices import validate_config, convert, key
ROOT=Path(__file__).resolve().parents[1]

def publish(discovery, config, out):
    cfg=json.loads(config.read_text()); locations=validate_config(cfg)
    if not cfg['pairs']:
        print('Sin correspondencias revisadas: se conserva el feed; consultar el artefacto de descubrimiento.');return 0
    data=json.loads(discovery.read_text()); pairs={(p['location_id'],p['barcode']):p for p in cfg['pairs']}
    old=json.loads(out.read_text()) if out.exists() else {'records':[],'locations':[]}
    records={key(r):r for r in old['records']}; added=0
    for r in data['observations']:
        p=pairs.get((r['location_id'],r['barcode']))
        if not p or r['type']!='PRODUCT' or not r.get('proof_id'):continue
        loc=locations[p['location_id']]
        if r['island']!=loc['island'] or abs(r['lat']-loc['lat'])>.002 or abs(r['lon']-loc['lon'])>.002:continue
        row={'id':r['id'],'type':r['type'],'location_id':r['location_id'],'product_code':r['barcode'],'price_per':r['price_per'],'currency':'EUR','date':r['date'],'price':r['price_eur'],'price_is_discounted':r['discounted'],'price_without_discount':r['regular_price_eur'],'discount_type':r['discount_type'],'product':{'product_quantity':r['quantity_metadata'],'product_quantity_unit':r['unit_metadata']}}
        x=convert(row,p,loc)
        if not x:continue
        k=key(x);previous=records.get(k)
        if previous is None or int(x['source'].rsplit('/',1)[1])>=int(previous['source'].rsplit('/',1)[1]):records[k]=x
        added+=1
    if not added:
        print('No hay observaciones utilizables para los pares aprobados; feed anterior intacto.');return 0
    locs={l['id']:l for l in old['locations']}
    locs.update({'off-'+str(l['api_id']):dict(id='off-'+str(l['api_id']),island=l['island'],store=l['store'],name=l['name'],lat=l['lat'],lon=l['lon']) for l in locations.values()})
    result={'schema':1,'generated_at':dt.datetime.now(dt.timezone.utc).isoformat(),'attribution':'Open Prices / Open Food Facts · ODbL; reviewed mappings by operator','records':sorted(records.values(),key=lambda x:(x['date'],str(key(x)))),'locations':list(locs.values())}
    atomic(out,result);print(f'{added} observaciones aprobadas; {len(records)} en histórico.');return added
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--discovery',type=Path,default=ROOT/'data/open-prices-discovery.json');p.add_argument('--config',type=Path,default=ROOT/'data/sources.json');p.add_argument('--out',type=Path,default=ROOT/'data/feed.json');a=p.parse_args();publish(a.discovery,a.config,a.out)
