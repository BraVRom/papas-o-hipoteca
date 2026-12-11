import unittest
from collect_mercadona import collect, category_ids, bounded_request, request

def item(sku="123", price="1.25"):
    return {"id":sku,"published":True,"display_name":"Fixture only","share_url":"https://tienda.mercadona.es/product/"+sku+"/fixture",
            "price_instructions":{"unit_price":price,"unit_size":1,"reference_price":price,"reference_format":"L","size_format":"l","approx_size":False,"selling_method":0}}

def fixture(path, body=None):
    if path.startswith("postal-codes/"):
        return {}, {"x-customer-pc":"35001","x-customer-wh":"4701"}
    if path.startswith("categories/?"):
        return {"results":[{"categories":[{"id":72,"published":True},{"id":77,"published":True},{"id":77,"published":True}]}],"next":None}, {}
    ident=int(path.split("/")[1])
    return {"id":ident,"name":"Fixture category","categories":[{"name":"Fixture subcategory","products":[item(),item(str(ident))]}]}, {}

class CollectorTest(unittest.TestCase):
    def test_all_categories_and_dedup(self):
        r=collect(fixture,lambda _:None)
        self.assertEqual(r["report"]["categories_fetched"],2)
        self.assertEqual(len(r["observations"]),3)
        self.assertFalse(r["publication_authorized"])
    def test_geography(self):
        def wrong(path, body=None):
            return {}, {"x-customer-pc":"35001","x-customer-wh":"other"}
        with self.assertRaises(ValueError):
            collect(wrong,lambda _:None)
    def test_incomplete(self):
        with self.assertRaises(ValueError):
            category_ids({"results":[],"next":"other page"})
    def test_conflicting_prices(self):
        def conflict(path,body=None):
            data,headers=fixture(path,body)
            if path.startswith("categories/77/"):
                data["categories"][0]["products"][0]=item(price="1.50")
            return data,headers
        with self.assertRaises(RuntimeError):
            collect(conflict,lambda _:None)

    def test_decimal_variant_sku(self):
        def variant(path, body=None):
            data, headers = fixture(path, body)
            if path.startswith("categories/72/"):
                data["categories"][0]["products"].extend([item("81649.1"), item("81649.2")])
            return data, headers
        result = collect(variant, lambda _: None)
        self.assertIn("81649.1", {r["sku"] for r in result["observations"]})
        self.assertIn("81649.2", {r["sku"] for r in result["observations"]})
        self.assertEqual(len(result["report"]["rejected_rows"]), 0)

    def test_request_budget(self):
        calls = []
        def dummy(path, body=None):
            calls.append(path)
            return {}, {}
        run = bounded_request(dummy, limit=2)
        run("one")
        run("two")
        with self.assertRaisesRegex(ValueError, "budget"):
            run("three")
        self.assertEqual(calls, ["one", "two"])

    def test_disallowed_routes_rejected_before_network(self):
        for path, body in [
            ("users/me/", None),
            ("categories/?wh=1234", None),
            ("../admin/", None),
            ("postal-codes/actions/change-pc/", {"new_postal_code":"28001"}),
            ("categories/?wh=4701", {"anything": True}),
        ]:
            with self.subTest(path=path, body=body):
                with self.assertRaises(ValueError):
                    request(path, body)
