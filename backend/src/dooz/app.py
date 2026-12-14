"""The FastAPI application."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from sqlalchemy.orm import Session, sessionmaker

from dooz.api import (
    blobs,
    comments,
    issues,
    issuetypes,
    problems,
    projects,
    workflows,
)
from dooz.blobs import Storage, max_upload_size, storage_dir
from dooz.config import config_dir
from dooz.db import database_url as default_database_url
from dooz.db import make_engine, migrate
from dooz.issues import check_issues
from dooz.issuetypes import load_issue_types
from dooz.workflows import load_workflows


def create_app(
    database_url: str | None = None,
    config: Path | None = None,
    storage: Path | None = None,
) -> FastAPI:
    """The app. config is the config directory, by default from DOOZ_CONFIG;
    storage is where uploads are kept, by default from DOOZ_STORAGE."""
    # Load the configuration first: invalid configuration stops the app.
    config = config or config_dir()
    loaded_workflows = load_workflows(config)
    loaded_issue_types = load_issue_types(config, loaded_workflows)
    engine = make_engine(database_url or default_database_url())
    blob_storage = Storage(storage or storage_dir(), max_upload_size())

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        migrate(engine)
        # Issues whose type or stage the config no longer has stop the app.
        with Session(engine) as session:
            check_issues(session, loaded_issue_types, loaded_workflows)
        yield
        engine.dispose()

    app = FastAPI(title="Dooz API", version="0.1.0", lifespan=lifespan)
    app.state.engine = engine
    app.state.session_factory = sessionmaker(engine, expire_on_commit=False)
    app.state.workflows = loaded_workflows
    app.state.issue_types = loaded_issue_types
    app.state.storage = blob_storage
    problems.install(app)
    app.include_router(projects.router)
    app.include_router(issues.router)
    app.include_router(comments.router)
    app.include_router(issuetypes.router)
    app.include_router(workflows.router)
    app.include_router(blobs.router)
    return app


app = create_app()
