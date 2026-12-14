"""The /issuetypes endpoints. See api/paths/issuetypes*.yaml."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Request

from dooz.api.models import IssueType
from dooz.api.problems import problem_responses

router = APIRouter(prefix="/issuetypes", tags=["Issue types"])

IssueTypeId = Annotated[
    str, Path(alias="issueTypeId", description="The issue type id.")
]


def _issue_types(request: Request) -> dict[str, IssueType]:
    return request.app.state.issue_types


@router.get("", operation_id="listIssueTypes", summary="List issue types")
def list_issue_types(request: Request) -> list[IssueType]:
    return list(_issue_types(request).values())


@router.get(
    "/{issueTypeId}",
    operation_id="getIssueType",
    summary="Get an issue type",
    responses=problem_responses(404),
)
def get_issue_type(issue_type_id: IssueTypeId, request: Request) -> IssueType:
    issue_type = _issue_types(request).get(issue_type_id)
    if issue_type is None:
        raise HTTPException(404, f"Issue type {issue_type_id} does not exist.")
    return issue_type
