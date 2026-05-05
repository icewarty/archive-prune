"""Prune old archive files by age while keeping the newest copies."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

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
