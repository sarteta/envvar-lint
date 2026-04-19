"""envvar-lint — audit .env.example vs code & docker-compose."""

from .scanner import scan_sources, EnvRef
from .envfile import parse_env_file
from .compose import parse_compose
from .report import build_report, Report, format_text, format_json

__version__ = "0.1.0"

__all__ = [
    "scan_sources",
    "EnvRef",
    "parse_env_file",
    "parse_compose",
    "build_report",
    "Report",
    "format_text",
    "format_json",
    "__version__",
]
