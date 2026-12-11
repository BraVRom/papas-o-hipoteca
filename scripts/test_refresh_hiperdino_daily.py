import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from refresh_hiperdino_daily import refresh

class HiperDinoDailyTest(unittest.TestCase):
    def test_existing_capture_skips_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            state=Path(tmp)/"state.json"
            cat=Path(tmp)/"catalog.json"
            cat.write_text(json.dumps({"captured_on":"2026-12-11"}))
            def unexpected(*args,**kwargs):
                self.fail("No network should be attempted")
            self.assertEqual(refresh(state,cat,unexpected,"2026-12-11"),"existing_capture")
            self.assertEqual(refresh(state,cat,unexpected,"2026-12-11"),"already_attempted")

    def test_block_persists(self):
        with tempfile.TemporaryDirectory() as tmp:
            state=Path(tmp)/"state.json"
            cat=Path(tmp)/"catalog.json"
            calls=[]
            def run(args,**kwargs):
                calls.append(args)
                return SimpleNamespace(returncode=73)
            self.assertEqual(refresh(state,cat,run,"2026-12-11"),"blocked")
            self.assertEqual(refresh(state,cat,run,"2026-12-12"),"blocked")
            self.assertEqual(len(calls),1)

    def test_failed_attempt_not_repeated_same_day(self):
        with tempfile.TemporaryDirectory() as tmp:
            state=Path(tmp)/"state.json"
            cat=Path(tmp)/"catalog.json"
            calls=[]
            def run(args,**kwargs):
                calls.append(args)
                return SimpleNamespace(returncode=1)
            self.assertEqual(refresh(state,cat,run,"2026-12-11"),"failed")
            self.assertEqual(refresh(state,cat,run,"2026-12-11"),"already_attempted")
            self.assertEqual(len(calls),1)
