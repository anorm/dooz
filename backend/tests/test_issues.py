"""The issue endpoints. The test config (tests/config) has issue types bug
(workflow software, with custom fields) and chore (workflow simple, none)."""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from conftest import CONFIG
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from dooz.app import create_app
from dooz.config import ConfigError
from dooz.db import IssueRow, ProjectRow, make_engine, migrate

BUG = {
    "title": "Crash on save",
    "type": "bug",
    "fields": {"steps_to_reproduce": "Save"},
}


@pytest.fixture
def project(client: TestClient) -> str:
    response = client.post("/projects", json={"key": "DOOZ", "name": "Dooz"})
    assert response.status_code == 201, response.text
    return "DOOZ"


def create(client: TestClient, body: dict | None = None, project: str = "DOOZ") -> dict:
    response = client.post(f"/projects/{project}/issues", json=body or BUG)
    assert response.status_code == 201, response.text
    return response.json()


def problem(response, status: int) -> dict:
    assert response.status_code == status, response.text
    assert response.headers["content-type"] == "application/problem+json"
    return response.json()


def pointers(response) -> dict[str, str]:
    return {e["pointer"]: e["detail"] for e in problem(response, 422)["errors"]}


# Creating


def test_create_and_get(client: TestClient, project: str) -> None:
    response = client.post("/projects/DOOZ/issues", json=BUG)
    assert response.status_code == 201
    assert response.headers["location"] == "/issues/DOOZ-1"
    issue = response.json()
    assert issue == {
        "key": "DOOZ-1",
        "project": "DOOZ",
        "number": 1,
        "title": "Crash on save",
        "description": "",
        "type": "bug",
        "stage": "backlog",  # the first stage of the workflow
        "fields": {
            "steps_to_reproduce": "Save",
            "severity": 3,  # the default
            "triage_notes": "",  # hidden, but in the API
        },
        "createdAt": issue["createdAt"],
        "updatedAt": issue["createdAt"],
    }
    created = datetime.fromisoformat(issue["createdAt"])
    assert created.tzinfo is not None
    assert abs((datetime.now(UTC) - created).total_seconds()) < 60
    assert client.get("/issues/DOOZ-1").json() == issue


def test_numbers_count_up_per_project(client: TestClient, project: str) -> None:
    client.post("/projects", json={"key": "OTHER", "name": "Other"})
    chore = {"title": "Tidy", "type": "chore"}
    assert create(client, chore)["key"] == "DOOZ-1"
    assert create(client, chore)["key"] == "DOOZ-2"
    assert create(client, chore, project="OTHER")["key"] == "OTHER-1"
    assert create(client, chore)["key"] == "DOOZ-3"


def test_list_is_ordered_by_number(client: TestClient, project: str) -> None:
    for title in ["One", "Two", "Three"]:
        create(client, {"title": title, "type": "chore"})
    issues = client.get("/projects/DOOZ/issues").json()
    assert [(i["key"], i["title"]) for i in issues] == [
        ("DOOZ-1", "One"),
        ("DOOZ-2", "Two"),
        ("DOOZ-3", "Three"),
    ]


def test_list_of_missing_project_is_not_found(client: TestClient) -> None:
    problem(client.get("/projects/NOPE/issues"), 404)


def test_create_in_missing_project_is_not_found(client: TestClient) -> None:
    problem(client.post("/projects/NOPE/issues", json=BUG), 404)


def test_unknown_type(client: TestClient, project: str) -> None:
    response = client.post("/projects/DOOZ/issues", json={"title": "X", "type": "epic"})
    assert pointers(response) == {"/type": "There is no issue type epic."}


def test_required_field_must_have_a_value(client: TestClient, project: str) -> None:
    response = client.post("/projects/DOOZ/issues", json={"title": "X", "type": "bug"})
    assert pointers(response) == {
        "/fields/steps_to_reproduce": "The field is required, so it must have a value."
    }


def test_explicit_null_means_no_value_not_the_default(
    client: TestClient, project: str
) -> None:
    body = BUG | {"fields": BUG["fields"] | {"severity": None}}
    assert create(client, body)["fields"]["severity"] is None


@pytest.mark.parametrize(
    ("values", "errors"),
    [
        ({"severity": "5"}, {"/fields/severity": "Must be an integer."}),
        ({"severity": True}, {"/fields/severity": "Must be an integer."}),
        ({"severity": 2.5}, {"/fields/severity": "Must be an integer."}),
        ({"triage_notes": 5}, {"/fields/triage_notes": "Must be a string."}),
        ({"colour": "red"}, {"/fields/colour": "Issue type bug has no field colour."}),
    ],
)
def test_bad_field_values(
    client: TestClient, project: str, values: dict, errors: dict
) -> None:
    body = BUG | {"fields": BUG["fields"] | values}
    assert pointers(client.post("/projects/DOOZ/issues", json=body)) == errors


def test_unknown_property_is_invalid(client: TestClient, project: str) -> None:
    body = BUG | {"stage": "done"}  # the first stage is not chosen
    problem(client.post("/projects/DOOZ/issues", json=body), 422)


def test_get_missing_issue_is_not_found(client: TestClient, project: str) -> None:
    assert problem(client.get("/issues/DOOZ-1"), 404)["detail"] == (
        "Issue DOOZ-1 does not exist."
    )
    problem(client.get("/issues/not-a-key"), 404)


# Updating


def test_update_title_description_and_fields(client: TestClient, project: str) -> None:
    created = create(client)
    response = client.patch(
        "/issues/DOOZ-1",
        json={"title": "New", "description": "More", "fields": {"severity": 5}},
    )
    assert response.status_code == 200, response.text
    issue = response.json()
    assert (issue["title"], issue["description"]) == ("New", "More")
    # Only the fields listed change.
    assert issue["fields"] == created["fields"] | {"severity": 5}
    when = datetime.fromisoformat
    assert when(issue["updatedAt"]) > when(created["updatedAt"])
    assert issue["createdAt"] == created["createdAt"]


def test_update_without_change_keeps_updated_at(
    client: TestClient, project: str
) -> None:
    created = create(client)
    issue = client.patch("/issues/DOOZ-1", json={"title": created["title"]}).json()
    assert issue["updatedAt"] == created["updatedAt"]


def test_null_removes_a_field_value(client: TestClient, project: str) -> None:
    create(client)
    response = client.patch("/issues/DOOZ-1", json={"fields": {"severity": None}})
    assert response.json()["fields"]["severity"] is None


def test_null_on_required_field_is_invalid(client: TestClient, project: str) -> None:
    create(client)
    response = client.patch(
        "/issues/DOOZ-1", json={"fields": {"steps_to_reproduce": None}}
    )
    assert "/fields/steps_to_reproduce" in pointers(response)


@pytest.mark.parametrize(
    "body", [{}, {"title": None}, {"stage": None}, {"fields": None}]
)
def test_empty_or_null_update_is_invalid(
    client: TestClient, project: str, body: dict
) -> None:
    create(client)
    problem(client.patch("/issues/DOOZ-1", json=body), 422)


@pytest.mark.parametrize("body", [{"type": "chore"}, {"project": "X"}, {"key": "X-1"}])
def test_type_project_and_key_cannot_change(
    client: TestClient, project: str, body: dict
) -> None:
    create(client)
    problem(client.patch("/issues/DOOZ-1", json=body), 422)


def test_update_missing_issue_is_not_found(client: TestClient, project: str) -> None:
    problem(client.patch("/issues/DOOZ-9", json={"title": "X"}), 404)


# Moving between stages


def test_move_along_transitions(client: TestClient, project: str) -> None:
    create(client)
    for stage in ["in-progress", "in-review", "done", "in-progress"]:
        response = client.patch("/issues/DOOZ-1", json={"stage": stage})
        assert response.status_code == 200, response.text
        assert response.json()["stage"] == stage


def test_move_without_transition_is_conflict(client: TestClient, project: str) -> None:
    create(client)
    response = client.patch("/issues/DOOZ-1", json={"stage": "done"})
    assert problem(response, 409)["detail"] == (
        "Issue DOOZ-1 cannot move from Backlog to Done: "
        "workflow software has no such transition."
    )
    assert client.get("/issues/DOOZ-1").json()["stage"] == "backlog"


def test_conflicting_move_changes_nothing(client: TestClient, project: str) -> None:
    create(client)
    problem(client.patch("/issues/DOOZ-1", json={"stage": "done", "title": "X"}), 409)
    assert client.get("/issues/DOOZ-1").json()["title"] == BUG["title"]


def test_move_to_unknown_stage_is_invalid(client: TestClient, project: str) -> None:
    create(client)
    response = client.patch("/issues/DOOZ-1", json={"stage": "todo"})
    assert pointers(response) == {"/stage": "Workflow software has no stage todo."}


def test_move_to_current_stage_is_no_change(client: TestClient, project: str) -> None:
    created = create(client)
    issue = client.patch("/issues/DOOZ-1", json={"stage": "backlog"}).json()
    assert issue["updatedAt"] == created["updatedAt"]


# Deleting


def test_delete(client: TestClient, project: str) -> None:
    create(client)
    create(client)
    response = client.delete("/issues/DOOZ-1")
    assert response.status_code == 204
    assert response.content == b""
    problem(client.get("/issues/DOOZ-1"), 404)
    assert [i["key"] for i in client.get("/projects/DOOZ/issues").json()] == ["DOOZ-2"]


def test_numbers_are_not_reused_after_delete(client: TestClient, project: str) -> None:
    create(client)
    client.delete("/issues/DOOZ-1")
    assert create(client)["key"] == "DOOZ-2"


def test_delete_missing_issue_is_not_found(client: TestClient, project: str) -> None:
    problem(client.delete("/issues/DOOZ-1"), 404)
    problem(client.delete("/issues/not-a-key"), 404)


# The stored issues against the config


def store_issue(tmp_path: Path, **values) -> str:
    """A database with one issue in it, written directly."""
    url = f"sqlite:///{tmp_path / 'dooz.db'}"
    engine = make_engine(url)
    migrate(engine)
    now = datetime.now(UTC)
    with Session(engine) as session:
        session.add(ProjectRow(key="DOOZ", name="Dooz"))
        session.add(
            IssueRow(
                project_key="DOOZ",
                number=1,
                title="X",
                created_at=now,
                updated_at=now,
                **({"type": "chore", "stage": "todo", "fields": {}} | values),
            )
        )
        session.commit()
    engine.dispose()
    return url


def start(url: str) -> None:
    with TestClient(create_app(url, config=CONFIG)):
        pass


def test_matching_issues_start_fine(tmp_path: Path) -> None:
    start(store_issue(tmp_path))


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ({"type": "epic"}, "DOOZ-1: there is no issue type epic."),
        (
            {"stage": "gone"},
            "DOOZ-1: workflow simple of issue type chore has no stage gone.",
        ),
        (
            {"type": "bug", "stage": "backlog", "fields": {"severity": "high"}},
            "DOOZ-1: fields.severity: Must be an integer.",
        ),
    ],
)
def test_issues_not_matching_the_config_stop_the_app(
    tmp_path: Path, values: dict, message: str
) -> None:
    with pytest.raises(ConfigError, match=message):
        start(store_issue(tmp_path, **values))


def test_values_of_removed_fields_are_kept_but_not_shown(tmp_path: Path) -> None:
    url = store_issue(tmp_path, fields={"old_field": "kept"})
    with TestClient(create_app(url, config=CONFIG)) as client:
        assert client.get("/issues/DOOZ-1").json()["fields"] == {}
        client.patch("/issues/DOOZ-1", json={"title": "Changed"})
    with Session(make_engine(url)) as session:
        assert session.get(IssueRow, 1).fields == {"old_field": "kept"}


def test_newly_required_field_without_value_is_allowed(tmp_path: Path) -> None:
    # The bug type's steps_to_reproduce is required; the stored issue has no
    # value, as if the field became required after it was created.
    start(store_issue(tmp_path, type="bug", stage="backlog", fields={}))
