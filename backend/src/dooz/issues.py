"""Rules for issues that don't depend on the API: custom field values, and
checking the stored issues against the config at startup."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from dooz.api.models import CustomField, IssueType, Workflow
from dooz.config import ConfigError
from dooz.db import IssueRow

# How many problems the startup check lists before summarizing the rest.
MAX_REPORTED = 10


def value_error(field: CustomField, value: object) -> str | None:
    """Why value can't be the value of field, or None if it can.

    Values are never converted: "5" is not an integer, and true is not 1.
    """
    if value is None:
        return (
            "The field is required, so it must have a value."
            if field.required
            else None
        )
    if field.type == "str" and type(value) is not str:
        return "Must be a string."
    if field.type == "int" and type(value) is not int:
        return "Must be an integer."
    return None


def check_issues(
    session: Session, issue_types: dict[str, IssueType], workflows: dict[str, Workflow]
) -> None:
    """Raises ConfigError if any stored issue doesn't fit the config.

    An issue must have a known type and be in a stage of that type's
    workflow, and its values of the type's custom fields must have the
    right type. Values of fields that the type no longer has are ignored.
    """
    problems = []
    for row in session.scalars(select(IssueRow).order_by(IssueRow.id)):
        issue_type = issue_types.get(row.type)
        if issue_type is None:
            problems.append(f"{row.key}: there is no issue type {row.type}.")
            continue
        workflow = workflows[issue_type.workflow]
        if row.stage not in {stage.id for stage in workflow.stages}:
            problems.append(
                f"{row.key}: workflow {workflow.id} of issue type {row.type} "
                f"has no stage {row.stage}."
            )
        for field_id, field in issue_type.fields.items():
            value = row.fields.get(field_id)
            # Missing values of required fields are allowed: the field may
            # have become required after the issue was created.
            if value is not None and (error := value_error(field, value)):
                problems.append(f"{row.key}: fields.{field_id}: {error}")
    if problems:
        listed = "\n  ".join(problems[:MAX_REPORTED])
        more = len(problems) - MAX_REPORTED
        raise ConfigError(
            "Stored issues don't match the config. Change the config or the "
            f"issues:\n  {listed}" + (f"\n  …and {more} more." if more > 0 else "")
        )
