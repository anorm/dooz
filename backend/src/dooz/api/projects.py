"""The /projects endpoints. See api/paths/projects*.yaml."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from dooz.api.models import FieldError, Project, ProjectCreate, ProjectUpdate
from dooz.api.problems import InvalidRequest, problem_responses
from dooz.db import ProjectRow, get_session

# ProjectUpdate fields that may be set to null.
NULLABLE = {"repository"}

router = APIRouter(prefix="/projects", tags=["Projects"])

SessionDep = Annotated[Session, Depends(get_session)]
ProjectKey = Annotated[str, Path(alias="projectKey", description="The project key.")]


def _to_model(row: ProjectRow) -> Project:
    return Project(
        key=row.key,
        name=row.name,
        description=row.description,
        repository=row.repository,
    )


def _get_row(session: Session, key: str) -> ProjectRow:
    row = session.get(ProjectRow, key)
    if row is None:
        raise HTTPException(404, f"Project {key} does not exist.")
    return row


@router.get("", operation_id="listProjects", summary="List projects")
def list_projects(session: SessionDep) -> list[Project]:
    rows = session.scalars(select(ProjectRow).order_by(ProjectRow.key))
    return [_to_model(row) for row in rows]


@router.post(
    "",
    operation_id="createProject",
    summary="Create a project",
    status_code=201,
    responses=problem_responses(400, 409, 422),
)
def create_project(
    body: ProjectCreate, session: SessionDep, response: Response
) -> Project:
    conflict = HTTPException(409, f"Project key {body.key} is already in use.")
    if session.get(ProjectRow, body.key) is not None:
        raise conflict
    row = ProjectRow(**body.model_dump())
    session.add(row)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        # Created concurrently? Anything else is a real error, not a conflict.
        if session.get(ProjectRow, body.key) is not None:
            raise conflict
        raise
    response.headers["Location"] = f"/projects/{row.key}"
    return _to_model(row)


@router.get(
    "/{projectKey}",
    operation_id="getProject",
    summary="Get a project",
    responses=problem_responses(404),
)
def get_project(project_key: ProjectKey, session: SessionDep) -> Project:
    return _to_model(_get_row(session, project_key))


@router.patch(
    "/{projectKey}",
    operation_id="updateProject",
    summary="Update a project",
    responses=problem_responses(400, 404, 422),
)
def update_project(
    project_key: ProjectKey, body: ProjectUpdate, session: SessionDep
) -> Project:
    # The spec requires at least one field and allows null only for
    # repository (to remove it); the generated model can't express either.
    changes = body.model_dump(exclude_unset=True)
    if not changes:
        raise InvalidRequest(
            [FieldError(pointer="", detail="At least one field must be given.")]
        )
    nulls = [
        name
        for name, value in changes.items()
        if value is None and name not in NULLABLE
    ]
    if nulls:
        raise InvalidRequest(
            [
                FieldError(pointer=f"/{name}", detail="Must not be null.")
                for name in nulls
            ]
        )
    row = _get_row(session, project_key)
    for name, value in changes.items():
        setattr(row, name, value)
    session.commit()
    return _to_model(row)
