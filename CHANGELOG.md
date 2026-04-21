# Changelog

All notable changes to this project will be documented here.
The format loosely follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.0] - 2026-04-21

### Added
- Line-by-line scanner for Python, JS/TS, Go, Ruby, and shell env var
  references.
- `.env.example` parser (tolerant of `export`, comments, blank lines,
  quoted values).
- `docker-compose.yml` parser — picks up both `environment:` entries
  (mapping + list form) and `${VAR}` substitutions anywhere in the
  file, even if YAML parsing fails.
- `envvar-lint` CLI with `--format text|json`, `--ignore`,
  `--fail-on-unused`, and separate `--env-file` / `--compose-file`
  flags.
- 35 pytest cases covering every pattern + fixtures for a Python, Node,
  and docker-compose project.

### Known gaps
- Only Python/JS/Go/Ruby/shell are scanned. Java, Kotlin, Rust, PHP
  are not parsed yet.
- Dynamic names (`os.getenv(prefix + key)`) can't be resolved.
- No auto-fix — the linter reports, the human decides.
