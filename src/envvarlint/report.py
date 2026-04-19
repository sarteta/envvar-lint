"""Diff declared vs referenced env vars and format the result."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Iterable, List

from .compose import ComposeRef
from .envfile import EnvEntry
from .scanner import EnvRef


@dataclass
class Report:
    """Three buckets of diff plus the raw inputs."""

    # Referenced in code or compose, but missing from .env.example.
    missing: List[str] = field(default_factory=list)
    # Declared in .env.example, but never referenced anywhere. Possibly
    # dead config — or the user wants to keep it explicit for ops docs.
    unused: List[str] = field(default_factory=list)
    # Referenced in code but not declared in compose env for the service.
    # Purely informational for now; keeps the shape open for future use.
    code_refs: List[EnvRef] = field(default_factory=list)
    compose_refs: List[ComposeRef] = field(default_factory=list)
    declared: List[EnvEntry] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.missing and not self.unused


def build_report(
    code_refs: Iterable[EnvRef],
    compose_refs: Iterable[ComposeRef],
    declared: Iterable[EnvEntry],
    *,
    ignore: Iterable[str] = (),
) -> Report:
    code_list = list(code_refs)
    compose_list = list(compose_refs)
    declared_list = list(declared)

    ignored = set(ignore)
    declared_names = {e.name for e in declared_list} - ignored
    referenced_names = (
        {r.name for r in code_list} | {r.name for r in compose_list}
    ) - ignored

    missing = sorted(referenced_names - declared_names)
    unused = sorted(declared_names - referenced_names)

    return Report(
        missing=missing,
        unused=unused,
        code_refs=code_list,
        compose_refs=compose_list,
        declared=declared_list,
    )


def format_text(report: Report) -> str:
    if report.ok:
        return "envvar-lint: OK — .env.example matches code references."

    lines: list[str] = []
    if report.missing:
        lines.append("Missing from .env.example (referenced in code/compose):")
        locations: dict[str, list[str]] = {}
        for ref in report.code_refs:
            locations.setdefault(ref.name, []).append(f"{ref.path}:{ref.line}")
        for ref in report.compose_refs:
            tag = f"docker-compose.yml ({ref.service or ref.source})"
            locations.setdefault(ref.name, []).append(tag)
        for name in report.missing:
            # Cap locations to 3 to keep output tight on big repos.
            spots = locations.get(name, [])
            head = ", ".join(sorted(set(spots))[:3])
            more = len(set(spots)) - 3
            suffix = f" (+{more} more)" if more > 0 else ""
            lines.append(f"  - {name}  [{head}{suffix}]" if head else f"  - {name}")
        lines.append("")

    if report.unused:
        lines.append("Declared in .env.example but never referenced:")
        for name in report.unused:
            lines.append(f"  - {name}")
        lines.append("")

    return "\n".join(lines).rstrip()


def format_json(report: Report) -> str:
    payload = {
        "ok": report.ok,
        "missing": report.missing,
        "unused": report.unused,
        "code_refs": [
            {"name": r.name, "path": r.path, "line": r.line} for r in report.code_refs
        ],
        "compose_refs": [
            {"name": r.name, "service": r.service, "source": r.source}
            for r in report.compose_refs
        ],
        "declared": [{"name": e.name, "line": e.line} for e in report.declared],
    }
    return json.dumps(payload, indent=2, sort_keys=False)
