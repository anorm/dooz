from fastapi.testclient import TestClient

DOOZ = {
    "key": "DOOZ",
    "name": "Dooz",
    "description": "Issue tracker",
    "repository": "https://github.com/example/dooz.git",
}


def create(client: TestClient, **overrides: str | None) -> dict:
    response = client.post("/projects", json=DOOZ | overrides)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_and_get(client: TestClient) -> None:
    response = client.post("/projects", json=DOOZ)
    assert response.status_code == 201
    assert response.headers["location"] == "/projects/DOOZ"
    assert response.json() == DOOZ
    assert client.get("/projects/DOOZ").json() == DOOZ


def test_description_defaults_to_empty(client: TestClient) -> None:
    body = {k: v for k, v in DOOZ.items() if k != "description"}
    assert client.post("/projects", json=body).json()["description"] == ""


def test_list_is_ordered_by_key(client: TestClient) -> None:
    create(client, key="ZED")
    create(client, key="ABC")
    assert [p["key"] for p in client.get("/projects").json()] == ["ABC", "ZED"]


def test_duplicate_key_is_conflict(client: TestClient) -> None:
    create(client)
    response = client.post("/projects", json=DOOZ)
    assert response.status_code == 409
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["status"] == 409


def test_invalid_key_is_validation_problem(client: TestClient) -> None:
    response = client.post("/projects", json=DOOZ | {"key": "dooz"})
    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    assert [e["pointer"] for e in response.json()["errors"]] == ["/key"]


def test_unknown_field_is_rejected(client: TestClient) -> None:
    response = client.post("/projects", json=DOOZ | {"owner": "me"})
    assert response.status_code == 422


def test_get_missing_is_not_found(client: TestClient) -> None:
    response = client.get("/projects/NOPE")
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"


def test_update_changes_only_given_fields(client: TestClient) -> None:
    create(client)
    response = client.patch("/projects/DOOZ", json={"name": "Dooz 2"})
    assert response.status_code == 200
    assert response.json() == DOOZ | {"name": "Dooz 2"}
    assert client.get("/projects/DOOZ").json()["name"] == "Dooz 2"


def test_update_cannot_change_key(client: TestClient) -> None:
    create(client)
    response = client.patch("/projects/DOOZ", json={"key": "OTHER"})
    assert response.status_code == 422


def test_update_rejects_empty_body(client: TestClient) -> None:
    create(client)
    assert client.patch("/projects/DOOZ", json={}).status_code == 422


def test_update_rejects_null(client: TestClient) -> None:
    create(client)
    response = client.patch("/projects/DOOZ", json={"name": None})
    assert response.status_code == 422
    assert [e["pointer"] for e in response.json()["errors"]] == ["/name"]


def test_update_missing_is_not_found(client: TestClient) -> None:
    assert client.patch("/projects/NOPE", json={"name": "x"}).status_code == 404


def test_repository_is_optional(client: TestClient) -> None:
    body = {"key": "NOREPO", "name": "No repository"}
    response = client.post("/projects", json=body)
    assert response.status_code == 201
    assert response.json()["repository"] is None
    assert client.get("/projects/NOREPO").json()["repository"] is None


def test_repository_can_be_null_on_create(client: TestClient) -> None:
    assert create(client, repository=None)["repository"] is None


def test_repository_must_not_be_empty(client: TestClient) -> None:
    response = client.post("/projects", json=DOOZ | {"repository": ""})
    assert response.status_code == 422
    assert [e["pointer"] for e in response.json()["errors"]] == ["/repository"]


def test_update_null_removes_repository(client: TestClient) -> None:
    create(client)
    response = client.patch("/projects/DOOZ", json={"repository": None})
    assert response.status_code == 200
    assert response.json() == DOOZ | {"repository": None}


def test_update_sets_repository(client: TestClient) -> None:
    create(client, repository=None)
    url = "https://github.com/example/new.git"
    response = client.patch("/projects/DOOZ", json={"repository": url})
    assert response.json()["repository"] == url
