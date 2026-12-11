import unittest
import tempfile
from pathlib import Path
from collect_hiperdino import normalize, capture, pack_snapshot, validate_public_snapshot

def item():
    return dict(sku="000000000003867754", product_id="39663", category_id="239",
                name="Fixture bebida 500 ml", code=None, price="2,09 €",
                special_price="1,25 €", numeric_price="1.25", measure_unit="UN",
                has_options=False, image_sku="000000000003867754", main_image="",
                promotion="Combina y ahorra", promotion_description="2 x 2,00 €")

class HiperDinoTest(unittest.TestCase):
    def test_discount_and_quantity(self):
        r=normalize({"products":[item()]},"239",["Bebidas"],"2026-12-11")[0]
        self.assertEqual(r["price_eur"],"1.25")
        self.assertEqual(r["previous_price_eur"],"2.09")
        self.assertEqual(r["reference_price_eur"],"2.500")
        self.assertIsNone(r["image_url"])
        self.assertEqual(r["promotion_description"],"2 x 2,00 €")

    def test_weight_not_assumed_to_be_unit(self):
        p=item()
        p["measure_unit"]="KG"
        r=normalize({"products":[p]},"239",["Bebidas"],"2026-12-11")[0]
        self.assertIsNone(r["selling_method"])
        self.assertIsNone(r["reference_price_eur"])

    def test_changed_price_contract(self):
        p=item()
        p["numeric_price"]="9.99"
        with self.assertRaises(ValueError):
            normalize({"products":[p]},"239",["Bebidas"],"2026-12-11")

    def test_capture_dedup(self):
        tree={"categories":[{"category_id":"239","name":"Bebidas","children":[]}]}
        result=capture(["239"],lambda key=None:tree if key is None else {"products":[item(),item()]},lambda _:None)
        self.assertEqual(result["report"]["unique_products"],1)
        self.assertFalse(result["complete_catalogue"])

    def test_final_report_and_resume(self):
        tree={"categories":[{"category_id":"239","name":"Bebidas","children":[]}]}
        calls=[]
        def fake(key=None):
            calls.append(key)
            return tree if key is None else {"products":[item(),item()]}
        with tempfile.TemporaryDirectory() as tmp:
            checkpoint=Path(tmp)/"checkpoint"
            first=capture(None,fake,lambda _:None,checkpoint=checkpoint)
            self.assertEqual(first["report"]["unique_products"],1)
            self.assertEqual(first["report"]["leaf_categories_observed"],1)
            self.assertTrue(first["report"]["all_intermediate_requested"])
            self.assertEqual(calls,[None,"239"])
            calls.clear()
            second=capture(None,fake,lambda _:None,checkpoint=checkpoint)
            self.assertEqual(calls,[None])
            self.assertEqual(first,second)

    def test_resume_after_second_category_error(self):
        tree={"categories":[{"category_id":"239","name":"Bebidas","children":[]},
                            {"category_id":"182","name":"Isotonicas","children":[]}]}
        def fake(key=None):
            if key is None:
                return tree
            if key=="182":
                raise ValueError("fixture error")
            return {"products":[item()]}
        with tempfile.TemporaryDirectory() as tmp:
            checkpoint=Path(tmp)/"checkpoint"
            with self.assertRaisesRegex(ValueError,"fixture error"):
                capture(None,fake,lambda _:None,checkpoint=checkpoint)
            self.assertTrue((checkpoint/"239.json").exists())
            self.assertFalse((checkpoint/"182.json").exists())
            calls=[]
            def resumed(key=None):
                calls.append(key)
                if key is None:
                    return tree
                p=item()
                p.update(sku="000000000003867755",category_id="182")
                return {"products":[p]}
            result=capture(None,resumed,lambda _:None,checkpoint=checkpoint)
            self.assertEqual(calls,[None,"182"])
            self.assertEqual(result["report"]["unique_products"],2)
            self.assertEqual(result["report"]["leaf_categories_observed"],2)

    def test_packed_snapshot(self):
        tree={"categories":[{"category_id":"239","name":"Bebidas","children":[]}]}
        result=capture(["239"],lambda key=None:tree if key is None else {"products":[item()]},lambda _:None)
        packed=pack_snapshot(result)
        self.assertEqual(packed["schema"],2)
        self.assertEqual(len(packed["records"][0]),20)
        self.assertEqual(dict(zip(packed["columns"],packed["records"][0]))["price_eur"],"1.25")
        self.assertEqual(packed["category_paths"]["239"],["Bebidas"])
        with self.assertRaises(ValueError):
            validate_public_snapshot(result)

    def test_published_full_catalogue(self):
        import json
        from decimal import Decimal
        p=Path(__file__).resolve().parents[1]/"data/hiperdino-catalog.json"
        if not p.exists():
            self.skipTest("No public HiperDino snapshot")
        data=json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(data["schema"],2)
        self.assertEqual(data["encoding"],"hiperdino-columns-v1")
        self.assertEqual(data["zone_id"],"c9504")
        self.assertEqual(data["postcode"],"35010")
        self.assertEqual(len(data["records"]),data["report"]["unique_products"])
        self.assertGreaterEqual(len(data["records"]),10000)
        self.assertEqual(len(data["records"]),len({r[0] for r in data["records"]}))
        for row in data["records"]:
            self.assertEqual(len(row),20)
            self.assertRegex(row[0],r"^[0-9]{18}$")
            self.assertIn(row[2],data["category_paths"])
            self.assertRegex(row[3],r"^[0-9]+$")
            self.assertGreater(Decimal(row[5]),0)
            self.assertEqual(Decimal(row[5]),Decimal(row[5]).quantize(Decimal("0.01")))
