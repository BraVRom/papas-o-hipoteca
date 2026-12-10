import datetime as dt,json,tempfile,unittest
from pathlib import Path
from update_prices import run,convert,normalized
class Collector(unittest.TestCase):
    def test_normalization(self): self.assertEqual(normalized(100,500,450),111)
    def test_fixture(self):
        day=dt.date.today().isoformat();loc={'api_id':42,'island':'Gran Canaria','store':'Lidl','name':'TEST fixture','lat':28.1,'lon':-15.4};pair={'location_id':42,'product':'pasta','barcode':'1234567890123','quantity':500,'unit':'g','reviewed':True,'valid_from':day};row={'id':1,'type':'PRODUCT','location_id':42,'product_code':pair['barcode'],'price_per':'UNIT','price':1.20,'currency':'EUR','date':day}
        self.assertIsNone(convert({**row,'location_id':99},pair,loc));self.assertIsNone(convert({**row,'currency':'USD'},pair,loc));self.assertIsNone(convert({**row,'price_is_discounted':True,'discount_type':'QUANTITY'},pair,loc))
        with tempfile.TemporaryDirectory() as d:
            c=Path(d)/'sources.json';o=Path(d)/'feed.json';c.write_text(json.dumps({'locations':[loc],'pairs':[pair]}))
            fetch=lambda q:{'items':[row],'pages':1};run(c,o,fetch,lambda _:None);run(c,o,fetch,lambda _:None);result=json.loads(o.read_text());self.assertEqual(len(result['records']),1);self.assertEqual(result['records'][0]['cents'],120);self.assertEqual(result['locations'][0]['id'],'off-42')
            before=o.read_bytes();self.assertRaises(SystemExit,run,c,o,lambda q:{'items':[],'pages':1},lambda _:None);self.assertEqual(before,o.read_bytes())
if __name__=='__main__':unittest.main()
