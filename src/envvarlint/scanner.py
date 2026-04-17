"""Scan source code for environment variable references.

Supports Python, JavaScript/TypeScript, Go, Ruby and shell patterns. The
goal is not to build a full parser per language — just to catch the 90%
of obvious references so the linter can flag drift against .env.example.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, List, Sequence, Set


# Default globs. Binary or lock-ish files are skipped.
DEFAULT_INCLUDE = (
    "*.py",
    "*.js",
    "*.jsx",
    "*.ts",
    "*.tsx",
    "*.mjs",
    "*.cjs",
    "*.go",
    "*.rb",
    "*.sh",
    "*.bash",
)

DEFAULT_EXCLUDE_DIRS = frozenset({
    ".git",
    "node_modules",
    "venv",
    ".venv",
    "env",
    "__pycache__",
    "dist",
    "build",
    ".mypy_cache",
    ".pytest_cache",
    ".tox",
    "coverage",
    ".next",
    ".nuxt",
    "target",
    "vendor",
})


# A single env var name: uppercase letters, digits, underscore, not
# starting with a digit. This matches POSIX conventions and what dotenv
# libraries actually accept.
_NAME = r"[A-Z_][A-Z0-9_]*"

_PATTERNS: tuple[re.Pattern[str], ...] = (
    # Python: os.environ["X"] / os.environ['X']
    re.compile(rf"""os\.environ\[\s*["']({_NAME})["']"""),
    # Python: os.environ.get("X", ...), os.getenv("X", ...)
    re.compile(rf"""os\.environ\.get\(\s*["']({_NAME})["']"""),
    re.compile(rf"""os\.getenv\(\s*["']({_NAME})["']"""),
    # JS/TS: process.env.X, process.env["X"], process.env['X']
    re.compile(rf"""process\.env\.({_NAME})\b"""),
    re.compile(rf"""process\.env\[\s*["']({_NAME})["']\s*\]"""),
    # Node: import.meta.env.X (Vite/Astro)
    re.compile(rf"""import\.meta\.env\.({_NAME})\b"""),
    # Go: os.Getenv("X"), os.LookupEnv("X")
    re.compile(r'os\.(?:Getenv|LookupEnv)\(\s*"(' + _NAME + r')"'),
    # Ruby: ENV["X"] / ENV['X']
    re.compile(rf"""ENV\[\s*["']({_NAME})["']"""),
    # Ruby: ENV.fetch("X", ...)
    re.compile(rf"""ENV\.fetch\(\s*["']({_NAME})["']"""),
    # Shell: $VAR or ${VAR}. Lookbehind avoids $$VAR.
    re.compile(rf"""(?<!\$)\$\{{?({_NAME})\}}?"""),
)


@dataclass(frozen=True)
class EnvRef:
    """A single reference to an env var found in source."""

    name: str
    path: str
    line: int


def _iter_files(
    root: Path,
    include: Sequence[str],
    exclude_dirs: Set[str],
) -> Iterator[Path]:
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        # Skip if any parent dir is excluded.
        if any(part in exclude_dirs for part in path.relative_to(root).parts[:-1]):
            continue
        if not any(path.match(pattern) for pattern in include):
            continue
        yield path


def scan_file(path: Path, base: Path | None = None) -> List[EnvRef]:
    """Scan a single file, returning every env ref with line number."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []

    # Record (name, line) to dedupe per line but keep multiple occurrences
    # across lines — callers usually want unique names anyway.
    found: list[EnvRef] = []
    rel = str(path.relative_to(base)) if base else str(path)
    # Normalize to forward slashes for stable cross-platform output.
    rel = rel.replace("\\", "/")

    for lineno, line in enumerate(text.splitlines(), start=1):
        # Heuristic: strip obvious comments so we don't count examples in
        # docstrings. We keep it cheap and imperfect — the goal is
        # signal, not a full parser.
        stripped = line.split("#", 1)[0] if path.suffix in {".py", ".sh", ".bash"} else line
        for pattern in _PATTERNS:
            for match in pattern.finditer(stripped):
                name = match.group(1)
                # Filter out variables that look like language noise but
                # happen to be uppercase (e.g. shell `$0` would be
                # filtered because regex requires letter/underscore
                # start, good).
                found.append(EnvRef(name=name, path=rel, line=lineno))

    return found


def scan_sources(
    root: str | Path,
    include: Iterable[str] = DEFAULT_INCLUDE,
    exclude_dirs: Iterable[str] = DEFAULT_EXCLUDE_DIRS,
) -> List[EnvRef]:
    """Walk ``root`` and return every env ref found across files."""
    base = Path(root).resolve()
    refs: list[EnvRef] = []
    include_t = tuple(include)
    exclude_s = set(exclude_dirs)
    for file_path in _iter_files(base, include_t, exclude_s):
        refs.extend(scan_file(file_path, base=base))
    return refs
