import tempfile
import unittest
from pathlib import Path

from archive_prune import main


class KeepZeroTest(unittest.TestCase):
    def test_dry_run_with_zero_keep(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ssh-configs-2024-10-01.tar.gz"
            path.write_bytes(b"x" * 16)
            code = main([tmp, "--older-than", "0d", "--keep", "0", "--dry-run"])
            self.assertEqual(code, 0)
            self.assertTrue(path.exists())

    def test_real_run_with_zero_keep(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ssh-configs-2024-10-01.tar.gz"
            path.write_bytes(b"x" * 16)
            code = main([tmp, "--older-than", "0d", "--keep", "0"])
            self.assertEqual(code, 0)
            self.assertFalse(path.exists())
