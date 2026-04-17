from pathlib import Path

import pytest

from envvarlint.scanner import EnvRef, scan_file, scan_sources

FIXTURES = Path(__file__).parent / "fixtures"


def test_python_patterns(tmp_path: Path):
    f = tmp_path / "a.py"
    f.write_text(
        "import os\n"
        "a = os.environ['FOO']\n"
        "b = os.environ.get('BAR')\n"
        "c = os.getenv('BAZ')\n"
    )
    names = {r.name for r in scan_file(f, base=tmp_path)}
    assert names == {"FOO", "BAR", "BAZ"}


def test_js_patterns(tmp_path: Path):
    f = tmp_path / "a.js"
    f.write_text(
        "const x = process.env.FOO;\n"
        "const y = process.env['BAR'];\n"
        "const z = import.meta.env.BAZ;\n"
    )
    names = {r.name for r in scan_file(f, base=tmp_path)}
    assert names == {"FOO", "BAR", "BAZ"}


def test_go_patterns(tmp_path: Path):
    f = tmp_path / "a.go"
    f.write_text('v := os.Getenv("FOO")\nv2, ok := os.LookupEnv("BAR")\n')
    names = {r.name for r in scan_file(f, base=tmp_path)}
    assert names == {"FOO", "BAR"}


def test_ruby_patterns(tmp_path: Path):
    f = tmp_path / "a.rb"
    f.write_text("x = ENV['FOO']\ny = ENV.fetch('BAR')\n")
    names = {r.name for r in scan_file(f, base=tmp_path)}
    assert names == {"FOO", "BAR"}


def test_shell_patterns(tmp_path: Path):
    f = tmp_path / "a.sh"
    f.write_text("echo $FOO\necho ${BAR}\necho $$NOT_A_VAR\n")
    names = {r.name for r in scan_file(f, base=tmp_path)}
    assert "FOO" in names
    assert "BAR" in names
    assert "NOT_A_VAR" not in names


def test_python_comment_stripped(tmp_path: Path):
    f = tmp_path / "a.py"
    f.write_text("x = 1  # os.environ['FOO']\ny = os.environ['BAR']\n")
    names = {r.name for r in scan_file(f, base=tmp_path)}
    assert names == {"BAR"}


def test_line_numbers_recorded(tmp_path: Path):
    f = tmp_path / "a.py"
    f.write_text("import os\n\nos.environ['X']\n")
    refs = scan_file(f, base=tmp_path)
    assert refs == [EnvRef(name="X", path="a.py", line=3)]


def test_scan_sources_py_fixture():
    refs = scan_sources(FIXTURES / "py-project")
    names = {r.name for r in refs}
    assert {"DATABASE_URL", "REDIS_URL", "STRIPE_SECRET_KEY", "STRIPE_WEBHOOK_SECRET"} <= names


def test_scan_sources_node_fixture():
    refs = scan_sources(FIXTURES / "node-project")
    names = {r.name for r in refs}
    assert {"API_BASE_URL", "JWT_SECRET", "SENTRY_DSN", "FEATURE_FLAG_NEW_CHECKOUT"} <= names


def test_scan_excludes_node_modules(tmp_path: Path):
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "bad.js").write_text("process.env.LEAKED")
    (tmp_path / "ok.js").write_text("process.env.KEPT")
    names = {r.name for r in scan_sources(tmp_path)}
    assert "KEPT" in names
    assert "LEAKED" not in names


def test_scan_nonexistent_file_empty(tmp_path: Path):
    assert scan_file(tmp_path / "nope.py", base=tmp_path) == []


def test_paths_are_forward_slashed(tmp_path: Path):
    sub = tmp_path / "pkg"
    sub.mkdir()
    (sub / "mod.py").write_text("import os; os.environ['X']")
    refs = scan_sources(tmp_path)
    assert any(r.path == "pkg/mod.py" for r in refs)
