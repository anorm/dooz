import json
from pathlib import Path

import pytest
from conftest import CONFIG
from fastapi.testclient import TestClient

from dooz.app import create_app
from dooz.config import ConfigError
from dooz.issuetypes import IssueTypeError, default_name, load_issue_types
from dooz.workflows import load_workflows

WORKFLOWS = load_workflows(CONFIG)


def write(config: Path, name: str, content: dict | str) -> Path:
    """Writes an issue type file into the issuetypes directory of config."""
    path = config / "issuetypes" / name
    path.parent.mkdir(exist_ok=True)
    path.write_text(content if isinstance(content, str) else json.dumps(content))
    return path


def load_error(config: Path) -> str:
    with pytest.raises(IssueTypeError) as e:
        load_issue_types(config, WORKFLOWS)
    return str(e.value)


# The API


def test_list_issue_types(client: TestClient) -> None:
    assert client.get("/issuetypes").json() == [
        {
            "id": "bug",
            "name": "Bug",
            "description": "Something that doesn't work as it should.",
            "workflow": "software",
            "fields": {
                "steps_to_reproduce": {
                    "name": "Steps to reproduce",
                    "type": "str",
                    "required": True,
                    "default": None,
                    "hidden": False,
                },
                "severity": {
                    "name": "Severity (1-5)",
                    "type": "int",
                    "required": False,
                    "default": 3,
                    "hidden": False,
                },
                "triage_notes": {
                    "name": "Triage notes",
                    "type": "str",
                    "required": False,
                    "default": "",
                    "hidden": True,
                },
            },
        },
        {
            "id": "chore",
            "name": "Chore",
            "description": "",
            "workflow": "simple",
            "fields": {},
        },
    ]


def test_get_issue_type(client: TestClient) -> None:
    assert client.get("/issuetypes/chore").json() == {
        "id": "chore",
        "name": "Chore",
        "description": "",
        "workflow": "simple",
        "fields": {},
    }


def test_get_missing_issue_type_is_not_found(client: TestClient) -> None:
    response = client.get("/issuetypes/nope")
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["detail"] == "Issue type nope does not exist."


# Loading files


def test_loads_yaml_and_json(tmp_path: Path) -> None:
    write(tmp_path, "a.json", {"name": "A", "workflow": "simple"})
    write(tmp_path, "b.yml", "name: B\nworkflow: software\n")
    write(tmp_path, "notes.md", "not an issue type")
    issue_types = load_issue_types(tmp_path, WORKFLOWS)
    assert list(issue_types) == ["a", "b"]
    assert issue_types["b"].workflow == "software"


def test_no_config_or_no_issuetypes_directory_means_none(tmp_path: Path) -> None:
    assert load_issue_types(None, WORKFLOWS) == {}
    assert load_issue_types(tmp_path, WORKFLOWS) == {}


def test_unknown_workflow_is_an_error(tmp_path: Path) -> None:
    write(tmp_path, "bug.yaml", "name: Bug\nworkflow: nope\n")
    assert "bug.yaml: workflow: there is no workflow nope." in load_error(tmp_path)


def test_missing_workflow_field_is_an_error(tmp_path: Path) -> None:
    write(tmp_path, "bug.yaml", "name: Bug\n")
    assert "bug.yaml: workflow: Field required" in load_error(tmp_path)


def test_unknown_field_is_an_error(tmp_path: Path) -> None:
    write(tmp_path, "bug.yaml", "name: Bug\nworkflow: simple\ncolour: red\n")
    assert "colour: Extra inputs are not permitted" in load_error(tmp_path)


def test_same_id_twice_is_an_error(tmp_path: Path) -> None:
    write(tmp_path, "bug.json", {"name": "Bug", "workflow": "simple"})
    write(tmp_path, "bug.yaml", "name: Bug\nworkflow: simple\n")
    assert "issue type id bug is already defined" in load_error(tmp_path)


def test_bad_file_name_is_an_error(tmp_path: Path) -> None:
    write(tmp_path, "Bug.yaml", "name: Bug\nworkflow: simple\n")
    assert "the file name is the issue type id" in load_error(tmp_path)


def test_app_does_not_start_with_an_invalid_issue_type(tmp_path: Path) -> None:
    write(tmp_path, "bug.yaml", "name: Bug\nworkflow: nope\n")
    with pytest.raises(ConfigError, match="there is no workflow nope"):
        create_app("sqlite://", config=tmp_path)


def test_example_config_loads() -> None:
    example = Path(__file__).parents[1] / "config"
    issue_types = load_issue_types(example, load_workflows(example))
    assert list(issue_types) == ["bug", "feature"]
    assert issue_types["feature"].fields["foo"].name == "The foo"


# Custom fields


def test_field_defaults(tmp_path: Path) -> None:
    write(
        tmp_path,
        "t.yaml",
        "name: T\nworkflow: simple\nfields:\n  steps_to-reproduce: {}\n",
    )
    field = load_issue_types(tmp_path, WORKFLOWS)["t"].fields["steps_to-reproduce"]
    assert field.model_dump() == {
        "name": "Steps to reproduce",
        "type": "str",
        "required": False,
        "default": None,
        "hidden": False,
    }


def test_field_without_settings_is_an_error(tmp_path: Path) -> None:
    # `foo:` with nothing after it is null, not an empty field: write `foo: {}`.
    write(tmp_path, "t.yaml", "name: T\nworkflow: simple\nfields:\n  foo:\n")
    assert "fields.foo: Input should be a valid dictionary" in load_error(tmp_path)


def test_fields_keep_file_order(tmp_path: Path) -> None:
    write(
        tmp_path,
        "t.yaml",
        "name: T\nworkflow: simple\nfields:\n  zeta: {}\n  alpha: {}\n  mid: {}\n",
    )
    fields = load_issue_types(tmp_path, WORKFLOWS)["t"].fields
    assert list(fields) == ["zeta", "alpha", "mid"]


@pytest.mark.parametrize("field_id", ["Foo", "1st", "-x", "a b", "x" * 65])
def test_bad_field_id_is_an_error(tmp_path: Path, field_id: str) -> None:
    write(
        tmp_path,
        "t.json",
        {"name": "T", "workflow": "simple", "fields": {field_id: {}}},
    )
    assert f"fields.{field_id} (the key): String should match" in load_error(tmp_path)


def test_unknown_field_type_is_an_error(tmp_path: Path) -> None:
    write(
        tmp_path, "t.yaml", "name: T\nworkflow: simple\nfields:\n  x: {type: float}\n"
    )
    assert "fields.x.type: Input should be 'str' or 'int'" in load_error(tmp_path)


def test_unknown_key_in_field_is_an_error(tmp_path: Path) -> None:
    write(
        tmp_path,
        "t.yaml",
        "name: T\nworkflow: simple\nfields:\n  x: {requried: true}\n",
    )
    assert "fields.x.requried: Extra inputs are not permitted" in load_error(tmp_path)


@pytest.mark.parametrize(
    ("field_id", "name"),
    [("foo", "Foo"), ("steps_to_reproduce", "Steps to reproduce"), ("a--b_c", "A b c")],
)
def test_default_name(field_id: str, name: str) -> None:
    assert default_name(field_id) == name


def test_same_field_id_in_two_issue_types_can_differ(tmp_path: Path) -> None:
    write(
        tmp_path, "a.yaml", "name: A\nworkflow: simple\nfields:\n  size: {type: int}\n"
    )
    write(
        tmp_path,
        "b.yaml",
        "name: B\nworkflow: simple\nfields:\n  size: {name: T-shirt size, required: true}\n",
    )
    issue_types = load_issue_types(tmp_path, WORKFLOWS)
    assert issue_types["a"].fields["size"].model_dump() == {
        "name": "Size",
        "type": "int",
        "required": False,
        "default": None,
        "hidden": False,
    }
    assert issue_types["b"].fields["size"].model_dump() == {
        "name": "T-shirt size",
        "type": "str",
        "required": True,
        "default": None,
        "hidden": False,
    }


@pytest.mark.parametrize(
    ("settings", "default"),
    [
        ("{type: int, default: 0}", 0),
        ("{type: int, default: -7}", -7),
        ("{default: ''}", ""),
        ("{default: 'n/a'}", "n/a"),
        ("{default: '5'}", "5"),  # quoted: a string
        ("{type: int, default: null}", None),
    ],
)
def test_default_matching_the_type(
    tmp_path: Path, settings: str, default: object
) -> None:
    write(tmp_path, "t.yaml", f"name: T\nworkflow: simple\nfields:\n  x: {settings}\n")
    field = load_issue_types(tmp_path, WORKFLOWS)["t"].fields["x"]
    assert field.default == default
    assert type(field.default) is type(default)


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        ("{default: 5}", "the field's type is str, so the default must be a string"),
        ("{type: int, default: '5'}", "type is int, so the default must be an integer"),
        ("{type: int, default: true}", "so the default must be an integer"),
        ("{type: int, default: 2.5}", "so the default must be an integer"),
        ("{default: [a]}", "fields.x.default: the field's type is str"),
    ],
)
def test_default_not_matching_the_type_is_an_error(
    tmp_path: Path, settings: str, message: str
) -> None:
    write(tmp_path, "t.yaml", f"name: T\nworkflow: simple\nfields:\n  x: {settings}\n")
    assert message in load_error(tmp_path)


def test_hidden(tmp_path: Path) -> None:
    write(
        tmp_path, "t.yaml", "name: T\nworkflow: simple\nfields:\n  x: {hidden: true}\n"
    )
    assert load_issue_types(tmp_path, WORKFLOWS)["t"].fields["x"].hidden is True
