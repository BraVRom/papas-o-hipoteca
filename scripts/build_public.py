"""Publish observed prices separately from reviewed basket equivalents."""
import datetime as dt, json, os, re
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from discover_prices import atomic
ROOT=Path(__file__).resolve().parents[1]

def build(data, today):
    rows=[]; latest={}
    for r in data['observations']:
        d=dt.date.fromisoformat(r['date'])
        if d>today: continue
        row={k:r.get(k) for k in ('id','date','island','location_id','store_name','brand','postcode','type','barcode','name','category','price_eur','price_per','quantity_metadata','unit_metadata','discounted','source')}
        rows.append(row)
        if r['type']!='PRODUCT' or not re.fullmatch(r'\d{8,14}',r.get('barcode') or '') or not r.get('brand') or (today-d).days>7 or r.get('price_per') not in ('UNIT','unit',None): continue
        key=(r['island'],r['postcode'],r['barcode'],r['location_id'])
        if key not in latest or (r['date'],r['id'])>(latest[key]['date'],latest[key]['id']): latest[key]=row
    groups=defaultdict(list)
    for r in latest.values(): groups[(r['island'],r['postcode'],r['barcode'])].append(r)
    comparisons=[]
    for (island,cp,barcode),rs in groups.items():
        if len({r['brand'].strip().casefold() for r in rs})<2:continue
        rs.sort(key=lambda r:Decimal(r['price_eur']))
        comparisons.append({'island':island,'postcode':cp,'barcode':barcode,'name':rs[0]['name'],'observations':rs,'difference_eur':str(Decimal(rs[-1]['price_eur'])-Decimal(rs[0]['price_eur']))})
    comparisons.sort(key=lambda r:Decimal(r['difference_eur']),reverse=True)
    return {'attribution':'Open Prices / Open Food Facts (ODbL)','as_of':today.isoformat(),'report':data['report'],'observations':rows,'comparisons':comparisons}

if __name__=='__main__':
    today=dt.datetime.now(dt.timezone.utc).date(); source=ROOT/'data/open-prices-discovery.json'; out=ROOT/'data/public-observations.json'
    status={'attempted_at':dt.datetime.now(dt.timezone.utc).isoformat(),'discovery':os.getenv('DISCOVERY_OUTCOME','unknown'),'reviewed_feed':os.getenv('PUBLISH_OUTCOME','unknown'),'references':os.getenv('REFERENCE_OUTCOME','unknown'),'last_successful_snapshot':None}
    if source.exists() and status['discovery']=='success':
        payload=build(json.loads(source.read_text()),today);atomic(out,payload)
    if out.exists():
        prior=json.loads(out.read_text());status['last_successful_snapshot']=prior['as_of'];status['coverage']=prior['report']
    atomic(ROOT/'data/status.json',status)
