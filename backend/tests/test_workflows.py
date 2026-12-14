import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from dooz.workflows import WorkflowError, load_workflows

MINIMAL = {
    "name": "Minimal",
    "stages": [
        {"id": "open", "name": "Open", "category": "todo"},
        {"id": "closed", "name": "Closed", "category": "done"},
    ],
    "transitions": [{"from": "open", "to": "closed"}],
}


def write(config: Path, name: str, content: dict | str) -> Path:
    """Writes a workflow file into the workflows directory of config."""
    path = config / "workflows" / name
    path.parent.mkdir(exist_ok=True)
    path.write_text(content if isinstance(content, str) else json.dumps(content))
    return path


def load_error(config: Path) -> str:
    with pytest.raises(WorkflowError) as e:
        load_workflows(config)
    return str(e.value)


# The API


def test_list_workflows(client: TestClient) -> None:
    assert client.get("/workflows").json() == [
        {"id": "simple", "name": "Simple", "description": ""},
        {
            "id": "software",
            "name": "Software development",
            "description": "From idea to released code, with a review before it is done.",
        },
    ]


def test_get_workflow(client: TestClient) -> None:
    workflow = client.get("/workflows/simple").json()
    assert workflow == {
        "id": "simple",
        "name": "Simple",
        "description": "",
        "stages": [
            {"id": "todo", "name": "To do", "category": "todo", "properties": {}},
            {"id": "done", "name": "Done", "category": "done", "properties": {}},
        ],
        "transitions": [
            {"from": "todo", "to": "done"},
            {"from": "done", "to": "todo"},
        ],
    }


def test_stage_order_is_kept(client: TestClient) -> None:
    stages = client.get("/workflows/software").json()["stages"]
    assert [s["id"] for s in stages] == ["backlog", "in-progress", "in-review", "done"]


def test_get_missing_workflow_is_not_found(client: TestClient) -> None:
    response = client.get("/workflows/nope")
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"


# Loading files


def test_loads_yaml_yml_and_json(tmp_path: Path) -> None:
    write(tmp_path, "a.json", MINIMAL)
    write(tmp_path, "b.yaml", json.dumps(MINIMAL))  # JSON is valid YAML
    write(tmp_path, "c.yml", "name: C\nstages:\n  - {id: x, name: X, category: todo}\n")
    write(tmp_path, "notes.txt", "not a workflow")
    workflows = load_workflows(tmp_path)
    assert list(workflows) == ["a", "b", "c"]
    assert workflows["c"].transitions == []
    assert workflows["c"].description == ""


def test_no_config_or_no_workflows_directory_means_no_workflows(tmp_path: Path) -> None:
    assert load_workflows(None) == {}
    assert load_workflows(tmp_path) == {}


def test_same_id_twice_is_an_error(tmp_path: Path) -> None:
    write(tmp_path, "dup.json", MINIMAL)
    write(tmp_path, "dup.yaml", json.dumps(MINIMAL))
    assert "workflow id dup is already defined" in load_error(tmp_path)


def test_file_name_must_be_a_valid_id(tmp_path: Path) -> None:
    write(tmp_path, "My Workflow.json", MINIMAL)
    assert "the file name is the workflow id" in load_error(tmp_path)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"colour": "red"}, "colour: Extra inputs are not permitted"),
        ({"stages": []}, "stages: List should have at least 1 item"),
        (
            {"stages": [{"id": "x", "name": "X", "category": "doing"}]},
            "stages[0].category: Input should be 'todo', 'in_progress' or 'done'",
        ),
        (
            {"transitions": [{"from": "open", "to": "nowhere"}]},
            "transitions[0]: there is no stage nowhere",
        ),
        (
            {"transitions": [{"from": "open", "to": "open"}]},
            "transitions[0]: a stage cannot transition to itself",
        ),
        (
            {"transitions": [{"from": "open", "to": "closed"}] * 2},
            "transitions[1]: duplicate transition open → closed",
        ),
        (
            {"stages": [MINIMAL["stages"][0]] * 2, "transitions": []},
            "duplicate stage ids: open",
        ),
    ],
)
def test_invalid_workflow(tmp_path: Path, change: dict, message: str) -> None:
    path = write(tmp_path, "bad.json", MINIMAL | change)
    error = load_error(tmp_path)
    assert error.startswith(f"{path}: ")
    assert message in error


def test_unreadable_file_is_an_error(tmp_path: Path) -> None:
    write(tmp_path, "broken.yaml", "name: [unclosed")
    assert "cannot read the file" in load_error(tmp_path)


def test_empty_file_is_an_error(tmp_path: Path) -> None:
    write(tmp_path, "empty.yaml", "")
    assert "file: Input should be a valid dictionary" in load_error(tmp_path)


# Stage properties


def test_stage_properties_are_returned_as_written(client: TestClient) -> None:
    stages = client.get("/workflows/software").json()["stages"]
    assert stages[2]["properties"] == {
        "prompt": "Review the branch {issue.branch}.",
        "max_reviewers": 2,
    }
    assert stages[0]["properties"] == {}


@pytest.mark.parametrize(
    ("properties", "message"),
    [
        ("{a: true}", "stages[0].properties.a: must be a string or an integer."),
        ("{a: 2.5}", "stages[0].properties.a: must be a string or an integer."),
        ("{a: [x]}", "stages[0].properties.a: must be a string or an integer."),
        ("{a: null}", "stages[0].properties.a: must be a string or an integer."),
        ("{Bad: x}", "stages[0].properties.Bad (the key): String should match"),
        ("null", "stages[0].properties: Input should be a valid dictionary"),
    ],
)
def test_bad_stage_properties(tmp_path: Path, properties: str, message: str) -> None:
    write(
        tmp_path,
        "w.yaml",
        "name: W\nstages:\n"
        f"  - {{id: a, name: A, category: todo, properties: {properties}}}\n",
    )
    assert message in load_error(tmp_path)


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (
            "name: W\nstages:\n  - {id: a, name: A, catgory: todo}\n",
            "stages[0].catgory: Extra inputs are not permitted",
        ),
        (
            "name: W\nstages:\n  - {id: a, name: A, category: todo, prompt: x}\n",
            "stages[0].prompt: Extra inputs are not permitted",
        ),
        (
            (
                "name: W\nstages:\n  - {id: a, name: A, category: todo}\n"
                "  - {id: b, name: B, category: done}\n"
                "transitions:\n  - {from: a, to: b, when: always}\n"
            ),
            "transitions[0].when: Extra inputs are not permitted",
        ),
    ],
)
def test_unknown_keys_in_stages_and_transitions(
    tmp_path: Path, content: str, message: str
) -> None:
    write(tmp_path, "w.yaml", content)
    assert message in load_error(tmp_path)
