from pathlib import Path

from envvarlint.compose import names, parse_compose

FIXTURES = Path(__file__).parent / "fixtures"


def test_environment_mapping_form(tmp_path: Path):
    f = tmp_path / "docker-compose.yml"
    f.write_text(
        "services:\n"
        "  api:\n"
        "    environment:\n"
        "      FOO: bar\n"
        "      BAZ: ${BAZ}\n"
    )
    refs = parse_compose(f)
    assert {"FOO", "BAZ"} <= names(refs)


def test_environment_list_form(tmp_path: Path):
    f = tmp_path / "docker-compose.yml"
    f.write_text(
        "services:\n"
        "  api:\n"
        "    environment:\n"
        "      - FOO=1\n"
        "      - BAR=${BAR}\n"
    )
    assert {"FOO", "BAR"} <= names(parse_compose(f))


def test_substitution_in_image_and_ports(tmp_path: Path):
    f = tmp_path / "docker-compose.yml"
    f.write_text(
        "services:\n"
        "  api:\n"
        '    image: "myorg/api:${APP_VERSION:-latest}"\n'
        '    ports: ["${APP_PORT}:8080"]\n'
    )
    collected = names(parse_compose(f))
    assert "APP_VERSION" in collected
    assert "APP_PORT" in collected


def test_fixture_compose():
    refs = parse_compose(FIXTURES / "compose-project" / "docker-compose.yml")
    collected = names(refs)
    assert {
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_DB",
        "APP_VERSION",
        "APP_PORT",
    } <= collected


def test_missing_file_empty(tmp_path: Path):
    assert parse_compose(tmp_path / "nope.yml") == []


def test_malformed_yaml_still_extracts_substitutions(tmp_path: Path):
    # If YAML parsing fails, we still find ${VAR} via regex.
    f = tmp_path / "broken.yml"
    f.write_text("services:\n  api\n    image: ${IMAGE}:${TAG}\n")
    collected = names(parse_compose(f))
    assert {"IMAGE", "TAG"} <= collected
