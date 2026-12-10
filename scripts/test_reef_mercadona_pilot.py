import datetime as dt
import unittest
from reef_mercadona_pilot import pilot, validate_search, CP, QUERIES

def fixture(warehouse="4701", postcode=CP):
    return {"ok":True,"data":{"area":{"warehouse":warehouse,"postal_code":postcode},"results":[{"product_id":"fixture"}]},"meta":{"fetched_at":dt.datetime.now(dt.timezone.utc).isoformat()}}

class ReefPilotTest(unittest.TestCase):
    def test_pilot_count_and_scope(self):
        calls=[]
        def call(action, params, key):
            calls.append((action,params))
            if action=="warehouse/lookup":
                return {"data":{"delivers":True,"area":{"warehouse":"4701","postal_code":CP}}}
            return fixture()
        result=pilot("fixture",call)
        self.assertEqual(len(calls),11)
        self.assertTrue(all(p["postal_code"]==CP for _,p in calls))
        self.assertEqual(result["unique_product_ids"],1)
        self.assertFalse(result["published"])
    def test_wrong_area(self):
        for wh,cp in [("vlc1",CP),("4701","28001"),("4701",None)]:
            with self.subTest(wh=wh,cp=cp), self.assertRaises(ValueError):
                validate_search(fixture(wh,cp),"4701")
    def test_stale(self):
        obj=fixture()
        obj["meta"]["fetched_at"]="2020-01-01T00:00:00Z"
        with self.assertRaises(ValueError):
            validate_search(obj,"4701")
    def test_missing_results(self):
        obj=fixture()
        del obj["data"]["results"]
        with self.assertRaises(ValueError):
            validate_search(obj,"4701")
