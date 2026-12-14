"""The issue endpoints. See api/paths/projects_{projectKey}_issues.yaml and
api/paths/issues_{issueKey}.yaml."""

import re
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request, Response
from pydantic import Field, JsonValue, StringConstraints
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from dooz.api.models import FieldError, Issue, IssueCreate, IssueType, IssueUpdate
from dooz.api.problems import InvalidRequest, problem_responses
from dooz.db import CommentRow, IssueRow, ProjectRow, get_session
from dooz.issues import value_error

router = APIRouter(tags=["Issues"])

SessionDep = Annotated[Session, Depends(get_session)]
ProjectKey = Annotated[str, Path(alias="projectKey", description="The project key.")]
IssueKey = Annotated[str, Path(alias="issueKey", description="The issue key.")]
ISSUE_KEY = re.compile(r"^([A-Z][A-Z0-9]{1,9})-([1-9][0-9]{0,9})$")

FieldIdKey = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]{0,63}$")]


# Custom field values are taken as any JSON value, so that they are never
# converted ("5" to 5, or true to 1): value_error checks their types.
class IssueCreateBody(IssueCreate):
    fields: dict[FieldIdKey, JsonValue] = Field(default_factory=dict)


class IssueUpdateBody(IssueUpdate):
    fields: dict[FieldIdKey, JsonValue] | None = None


def _issue_types(request: Request) -> dict[str, IssueType]:
    return request.app.state.issue_types


def _to_model(row: IssueRow, issue_type: IssueType) -> Issue:
    return Issue(
        key=row.key,
        project=row.project_key,
        number=row.number,
        title=row.title,
        description=row.description,
        type=row.type,
        stage=row.stage,
        fields={field_id: row.fields.get(field_id) for field_id in issue_type.fields},
        createdAt=row.created_at,
        updatedAt=row.updated_at,
    )


def _project_not_found(key: str) -> HTTPException:
    return HTTPException(404, f"Project {key} does not exist.")


def get_issue_row(session: Session, key: str) -> IssueRow:
    """The issue with this key; 404 if there is none."""
    match = ISSUE_KEY.match(key)
    row = (
        session.scalar(
            select(IssueRow).where(
                IssueRow.project_key == match[1], IssueRow.number == int(match[2])
            )
        )
        if match
        else None
    )
    if row is None:
        raise HTTPException(404, f"Issue {key} does not exist.")
    return row


def _field_errors(
    issue_type: IssueType, values: dict[str, JsonValue]
) -> list[FieldError]:
    errors = []
    for field_id, value in values.items():
        field = issue_type.fields.get(field_id)
        if field is None:
            detail = f"Issue type {issue_type.id} has no field {field_id}."
        else:
            detail = value_error(field, value)
        if detail:
            errors.append(FieldError(pointer=f"/fields/{field_id}", detail=detail))
    return errors


@router.get(
    "/projects/{projectKey}/issues",
    operation_id="listIssues",
    summary="List the issues of a project",
    responses=problem_responses(404),
)
def list_issues(
    project_key: ProjectKey, session: SessionDep, request: Request
) -> list[Issue]:
    if session.get(ProjectRow, project_key) is None:
        raise _project_not_found(project_key)
    issue_types = _issue_types(request)
    rows = session.scalars(
        select(IssueRow)
        .where(IssueRow.project_key == project_key)
        .order_by(IssueRow.number)
    )
    return [_to_model(row, issue_types[row.type]) for row in rows]


@router.post(
    "/projects/{projectKey}/issues",
    operation_id="createIssue",
    summary="Create an issue",
    status_code=201,
    responses=problem_responses(400, 404, 422),
)
def create_issue(
    project_key: ProjectKey,
    body: IssueCreateBody,
    session: SessionDep,
    request: Request,
    response: Response,
) -> Issue:
    if session.get(ProjectRow, project_key) is None:
        raise _project_not_found(project_key)
    issue_type = _issue_types(request).get(body.type)
    if issue_type is None:
        raise InvalidRequest(
            [FieldError(pointer="/type", detail=f"There is no issue type {body.type}.")]
        )
    # Fields that are left out get their default.
    values = {
        field_id: body.fields.get(field_id, field.default)
        for field_id, field in issue_type.fields.items()
    }
    unknown = {k: v for k, v in body.fields.items() if k not in issue_type.fields}
    errors = _field_errors(issue_type, {**values, **unknown})
    if errors:
        raise InvalidRequest(errors)

    # Take the project's next number in one statement, so that two issues
    # created at the same time never get the same number.
    number = session.scalar(
        update(ProjectRow)
        .where(ProjectRow.key == project_key)
        .values(next_issue_number=ProjectRow.next_issue_number + 1)
        .returning(ProjectRow.next_issue_number - 1)
    )
    workflow = request.app.state.workflows[issue_type.workflow]
    now = datetime.now(UTC)
    row = IssueRow(
        project_key=project_key,
        number=number,
        title=body.title,
        description=body.description,
        type=issue_type.id,
        stage=workflow.stages[0].id,
        fields=values,
        created_at=now,
        updated_at=now,
    )
    session.add(row)
    session.commit()
    response.headers["Location"] = f"/issues/{row.key}"
    return _to_model(row, issue_type)


@router.get(
    "/issues/{issueKey}",
    operation_id="getIssue",
    summary="Get an issue",
    responses=problem_responses(404),
)
def get_issue(issue_key: IssueKey, session: SessionDep, request: Request) -> Issue:
    row = get_issue_row(session, issue_key)
    return _to_model(row, _issue_types(request)[row.type])


@router.patch(
    "/issues/{issueKey}",
    operation_id="updateIssue",
    summary="Update an issue",
    responses=problem_responses(400, 404, 409, 422),
)
def update_issue(
    issue_key: IssueKey, body: IssueUpdateBody, session: SessionDep, request: Request
) -> Issue:
    # The spec requires at least one property and allows null only for
    # custom field values; the generated model can't express either.
    changes = body.model_dump(exclude_unset=True)
    if not changes:
        raise InvalidRequest(
            [FieldError(pointer="", detail="At least one property must be given.")]
        )
    errors = [
        FieldError(pointer=f"/{name}", detail="Must not be null.")
        for name, value in changes.items()
        if value is None
    ]
    if errors:
        raise InvalidRequest(errors)

    row = get_issue_row(session, issue_key)
    issue_type = _issue_types(request)[row.type]
    workflow = request.app.state.workflows[issue_type.workflow]
    errors = _field_errors(issue_type, changes.get("fields", {}))
    stage = changes.get("stage", row.stage)
    stage_names = {s.id: s.name for s in workflow.stages}
    if stage not in stage_names:
        errors.append(
            FieldError(
                pointer="/stage",
                detail=f"Workflow {workflow.id} has no stage {stage}.",
            )
        )
    if errors:
        raise InvalidRequest(errors)
    if stage != row.stage and not any(
        t.from_ == row.stage and t.to == stage for t in workflow.transitions
    ):
        raise HTTPException(
            409,
            f"Issue {row.key} cannot move from {stage_names[row.stage]} to "
            f"{stage_names[stage]}: workflow {workflow.id} has no such transition.",
        )

    new = {
        "title": changes.get("title", row.title),
        "description": changes.get("description", row.description),
        "stage": stage,
        # A new dict, so that SQLAlchemy sees the change to the JSON column.
        "fields": {**row.fields, **changes.get("fields", {})},
    }
    if any(getattr(row, name) != value for name, value in new.items()):
        for name, value in new.items():
            setattr(row, name, value)
        row.updated_at = datetime.now(UTC)
        session.commit()
    return _to_model(row, issue_type)


@router.delete(
    "/issues/{issueKey}",
    operation_id="deleteIssue",
    summary="Delete an issue",
    status_code=204,
    responses=problem_responses(404),
)
def delete_issue(issue_key: IssueKey, session: SessionDep) -> Response:
    # The project's issue counter is left alone, so the number isn't reused.
    row = get_issue_row(session, issue_key)
    session.execute(delete(CommentRow).where(CommentRow.issue_id == row.id))
    session.delete(row)
    session.commit()
    return Response(status_code=204)
