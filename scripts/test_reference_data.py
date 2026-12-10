import datetime as dt, unittest, tempfile, json
from pathlib import Path
from fetch_reference_data import parse_cesta,parse_ppa,run
HEADER='fecha,producto,nombre,grupo,unidad,cadena,precio_por_unidad_eur\n'
GOOD=(HEADER+'2026-10-25,arroz,Arroz,despensa,kg,HiperDino,1.23\n').encode()
class Reference(unittest.TestCase):
    def test_aggregate(self):
        x=parse_cesta(GOOD,dt.date(2026,12,10));self.assertFalse(x['eligible_for_store_ranking']);self.assertEqual(x['latest_observation'],'2026-10-25')
    def test_reject(self):
        with self.assertRaises(ValueError):parse_cesta(GOOD.replace(b'1.23',b'NaN'),dt.date(2026,12,10))
        with self.assertRaises(ValueError):parse_ppa(b'{"error":"test"}')
    def test_failure_retains(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);old=p/'tutandem-cesta.json';old.write_text('old')
            def fail(url):raise OSError('fixture network error')
            self.assertFalse(run(p,fail));self.assertEqual(old.read_text(),'old')
            self.assertEqual(json.loads((p/'status.json').read_text())['istac-ppa']['status'],'failed')
