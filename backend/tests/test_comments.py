"""The comment endpoints. The author of a new comment comes from the
dooz_author cookie (see dooz.api.author)."""

from datetime import datetime
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient
from test_issues import create, pointers, problem


@pytest.fixture
def issue(client: TestClient) -> str:
    client.post("/projects", json={"key": "DOOZ", "name": "Dooz"})
    return create(client)["key"]


def as_author(name: str) -> dict[str, str]:
    """The headers for a request made by name."""
    return {"Cookie": f"dooz_author={quote(name)}"}


ADA = as_author("Ada")


def comment(
    client: TestClient, issue: str, body: str = "Looks good", author: str = "Ada"
):
    response = client.post(
        f"/issues/{issue}/comments", json={"body": body}, headers=as_author(author)
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_create_and_get(client: TestClient, issue: str) -> None:
    response = client.post(
        f"/issues/{issue}/comments", json={"body": "**Reproduced.**"}, headers=ADA
    )
    assert response.status_code == 201
    created = response.json()
    assert created["issue"] == "DOOZ-1"
    assert created["author"] == "Ada"
    assert created["body"] == "**Reproduced.**"
    assert created["createdAt"] == created["updatedAt"]
    assert response.headers["location"] == f"/comments/{created['id']}"
    assert client.get(f"/comments/{created['id']}").json() == created


def test_list_oldest_first(client: TestClient, issue: str) -> None:
    first = comment(client, issue, "One")
    second = comment(client, issue, "Two", author="A Doozer")
    other = create(client)["key"]
    comment(client, other, "Elsewhere")
    assert client.get(f"/issues/{issue}/comments").json() == [first, second]


def test_list_for_issue_without_comments(client: TestClient, issue: str) -> None:
    assert client.get(f"/issues/{issue}/comments").json() == []


def test_issue_must_exist(client: TestClient, issue: str) -> None:
    problem(client.get("/issues/DOOZ-9/comments"), 404)
    problem(
        client.post("/issues/DOOZ-9/comments", json={"body": "x"}, headers=ADA), 404
    )
    problem(client.get("/issues/not-a-key/comments"), 404)


@pytest.mark.parametrize(
    ("body", "pointer"),
    [
        ({"body": ""}, "/body"),
        ({"body": " \n\t "}, "/body"),
        ({"body": "\u0085\ufeff"}, "/body"),
        ({"body": "x" * 100_001}, "/body"),
        ({}, "/body"),
        # The author comes from the cookie, not the body.
        ({"body": "x", "author": "Eve"}, "/author"),
        ({"body": "x", "issue": "DOOZ-2"}, "/issue"),
    ],
)
def test_create_invalid(
    client: TestClient, issue: str, body: dict, pointer: str
) -> None:
    response = client.post(f"/issues/{issue}/comments", json=body, headers=ADA)
    assert pointer in pointers(response)


# The author cookie


@pytest.mark.parametrize(
    ("encoded", "name"),
    [
        ("Ada", "Ada"),
        ("%C3%85se%20%C3%98deg%C3%A5rd", "Åse Ødegård"),
        ("Doozer%207%20%F0%9F%A4%96", "Doozer 7 🤖"),
        ("A" * 100, "A" * 100),
    ],
)
def test_author_from_the_cookie(
    client: TestClient, issue: str, encoded: str, name: str
) -> None:
    response = client.post(
        f"/issues/{issue}/comments",
        json={"body": "x"},
        headers={"Cookie": f"dooz_author={encoded}"},
    )
    assert response.status_code == 201, response.text
    assert response.json()["author"] == name


def test_author_cookie_is_required(client: TestClient, issue: str) -> None:
    response = client.post(f"/issues/{issue}/comments", json={"body": "x"})
    assert problem(response, 401)["detail"] == (
        "Who are you? Set your name in the dooz_author cookie."
    )
    assert client.get(f"/issues/{issue}/comments").json() == []


@pytest.mark.parametrize(
    "encoded",
    ["", "%20%20", "%C2%85", "A" * 101, "%FF%FE", "%E2%80"],
)
def test_invalid_author_cookie(client: TestClient, issue: str, encoded: str) -> None:
    response = client.post(
        f"/issues/{issue}/comments",
        json={"body": "x"},
        headers={"Cookie": f"dooz_author={encoded}"},
    )
    problem(response, 401)


def test_edit(client: TestClient, issue: str) -> None:
    created = comment(client, issue, "Frist")
    response = client.patch(f"/comments/{created['id']}", json={"body": "First"})
    assert response.status_code == 200
    edited = response.json()
    assert edited["body"] == "First"
    assert edited["author"] == "Ada"
    assert edited["createdAt"] == created["createdAt"]
    assert datetime.fromisoformat(edited["updatedAt"]) > datetime.fromisoformat(
        created["updatedAt"]
    )
    assert client.get(f"/comments/{created['id']}").json() == edited


def test_saving_the_same_body_is_not_an_edit(client: TestClient, issue: str) -> None:
    created = comment(client, issue)
    edited = client.patch(f"/comments/{created['id']}", json={"body": created["body"]})
    assert edited.json()["updatedAt"] == created["updatedAt"]


@pytest.mark.parametrize(
    ("body", "pointer"),
    [
        ({}, "/body"),
        ({"body": "  "}, "/body"),
        ({"body": None}, "/body"),
        ({"body": "x", "author": "Eve"}, "/author"),
    ],
)
def test_edit_invalid(client: TestClient, issue: str, body: dict, pointer: str) -> None:
    created = comment(client, issue)
    assert pointer in pointers(client.patch(f"/comments/{created['id']}", json=body))


def test_delete(client: TestClient, issue: str) -> None:
    first = comment(client, issue, "One")
    second = comment(client, issue, "Two")
    response = client.delete(f"/comments/{first['id']}")
    assert response.status_code == 204
    assert response.content == b""
    problem(client.get(f"/comments/{first['id']}"), 404)
    assert client.get(f"/issues/{issue}/comments").json() == [second]


@pytest.mark.parametrize("comment_id", ["999", "0", "-1", "abc", "1.5", "9" * 30, "١"])
def test_unknown_comment(client: TestClient, issue: str, comment_id: str) -> None:
    detail = problem(client.get(f"/comments/{comment_id}"), 404)["detail"]
    assert detail == f"Comment {comment_id} does not exist."
    problem(client.patch(f"/comments/{comment_id}", json={"body": "x"}), 404)
    problem(client.delete(f"/comments/{comment_id}"), 404)


def test_deleting_an_issue_deletes_its_comments(client: TestClient, issue: str) -> None:
    gone = comment(client, issue)
    other = create(client)["key"]
    kept = comment(client, other)
    client.delete(f"/issues/{issue}")
    problem(client.get(f"/comments/{gone['id']}"), 404)
    assert client.get(f"/comments/{kept['id']}").json() == kept
