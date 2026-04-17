"""Parse .env / .env.example files into a list of declared names.

This is intentionally permissive: we don't care about values, only about
what names are *declared*. Comments and blank lines are ignored. Leading
``export`` is stripped so shell-style .env files parse correctly.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List


# KEY=VALUE or just KEY= (empty). Spaces around = are tolerated because
# people write them. We do NOT require quoted values.
_LINE_RE = re.compile(r"""^\s*(?:export\s+)?([A-Z_][A-Z0-9_]*)\s*=.*$""")


@dataclass(frozen=True)
class EnvEntry:
    name: str
    line: int


def parse_env_file(path: str | Path) -> List[EnvEntry]:
    """Return the list of names declared in ``path``.

    Missing file returns an empty list — the caller decides whether that
    is an error.
    """
    p = Path(path)
    if not p.exists():
        return []

    entries: list[EnvEntry] = []
    for lineno, raw in enumerate(p.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = _LINE_RE.match(line)
        if match:
            entries.append(EnvEntry(name=match.group(1), line=lineno))
    return entries
