import datetime as dt, unittest
from build_public import build
class TestPublic(unittest.TestCase):
    def test_comparisons(self):
        def row(i,brand,cp='35001',date='2026-12-09',price='1.20',per='UNIT'):
            return dict(id=i,date=date,island='Gran Canaria',location_id=i,brand=brand,postcode=cp,type='PRODUCT',barcode='12345678',price_eur=price,price_per=per,owner='not public')
        d={'report':{},'observations':[row(1,'A'),row(2,'B',price='1.40'),row(3,'C',cp='35002'),row(4,'D',date='2026-11-30'),row(5,'E',per='KILOGRAM')]}
        p=build(d,dt.date(2026,12,10));self.assertEqual(len(p['comparisons']),1);self.assertEqual(p['comparisons'][0]['difference_eur'],'0.20');self.assertEqual(len(p['comparisons'][0]['observations']),2);self.assertNotIn('owner',p['observations'][0])
    def test_empty(self):
        self.assertEqual(build({'report':{},'observations':[]},dt.date(2026,12,10))['comparisons'],[])
