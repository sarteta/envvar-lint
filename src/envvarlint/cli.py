"""Command-line entry point for ``envvar-lint``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .compose import parse_compose
from .envfile import parse_env_file
from .report import build_report, format_json, format_text
from .scanner import scan_sources


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envvar-lint",
        description=(
            "Audit .env.example against env vars actually referenced in your "
            "code and docker-compose.yml."
        ),
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Project root to scan (default: current dir)",
    )
    parser.add_argument(
        "--env-file",
        default=".env.example",
        help="Path to the .env.example file (relative to project root, or absolute)",
    )
    parser.add_argument(
        "--compose-file",
        default="docker-compose.yml",
        help="Path to docker-compose.yml (relative to project root, or absolute)",
    )
    parser.add_argument(
        "--ignore",
        action="append",
        default=[],
        metavar="NAME",
        help="Env var to ignore (repeatable). Useful for built-ins like PATH, HOME.",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format (default: text)",
    )
    parser.add_argument(
        "--fail-on-unused",
        action="store_true",
        help="Exit non-zero when .env.example declares vars that are never referenced.",
    )
    parser.add_argument("--version", action="version", version=f"envvar-lint {__version__}")
    return parser


def _resolve(base: Path, candidate: str) -> Path:
    p = Path(candidate)
    return p if p.is_absolute() else base / p


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    base = Path(args.path).resolve()
    if not base.exists():
        print(f"envvar-lint: path not found: {base}", file=sys.stderr)
        return 2

    env_path = _resolve(base, args.env_file)
    compose_path = _resolve(base, args.compose_file)

    code_refs = scan_sources(base)
    compose_refs = parse_compose(compose_path)
    declared = parse_env_file(env_path)

    report = build_report(code_refs, compose_refs, declared, ignore=args.ignore)

    if args.format == "json":
        print(format_json(report))
    else:
        print(format_text(report))

    # Exit code policy:
    #   0 = clean
    #   1 = missing vars found (always a failure — code references
    #       something that isn't documented)
    #   1 = unused vars, only if --fail-on-unused
    #   2 = setup error (e.g. bad path), handled above
    if report.missing:
        return 1
    if args.fail_on_unused and report.unused:
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
