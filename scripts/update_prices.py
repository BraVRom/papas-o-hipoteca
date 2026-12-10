#!/usr/bin/env python3
"""Collect explicitly reviewed Open Prices product/location pairs, no inferred matches."""
import argparse, datetime as dt, json, os, time, urllib.parse, urllib.request
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
API='https://prices.openfoodfacts.org/api/v1/prices'
FORMATS=dict(zip('papas platano tomate cebolla manzana zanahoria pollo huevos atun lentejas arroz pasta gofio aceite pan sal leche yogur queso cafe agua papel detergente fregaplatos'.split(),[(1000,'g')]*7+[(12,'ud'),(240,'g'),(1000,'g'),(1000,'g'),(500,'g'),(1000,'g'),(1000,'ml'),(500,'g'),(1000,'g'),(1000,'ml'),(500,'g'),(250,'g'),(250,'g'),(5000,'ml'),(12,'ud'),(30,'lavados'),(750,'ml')]))
AREAS={'Gran Canaria','Tenerife','Lanzarote','Fuerteventura','La Palma','La Gomera','El Hierro','La Graciosa','Península (referencia)'}
STORES={'HiperDino','Mercadona','Lidl','Alcampo','Carrefour','Aldi'}
def cents(x):
    n=int((Decimal(str(x))*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
    if not 0<n<=1000000: raise ValueError('precio fuera de rango')
    return n
def normalized(pack,reference,quantity):return int((Decimal(pack)*Decimal(reference)/Decimal(str(quantity))).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
def fetch(query):
    url=API+'?'+urllib.parse.urlencode(query)
    req=urllib.request.Request(url,headers={'User-Agent':'PapasOHipoteca/0.2 (open data pilot)','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=30) as f:return json.load(f)
def validate_config(cfg):
    locations={}; scopes=set(); pairs=set()
    for loc in cfg['locations']:
        assert type(loc['api_id']) is int and loc['api_id']>0 and loc['island'] in AREAS and loc['store'] in STORES and loc['name'].strip()
        assert -90<=loc['lat']<=90 and -180<=loc['lon']<=180
        scope=(loc['island'],loc['store']);assert scope not in scopes,'Una sola sucursal por cadena y territorio';scopes.add(scope)
        assert loc['api_id'] not in locations;locations[loc['api_id']]=loc
    for pair in cfg['pairs']:
        assert pair['location_id'] in locations and pair['product'] in FORMATS and pair['barcode'].isdigit() and pair['reviewed'] is True
        assert pair['quantity']>0 and pair['unit']==FORMATS[pair['product']][1]
        key=(pair['location_id'],pair['product']);assert key not in pairs,'Un producto comparable por sucursal';pairs.add(key)
    return locations
def convert(row,pair,loc):
    if row.get('location_id')!=loc['api_id'] or row.get('product_code')!=pair['barcode'] or row.get('currency')!='EUR' or row.get('price_per') not in ('UNIT',None) or row.get('duplicate_of') or row.get('type')!='PRODUCT':return None
    date=dt.date.fromisoformat(row['date']);
    if date>dt.date.today():return None
    # Metadata from explicit human review, never guess historical formats. Reject contradictions in grams/ml if provided.
    product=row.get('product') or {}; q=product.get('product_quantity'); u=product.get('product_quantity_unit')
    if q and u==pair['unit'] and q!=pair['quantity']:return None
    # Date bound protects against assuming an old package was identical to today's reviewed package.
    if date<dt.date.fromisoformat(pair['valid_from']):return None
    if row.get('price_is_discounted') and row.get('discount_type') not in (None,'','PRICE'):return None
    pack=cents(row['price']); ref=FORMATS[pair['product']][0]; normal=normalized(pack,ref,pair['quantity'])
    return dict(island=loc['island'],store=loc['store'],id=pair['product'],cents=normal,date=date.isoformat(),source=f"Open Prices · https://prices.openfoodfacts.org/api/v1/prices/{int(row['id'])}",sku=pair.get('family_id') or pair['barcode'],quantity=pair['quantity'],unit=pair['unit'],packCents=pack,regularCents=cents(row['price_without_discount']) if row.get('price_without_discount') else None,offer=bool(row.get('price_is_discounted')),location='off-'+str(loc['api_id']))
def key(r):return tuple(r.get(x) for x in ('island','store','id','location','sku','date'))
def run(config,out,fetcher=fetch,sleep=time.sleep):
    cfg=json.loads(config.read_text()); locations=validate_config(cfg)
    if not cfg['pairs']:raise SystemExit('Sin pares de producto/ubicación revisados: no se publica ningún precio.')
    old=json.loads(out.read_text()) if out.exists() else {'records':[],'locations':[]}; records={key(r):r for r in old['records']}; added=0
    for pair in cfg['pairs']:
        loc=locations[pair['location_id']];page=1;seen=0
        while True:
            data=fetcher({'location_id':loc['api_id'],'product_code':pair['barcode'],'currency':'EUR','date__gte':max(pair['valid_from'],(dt.date.today()-dt.timedelta(days=90)).isoformat()),'page':page,'size':100})
            if not isinstance(data.get('items'),list):raise ValueError('Respuesta inesperada de Open Prices')
            for item in data['items']:
                r=convert(item,pair,loc)
                if r:
                    k=key(r);existing=records.get(k)
                    # No inventar el mínimo si hay conflicto: conservar la última observación según id de origen.
                    if not existing or int(r['source'].rsplit('/',1)[1])>=int(existing['source'].rsplit('/',1)[1]):records[k]=r
                    added+=1
            seen+=len(data['items']);sleep(1.0)
            if page>=int(data.get('pages',1)):break
            if page>=20:raise ValueError('Límite de paginación; revisar filtro')
            page+=1
    if not added:raise SystemExit('No hay observaciones utilizables; se conserva el feed anterior.')
    locs={l['id']:l for l in old.get('locations',[])};locs.update({'off-'+str(l['api_id']):dict(id='off-'+str(l['api_id']),island=l['island'],store=l['store'],name=l['name'],lat=l['lat'],lon=l['lon']) for l in locations.values()})
    result={'schema':1,'generated_at':dt.datetime.now(dt.timezone.utc).isoformat(),'attribution':'Open Prices / Open Food Facts · ODbL; reviewed mappings by operator','records':sorted(records.values(),key=lambda r:(r['date'],str(key(r)))),'locations':list(locs.values())}
    out.parent.mkdir(parents=True,exist_ok=True);tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')));os.replace(tmp,out);print(f'{added} observaciones recibidas; {len(records)} en histórico.')
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--config',type=Path,default=ROOT/'data/sources.json');parser.add_argument('--out',type=Path,default=ROOT/'data/feed.json');args=parser.parse_args();run(args.config,args.out)
