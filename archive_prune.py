"""Prune old archive files by age while keeping the newest copies."""

from __future__ import annotations

import re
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
