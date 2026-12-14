import tempfile
import unittest
from pathlib import Path
from check_public_release import find_violations

class PublicReleaseTests(unittest.TestCase):
    def test_blocks_sensitive_files_and_private_keys(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / '.env').write_text('NOT_A_REAL_SECRET=placeholder')
            (root / 'id_ed25519').write_text('placeholder')
            (root / 'private.txt').write_text('-----BEGIN OPENSSH ' + 'PRIVATE KEY-----\\nfake\\n')
            findings = find_violations(root)
            self.assertTrue(any(name == '.env' and reason == 'sensitive filename' for name, reason in findings))
            self.assertTrue(any(name == 'id_ed25519' for name, _ in findings))
            self.assertTrue(any(name == 'private.txt' and reason == 'private key' for name, reason in findings))

    def test_detects_tokens_without_returning_the_secret(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            token = 'ghp_' + 'A' * 36
            (root / 'notes.txt').write_text('example=' + token)
            findings = find_violations(root)
            self.assertEqual(findings, [('notes.txt', 'GitHub token')])
            self.assertNotIn(token, str(findings))

    def test_ignores_examples_and_build_caches(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / '.env.example').write_text('TOKEN=replace-me')
            cache = root / '.git'
            cache.mkdir()
            (cache / 'private.txt').write_text('-----BEGIN ' + 'PRIVATE KEY-----')
            self.assertEqual(find_violations(root), [])

if __name__ == '__main__':
    unittest.main()
