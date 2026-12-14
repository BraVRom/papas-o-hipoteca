import gzip
import tempfile
import unittest
from pathlib import Path

from stage_public import SITE_REQUIRED, stage


class StagePublicTests(unittest.TestCase):
    def fixture(self, root):
        for name in SITE_REQUIRED:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("{}" if name.endswith(".json") else "public", encoding="utf-8")

    def test_only_allowlisted_files_are_staged(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / "source"
            root.mkdir()
            self.fixture(root)
            (root / "data" / "private-notes.txt").write_text("private", encoding="utf-8")
            (root / "data" / "spar-gc-catalog.json.gz").write_bytes(gzip.compress(b'{"products": []}'))
            site, persist = Path(work) / "site", Path(work) / "persist"
            stage(root, site, persist)
            self.assertTrue((site / "data" / "spar-gc-catalog.json").is_file())
            self.assertFalse((site / "data" / "private-notes.txt").exists())
            self.assertEqual({p.name for p in persist.iterdir()}, {"status.json", "mercadona-catalog.json"})

    def test_secret_in_generated_output_blocks_publication(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / "source"
            root.mkdir()
            self.fixture(root)
            (root / "data" / "status.json").write_text('{"token": "' + 'ghp_' + 'A' * 36 + '"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                stage(root, Path(work) / "site", Path(work) / "persist")

    def test_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / "source"
            root.mkdir()
            self.fixture(root)
            outside = Path(work) / "outside.json"
            outside.write_text("{}", encoding="utf-8")
            path = root / "data" / "status.json"
            path.unlink()
            path.symlink_to(outside)
            with self.assertRaises(ValueError):
                stage(root, Path(work) / "site", Path(work) / "persist")
