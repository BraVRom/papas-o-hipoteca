"""Offline checks for the production catalogue and simplified homepage."""
import datetime as dt
import json
from decimal import Decimal
from pathlib import Path
import re
import shutil
import subprocess
import unittest
import tempfile
from stage_public import stage
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]

class CatalogueWebTest(unittest.TestCase):
    def test_published_sample(self):
        data = json.loads((ROOT / "data/mercadona-catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(data["schema"], 1)
        self.assertEqual((data["postcode"], data["warehouse"]), ("35001", "4701"))
        rows = data["observations"]
        self.assertGreaterEqual(len(rows), 100)
        self.assertEqual(len(rows), len({r["sku"] for r in rows}))
        for r in rows:
            self.assertEqual(r["retailer"],"mercadona")
            self.assertEqual({"35001":"4701","35010":"3544"}.get(r["postcode"]),r["zone_id"])
            self.assertTrue(r["category"])
            self.assertGreater(Decimal(r["price_eur"]), 0)
            self.assertEqual(Decimal(r["price_eur"]),Decimal(r["price_eur"]).quantize(Decimal("0.01")))
            self.assertLessEqual(dt.date.fromisoformat(r["date"]),dt.date.today())
            url=urlparse(r["source_url"])
            self.assertEqual((url.scheme,url.netloc),("https","tienda.mercadona.es"))
            if r.get("image_url"):
                url=urlparse(r["image_url"])
                self.assertEqual((url.scheme,url.netloc),("https","prod-mercadona.imgix.net"))
    def test_home_and_advanced(self):
        html=(ROOT/"index.html").read_text(encoding="utf-8")
        self.assertNotIn('type="file"',html)
        self.assertIn('data-store="mercadona"',html)
        self.assertIn('data-store="hiperdino"',html)
        self.assertIn("python scripts/stage_public.py",(ROOT/".github/workflows/pages.yml").read_text())
        with tempfile.TemporaryDirectory() as work:
            site, persist = Path(work)/"site", Path(work)/"persist"
            stage(ROOT, site, persist)
            self.assertEqual((site/"advanced.html").read_bytes(),(ROOT/"advanced.html").read_bytes())
            self.assertEqual((site/"data/mercadona-catalog.json").read_bytes(),(ROOT/"data/mercadona-catalog.json").read_bytes())
            self.assertEqual((persist/"mercadona-catalog.json").read_bytes(),(ROOT/"data/mercadona-catalog.json").read_bytes())
    @unittest.skipUnless(shutil.which("node"),"Node is optional outside CI")
    def test_javascript_syntax(self):
        for name in ("index.html","advanced.html"):
            html=(ROOT/name).read_text(encoding="utf-8")
            for script in re.findall(r"<script>(.*?)</script>",html,re.S):
                run=subprocess.run(["node","--check"],input=script,text=True,capture_output=True)
                self.assertEqual(run.returncode,0,run.stderr)

if __name__=="__main__":
    unittest.main()
