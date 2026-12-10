import datetime as dt, unittest
from discover_prices import island,scan,clean
TODAY=dt.date(2026,12,10)
def example(**kwargs):
    return dict({'id':123,'type':'PRODUCT','product_code':'1234567890123','price':'1.30','currency':'EUR','date':'2026-12-09','proof_id':10,'duplicate_of':None,'location_id':25,'location_osm_address_country_code':'ES','location_osm_address_postcode':'35010','location_osm_lat':28.13,'location_osm_lon':-15.44,'location_osm_name':'Fixture store'},**kwargs)
class TestDiscovery(unittest.TestCase):
    def test_islands(self):
        self.assertEqual(island('35010',28.13,-15.44),'Gran Canaria');self.assertEqual(island('35540',29.23,-13.50),'La Graciosa');self.assertIsNone(island('35010',28.46,-16.25));self.assertIsNone(island('28001',40,-3))
    def test_reject(self):
        for kw in [{'proof_id':None},{'duplicate_of':1},{'date':'2026-12-11'},{'price':'NaN'},{'currency':'USD'},{'location_osm_address_country_code':'FR'},{'product_code':'bad'}]:self.assertIsNone(clean(example(**kw),TODAY))
    def test_review(self):
        x=scan([example(),example(),example(id=124,date='2025-01-01')],TODAY)
        self.assertEqual(x['report']['canary_observations'],2);self.assertEqual(x['report']['recent_7d'],1);self.assertEqual(x['report']['publishable_comparison_records'],0);self.assertFalse(x['pairs'][0]['reviewed']);self.assertEqual(x['locations'][0]['observations'],2)
if __name__=='__main__':unittest.main()
