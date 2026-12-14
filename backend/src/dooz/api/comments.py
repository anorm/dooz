"""The comment endpoints. See api/paths/issues_{issueKey}_comments.yaml and
api/paths/comments_{commentId}.yaml."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from dooz.api.author import Author
from dooz.api.issues import IssueKey, get_issue_row
from dooz.api.models import Comment, CommentCreate, CommentUpdate
from dooz.api.problems import problem_responses
from dooz.db import CommentRow, IssueRow, get_session

router = APIRouter(tags=["Comments"])

SessionDep = Annotated[Session, Depends(get_session)]
# Text, not int: an id that isn't a number is a 404, as an invalid issue key is.
CommentId = Annotated[str, Path(alias="commentId", description="The comment id.")]


def _to_model(row: CommentRow, issue_key: str) -> Comment:
    return Comment(
        id=row.id,
        issue=issue_key,
        author=row.author,
        body=row.body,
        createdAt=row.created_at,
        updatedAt=row.updated_at,
    )


def _get_row(session: Session, comment_id: str) -> tuple[CommentRow, str]:
    """The comment and its issue's key."""
    # Ids are positive and fit in SQLite's 64-bit integers; others can't exist.
    valid = (
        comment_id.isascii() and comment_id.isdigit() and 1 <= int(comment_id) < 2**63
    )
    found = (
        session.execute(
            select(CommentRow, IssueRow)
            .join(IssueRow, CommentRow.issue_id == IssueRow.id)
            .where(CommentRow.id == int(comment_id))
        ).first()
        if valid
        else None
    )
    if found is None:
        raise HTTPException(404, f"Comment {comment_id} does not exist.")
    comment, issue = found
    return comment, issue.key


@router.get(
    "/issues/{issueKey}/comments",
    operation_id="listComments",
    summary="List the comments on an issue",
    responses=problem_responses(404),
)
def list_comments(issue_key: IssueKey, session: SessionDep) -> list[Comment]:
    issue = get_issue_row(session, issue_key)
    rows = session.scalars(
        select(CommentRow)
        .where(CommentRow.issue_id == issue.id)
        .order_by(CommentRow.id)
    )
    return [_to_model(row, issue.key) for row in rows]


@router.post(
    "/issues/{issueKey}/comments",
    operation_id="createComment",
    summary="Comment on an issue",
    status_code=201,
    responses=problem_responses(400, 401, 404, 422),
)
def create_comment(
    issue_key: IssueKey,
    body: CommentCreate,
    author: Author,
    session: SessionDep,
    response: Response,
) -> Comment:
    issue = get_issue_row(session, issue_key)
    now = datetime.now(UTC)
    row = CommentRow(
        issue_id=issue.id,
        author=author,
        body=body.body,
        created_at=now,
        updated_at=now,
    )
    session.add(row)
    session.commit()
    response.headers["Location"] = f"/comments/{row.id}"
    return _to_model(row, issue.key)


@router.get(
    "/comments/{commentId}",
    operation_id="getComment",
    summary="Get a comment",
    responses=problem_responses(404),
)
def get_comment(comment_id: CommentId, session: SessionDep) -> Comment:
    return _to_model(*_get_row(session, comment_id))


@router.patch(
    "/comments/{commentId}",
    operation_id="updateComment",
    summary="Edit a comment",
    responses=problem_responses(400, 404, 422),
)
def update_comment(
    comment_id: CommentId, body: CommentUpdate, session: SessionDep
) -> Comment:
    row, issue_key = _get_row(session, comment_id)
    # Saving the same text doesn't count as an edit.
    if body.body != row.body:
        row.body = body.body
        row.updated_at = datetime.now(UTC)
        session.commit()
    return _to_model(row, issue_key)


@router.delete(
    "/comments/{commentId}",
    operation_id="deleteComment",
    summary="Delete a comment",
    status_code=204,
    responses=problem_responses(404),
)
def delete_comment(comment_id: CommentId, session: SessionDep) -> Response:
    row, _ = _get_row(session, comment_id)
    session.delete(row)
    session.commit()
    return Response(status_code=204)
