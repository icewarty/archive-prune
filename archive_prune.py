"""Prune old archive files by age while keeping the newest copies."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

AGE_RE = re.compile(r"^(\d+)([smhdw])$")
UNIT_SECONDS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}


class AgeFormatError(ValueError):
    """Raised when an age string such as ``30d`` cannot be parsed."""


@dataclass(frozen=True)
class Archive:
    """One archive file on disk."""

    path: Path
    size: int
    modified: datetime

    @property
    def age_seconds(self) -> float:
        """Age of the file in seconds, measured against the current clock."""
        return (datetime.now(timezone.utc) - self.modified).total_seconds()


@dataclass(frozen=True)
class Plan:
    """Which archives stay and which ones are marked for deletion."""

    keep: tuple[Archive, ...]
    remove: tuple[Archive, ...]

    @property
    def total(self) -> int:
        """Number of archives considered in this pass."""
        return len(self.keep) + len(self.remove)


def parse_age(text: str) -> int:
    """Turn an age string like ``30d`` into a number of seconds."""
    match = AGE_RE.match(text.strip().lower())
    if match is None:
        raise AgeFormatError(
            f"invalid age {text!r}; use a number plus s, m, h, d or w"
        )
    amount, unit = match.groups()
    return int(amount) * UNIT_SECONDS[unit]


def human_size(num_bytes: int) -> str:
    """Format a byte count with a short unit suffix."""
    size = float(num_bytes)
    for unit in ("B", "KiB", "MiB"):
        if size < 1024:
            if unit == "B":
                return f"{size:.0f} B"
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GiB"


def collect_archives(root: Path, pattern: str = "*.tar.gz") -> list[Archive]:
    """Read every regular file below *root* that matches *pattern*."""
    archives: list[Archive] = []
    for path in sorted(root.glob(pattern)):
        if not path.is_file():
            continue
        stat = path.stat()
        modified = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
        archives.append(Archive(path=path, size=stat.st_size, modified=modified))
    return archives


def build_plan(
    archives: Sequence[Archive], older_than_seconds: int, keep: int
) -> Plan:
    """Keep the newest *keep* files and delete the rest once they are old."""
    ordered = sorted(archives, key=lambda item: item.modified, reverse=True)
    keep_count = max(keep, 0)
    kept: list[Archive] = []
    removed: list[Archive] = []
    for index, archive in enumerate(ordered):
        if index < keep_count or archive.age_seconds < older_than_seconds:
            kept.append(archive)
        else:
            removed.append(archive)
    return Plan(keep=tuple(kept), remove=tuple(removed))


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser used by the command line entry point."""
    parser = argparse.ArgumentParser(
        prog="archive-prune",
        description="Delete old archives while keeping the newest copies.",
    )
    parser.add_argument("root", type=Path, help="directory that holds the archives")
    parser.add_argument(
        "--older-than",
        default="30d",
        metavar="AGE",
        help="minimum age before deletion, for example 30d, 12h or 90m",
    )
    parser.add_argument(
        "--keep",
        type=int,
        default=3,
        help="how many of the newest files to keep (default: 3)",
    )
    parser.add_argument(
        "--pattern",
        default="*.tar.gz",
        help="glob used to find archives (default: *.tar.gz)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the plan without deleting anything",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line tool and return a process exit code."""
    args = build_parser().parse_args(argv)
    if args.keep < 0:
        print("error: --keep must be zero or greater", file=sys.stderr)
        return 2
    try:
        max_age = parse_age(args.older_than)
    except AgeFormatError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not args.root.is_dir():
        print(f"error: {args.root} is not a directory", file=sys.stderr)
        return 1
    plan = build_plan(collect_archives(args.root, args.pattern), max_age, args.keep)
    for archive in plan.remove:
        if args.dry_run:
            print(f"would remove {archive.path.name} ({human_size(archive.size)})")
        else:
            archive.path.unlink(missing_ok=True)
            print(f"removed {archive.path.name} ({human_size(archive.size)})")
    if args.dry_run:
        print(f"dry run: {len(plan.remove)} of {plan.total} archives would be removed")
    else:
        print(f"{len(plan.remove)} of {plan.total} archives removed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
