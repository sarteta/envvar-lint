"""Extract env var names referenced by a ``docker-compose.yml``.

Two kinds of references count:

1. ``environment:`` entries on services — either list form (``FOO=${FOO}``
   or just ``FOO``) or mapping form (``FOO: bar`` / ``FOO: ${FOO}``).
2. ``${VAR}`` or ``$VAR`` substitutions anywhere in the compose file
   (image tags, ports, volume paths, ...). These are the variables
   Compose itself expects in the environment at ``docker compose up``
   time, so they belong in ``.env.example`` too.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, List, Set

import yaml


_NAME = r"[A-Z_][A-Z0-9_]*"
# ${VAR}, ${VAR:-default}, ${VAR?err}, $VAR. Negative lookbehind avoids $$.
_SUBST_RE = re.compile(rf"(?<!\$)\$(?:\{{({_NAME})(?::[-?][^}}]*)?\}}|({_NAME}))")


@dataclass(frozen=True)
class ComposeRef:
    name: str
    service: str | None
    source: str  # "environment" | "substitution"


def _collect_substitutions(text: str) -> Set[str]:
    names: set[str] = set()
    for match in _SUBST_RE.finditer(text):
        names.add(match.group(1) or match.group(2))
    return names


def _extract_env_from_service(service_name: str, service: dict[str, Any]) -> List[ComposeRef]:
    refs: list[ComposeRef] = []
    env = service.get("environment")
    if env is None:
        return refs

    if isinstance(env, list):
        for item in env:
            if not isinstance(item, str):
                continue
            key = item.split("=", 1)[0].strip()
            if re.fullmatch(_NAME, key):
                refs.append(ComposeRef(name=key, service=service_name, source="environment"))
    elif isinstance(env, dict):
        for key in env.keys():
            if isinstance(key, str) and re.fullmatch(_NAME, key):
                refs.append(ComposeRef(name=key, service=service_name, source="environment"))

    return refs


def parse_compose(path: str | Path) -> List[ComposeRef]:
    """Return env refs found in ``path``. Empty list if file is missing."""
    p = Path(path)
    if not p.exists():
        return []

    text = p.read_text(encoding="utf-8")
    try:
        data = yaml.safe_load(text) or {}
    except yaml.YAMLError:
        # Malformed YAML: still try substitutions from raw text so we
        # don't silently drop everything on a formatting bug.
        data = {}

    refs: list[ComposeRef] = []
    services = data.get("services") if isinstance(data, dict) else None
    if isinstance(services, dict):
        for service_name, service in services.items():
            if isinstance(service, dict):
                refs.extend(_extract_env_from_service(service_name, service))

    # Substitutions anywhere in the raw text. Dedupe against names we
    # already picked up under "environment" so reports don't double-count.
    seen = {r.name for r in refs}
    for name in sorted(_collect_substitutions(text)):
        if name not in seen:
            refs.append(ComposeRef(name=name, service=None, source="substitution"))

    return refs


def names(refs: Iterable[ComposeRef]) -> Set[str]:
    return {r.name for r in refs}
