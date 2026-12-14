import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from dooz.app import create_app
from dooz.db import migrate

SPEC = Path(__file__).parents[1] / "openapi.bundled.yaml"
CONFIG = Path(__file__).parent / "config"


def make_app(storage: Path | None = None) -> FastAPI:
    storage = storage or Path(tempfile.mkdtemp(prefix="dooz-storage-"))
    app = create_app("sqlite://", config=CONFIG, storage=storage)
    migrate(app.state.engine)
    return app


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(make_app()) as client:
        yield client
