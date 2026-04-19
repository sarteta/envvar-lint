import json
from pathlib import Path

import pytest

from envvarlint.cli import main

FIXTURES = Path(__file__).parent / "fixtures"


def test_py_fixture_reports_missing_and_unused(capsys: pytest.CaptureFixture[str]):
    rc = main([str(FIXTURES / "py-project")])
    out = capsys.readouterr().out
    assert rc == 1  # missing var present
    assert "STRIPE_WEBHOOK_SECRET" in out
    assert "LEGACY_UNUSED_VAR" in out


def test_node_fixture_json_output(capsys: pytest.CaptureFixture[str]):
    rc = main([str(FIXTURES / "node-project"), "--format", "json"])
    out = capsys.readouterr().out
    data = json.loads(out)
    assert rc == 1
    assert "FEATURE_FLAG_NEW_CHECKOUT" in data["missing"]
    assert data["ok"] is False


def test_compose_fixture_includes_compose_refs(capsys: pytest.CaptureFixture[str]):
    rc = main([
        str(FIXTURES / "compose-project"),
        "--compose-file",
        "docker-compose.yml",
    ])
    out = capsys.readouterr().out
    assert rc == 1
    assert "POSTGRES_DB" in out  # referenced in compose, not declared
    assert "APP_VERSION" in out


def test_ignore_flag_suppresses(capsys: pytest.CaptureFixture[str]):
    rc = main([
        str(FIXTURES / "node-project"),
        "--ignore",
        "FEATURE_FLAG_NEW_CHECKOUT",
    ])
    out = capsys.readouterr().out
    assert rc == 0
    assert "OK" in out


def test_fail_on_unused(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    (tmp_path / ".env.example").write_text("UNUSED=\n")
    (tmp_path / "app.py").write_text("print('no env refs')\n")
    rc_default = main([str(tmp_path)])
    capsys.readouterr()
    rc_strict = main([str(tmp_path), "--fail-on-unused"])
    capsys.readouterr()
    assert rc_default == 0
    assert rc_strict == 1


def test_missing_path_returns_2(capsys: pytest.CaptureFixture[str]):
    rc = main(["/does/not/exist/hopefully"])
    assert rc == 2
