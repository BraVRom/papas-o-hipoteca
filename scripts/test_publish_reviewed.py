import datetime as dt,json,tempfile,unittest
from pathlib import Path
from discover_prices import scan
from test_discover_prices import example,TODAY
from publish_reviewed import publish
class Publisher(unittest.TestCase):
    def test_gate(self):
        today=dt.date.today().isoformat();r=example(date=today,product_product_quantity=500,product_product_quantity_unit='g',price_per=None)
        d=scan([r],dt.date.today());loc={'api_id':25,'island':'Gran Canaria','store':'HiperDino','name':'Test fixture','lat':28.13,'lon':-15.44};pair={'location_id':25,'product':'pasta','barcode':r['product_code'],'quantity':500,'unit':'g','reviewed':True,'valid_from':today}
        with tempfile.TemporaryDirectory() as td:
            a,b,c=[Path(td)/x for x in ('discovery.json','sources.json','feed.json')];a.write_text(json.dumps(d));b.write_text('{"locations":[],"pairs":[]}');self.assertEqual(publish(a,b,c),0);self.assertFalse(c.exists());b.write_text(json.dumps({'locations':[loc],'pairs':[pair]}));self.assertEqual(publish(a,b,c),1);self.assertEqual(json.loads(c.read_text())['records'][0]['cents'],130);before=c.read_bytes();d['observations'][0]['island']='Tenerife';a.write_text(json.dumps(d));self.assertEqual(publish(a,b,c),0);self.assertEqual(c.read_bytes(),before)
