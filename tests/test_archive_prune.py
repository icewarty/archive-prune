import os
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from archive_prune import (
    AgeFormatError,
    Archive,
    build_plan,
    collect_archives,
    human_size,
    main,
    parse_age,
)


def make_archive(name, age_days):
    return Archive(
        path=Path(name),
        size=2048,
        modified=datetime.now(timezone.utc) - timedelta(days=age_days),
    )


class ParseAgeTest(unittest.TestCase):
    def test_units(self):
        self.assertEqual(parse_age("30d"), 2592000)
        self.assertEqual(parse_age("12H"), 43200)
        self.assertEqual(parse_age("90m"), 5400)

    def test_rejects_bad_input(self):
        for text in ("30", "d30", "30 days", ""):
            with self.subTest(text=text):
                with self.assertRaises(AgeFormatError):
                    parse_age(text)


class HumanSizeTest(unittest.TestCase):
    def test_bytes_and_kib(self):
        self.assertEqual(human_size(512), "512 B")
        self.assertEqual(human_size(2048), "2.0 KiB")


class BuildPlanTest(unittest.TestCase):
    def test_keeps_newest_and_young_files(self):
        plan = build_plan(
            [
                make_archive("old.tar.gz", 100),
                make_archive("mid.tar.gz", 40),
                make_archive("young.tar.gz", 5),
                make_archive("newest.tar.gz", 1),
            ],
            older_than_seconds=30 * 86400,
            keep=1,
        )
        removed = sorted(item.path.name for item in plan.remove)
        self.assertEqual(removed, ["mid.tar.gz", "old.tar.gz"])
        self.assertEqual(len(plan.keep), 2)
        self.assertEqual(plan.total, 4)

    def test_keep_zero_removes_everything_old(self):
        plan = build_plan([make_archive("a.tar.gz", 90)], 30 * 86400, 0)
        self.assertEqual(len(plan.remove), 1)
        self.assertEqual(len(plan.keep), 0)


class CollectArchivesTest(unittest.TestCase):
    def test_matches_pattern_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "one.tar.gz").write_bytes(b"abc")
            (root / "notes.txt").write_text("keep me")
            archives = collect_archives(root)
            self.assertEqual([item.path.name for item in archives], ["one.tar.gz"])


class MainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def write_archive(self, name, age_days):
        path = self.root / name
        path.write_bytes(b"x" * 64)
        stamp = time.time() - age_days * 86400
        os.utime(path, (stamp, stamp))
        return path

    def test_dry_run_deletes_nothing(self):
        old = self.write_archive("ssh-configs-old.tar.gz", 90)
        code = main([str(self.root), "--older-than", "30d", "--keep", "1", "--dry-run"])
        self.assertEqual(code, 0)
        self.assertTrue(old.exists())

    def test_real_run_keeps_newest(self):
        self.write_archive("ssh-configs-old.tar.gz", 90)
        newest = self.write_archive("ssh-configs-new.tar.gz", 1)
        code = main([str(self.root), "--older-than", "30d", "--keep", "1"])
        self.assertEqual(code, 0)
        self.assertEqual([p.name for p in self.root.iterdir()], [newest.name])

    def test_missing_root_returns_one(self):
        self.assertEqual(main([str(self.root / "nope")]), 1)

    def test_bad_age_returns_two(self):
        self.assertEqual(main([str(self.root), "--older-than", "soon"]), 2)
