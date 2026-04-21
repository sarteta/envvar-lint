# envvar-lint

Tiny CLI that tells you when `.env.example` has drifted from the env
vars your code actually reads, or when `docker-compose.yml` uses a
variable you forgot to document.

Ships as a Python package, runs on a project root, exits non-zero when
it finds drift — so it's easy to drop into CI.

## Why

The story is always the same. Someone adds `os.getenv("STRIPE_WEBHOOK_SECRET")`
on a Friday. `.env.example` doesn't get updated. Three weeks later a
teammate clones the repo, copies `.env.example` to `.env`, spends an
hour chasing a 500 in staging that's really just a missing secret.

This is 350 lines of Python that turns that hour into zero.

## Install

```bash
pip install envvar-lint
```

Python 3.9+.

## Usage

```bash
# Run from the root of your project.
envvar-lint

# Or point at a specific directory.
envvar-lint path/to/project

# JSON output for CI / jq.
envvar-lint --format json

# Built-in env vars like HOME, PATH can be ignored.
envvar-lint --ignore HOME --ignore PATH

# Stricter: also fail when .env.example declares vars nothing uses.
envvar-lint --fail-on-unused
```

Exit codes: `0` clean, `1` drift found, `2` bad config / missing path.

## What it scans

| Language      | Patterns detected                                       |
|---------------|---------------------------------------------------------|
| Python        | `os.environ["X"]`, `os.environ.get("X")`, `os.getenv("X")` |
| JS / TS       | `process.env.X`, `process.env["X"]`, `import.meta.env.X`  |
| Go            | `os.Getenv("X")`, `os.LookupEnv("X")`                   |
| Ruby          | `ENV["X"]`, `ENV.fetch("X")`                            |
| Shell         | `$VAR`, `${VAR}`                                        |
| docker-compose | `environment:` block + `${VAR}` substitutions anywhere  |

It skips `node_modules/`, `venv/`, `.git/`, build outputs, etc. by
default. Line-by-line regex — not a full parser — which is why it's
fast and easy to extend.

## Sample output

```text
$ envvar-lint
Missing from .env.example (referenced in code/compose):
  - STRIPE_WEBHOOK_SECRET  [src/billing.py:42, docker-compose.yml (api)]
  - SENTRY_DSN             [src/app.py:7]

Declared in .env.example but never referenced:
  - LEGACY_FEATURE_FLAG
```

## How it decides

```mermaid
flowchart LR
  A[source tree] -->|regex| C[referenced names]
  B[.env.example] --> D[declared names]
  E[docker-compose.yml] -->|yaml + regex| C
  C --> F{diff}
  D --> F
  F -->|in code, not in .env.example| M[missing]
  F -->|in .env.example, not in code| U[unused]
```

## CI

GitHub Actions one-liner:

```yaml
- run: pip install envvar-lint && envvar-lint
```

Exit code 1 fails the job the moment somebody forgets to update
`.env.example`.

## Library API

If you want to roll your own checks, the internals are importable:

```python
from envvarlint import scan_sources, parse_env_file, parse_compose, build_report

report = build_report(
    code_refs=scan_sources("."),
    compose_refs=parse_compose("docker-compose.yml"),
    declared=parse_env_file(".env.example"),
)
print(report.missing, report.unused)
```

## Known gaps

- **Not a real parser.** `os.environ["FOO"]` inside a string literal or
  a comment in Java/Kotlin/Rust won't be caught (those languages aren't
  scanned yet). PRs adding patterns are welcome.
- **Dynamic names.** `os.getenv(prefix + key)` is invisible to the
  linter — grep can't solve the halting problem. Use `--ignore` or put
  such names in `.env.example` by hand.
- **No automatic fix.** There's deliberately no "update .env.example
  for me" mode: that's the human's call, because defaults and comments
  matter.

## Development

```bash
git clone https://github.com/sarteta/envvar-lint.git
cd envvar-lint
pip install -e ".[dev]"
pytest
```

## License

MIT © 2026 Santiago Arteta
