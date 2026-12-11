import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from refresh_mercadona_daily import refresh

class DailyRefreshTest(unittest.TestCase):
    def test_once_daily_and_pause(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)/"state.json"
            cat = Path(tmp)/"catalog.json"
            cat.write_text("unchanged", encoding="utf-8")
            calls = []
            def fake(args):
                calls.append(args)
                return SimpleNamespace(returncode=73)
            self.assertEqual(refresh(state,cat,fake,"2026-12-11"),"blocked")
            self.assertEqual(refresh(state,cat,fake,"2026-12-12"),"blocked")
            self.assertEqual(len(calls),1)
            self.assertTrue(json.loads(state.read_text())["blocked"])
            self.assertEqual(cat.read_text(),"unchanged")

    def test_success_and_failure_no_same_day_retry(self):
        for rc, outcome in [(0,"success"),(1,"failed")]:
            with tempfile.TemporaryDirectory() as tmp:
                state=Path(tmp)/"state.json"
                calls=[]
                def fake(args):
                    calls.append(args)
                    return SimpleNamespace(returncode=rc)
                self.assertEqual(refresh(state,Path(tmp)/"catalog.json",fake,"2026-12-11"),outcome)
                self.assertEqual(refresh(state,Path(tmp)/"catalog.json",fake,"2026-12-11"),"already_attempted")
                self.assertEqual(len(calls),1)
