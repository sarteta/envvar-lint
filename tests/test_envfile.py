from pathlib import Path

from envvarlint.envfile import parse_env_file


def test_basic(tmp_path: Path):
    f = tmp_path / ".env.example"
    f.write_text("FOO=\nBAR=baz\n")
    entries = parse_env_file(f)
    assert [e.name for e in entries] == ["FOO", "BAR"]


def test_comments_and_blank_lines(tmp_path: Path):
    f = tmp_path / ".env"
    f.write_text("# top comment\n\nFOO=1\n\n# another\nBAR=2\n")
    entries = parse_env_file(f)
    assert [e.name for e in entries] == ["FOO", "BAR"]
    assert entries[0].line == 3
    assert entries[1].line == 6


def test_export_prefix_stripped(tmp_path: Path):
    f = tmp_path / ".env"
    f.write_text("export FOO=1\nexport  BAR=2\n")
    assert [e.name for e in parse_env_file(f)] == ["FOO", "BAR"]


def test_quoted_values_ignored(tmp_path: Path):
    f = tmp_path / ".env"
    f.write_text('FOO="hello world"\nBAR=\'single\'\n')
    assert [e.name for e in parse_env_file(f)] == ["FOO", "BAR"]


def test_lowercase_keys_rejected(tmp_path: Path):
    # POSIX convention: env vars are uppercase. The linter refuses
    # lowercase to keep noise out of reports.
    f = tmp_path / ".env"
    f.write_text("foo=1\nFOO=2\n")
    assert [e.name for e in parse_env_file(f)] == ["FOO"]


def test_missing_file_empty(tmp_path: Path):
    assert parse_env_file(tmp_path / "nope.env") == []
