from envvarlint.compose import ComposeRef
from envvarlint.envfile import EnvEntry
from envvarlint.report import build_report, format_json, format_text
from envvarlint.scanner import EnvRef


def test_clean_report():
    r = build_report(
        code_refs=[EnvRef("FOO", "a.py", 1)],
        compose_refs=[],
        declared=[EnvEntry("FOO", 1)],
    )
    assert r.ok
    assert r.missing == []
    assert r.unused == []


def test_missing_and_unused():
    r = build_report(
        code_refs=[EnvRef("FOO", "a.py", 1)],
        compose_refs=[ComposeRef("BAR", "api", "environment")],
        declared=[EnvEntry("BAZ", 1)],
    )
    assert r.missing == ["BAR", "FOO"]
    assert r.unused == ["BAZ"]


def test_ignore_list():
    r = build_report(
        code_refs=[EnvRef("HOME", "a.py", 1), EnvRef("FOO", "a.py", 2)],
        compose_refs=[],
        declared=[EnvEntry("FOO", 1)],
        ignore=["HOME"],
    )
    assert r.ok


def test_format_text_ok():
    r = build_report([], [], [])
    assert "OK" in format_text(r)


def test_format_json_shape():
    import json as _json

    r = build_report(
        code_refs=[EnvRef("FOO", "a.py", 3)],
        compose_refs=[],
        declared=[],
    )
    data = _json.loads(format_json(r))
    assert data["missing"] == ["FOO"]
    assert data["code_refs"][0]["path"] == "a.py"
    assert data["code_refs"][0]["line"] == 3
