"""Issue types, loaded from YAML and JSON files.

Every *.yaml, *.yml and *.json file in the issuetypes directory of the config
directory (see dooz.config) defines one issue type. The file name without the
extension is the issue type id.
"""

from pathlib import Path
from typing import Annotated

from pydantic import ConfigDict, Field, JsonValue, StringConstraints

from dooz.api.models import (
    CustomField,
    CustomFieldDefinition,
    CustomFieldType,
    IssueType,
    IssueTypeDefinition,
    Workflow,
)
from dooz.config import ConfigError, load_files

FieldId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]{0,63}$")]


class CustomFieldFile(CustomFieldDefinition):
    """A custom field in an issue type file. Unknown keys are mistakes."""

    model_config = ConfigDict(extra="forbid")

    # Any value, never converted ("5" stays a string, true is not 1):
    # _check_default compares it with the type, with a clearer message.
    default: JsonValue = None


class IssueTypeFile(IssueTypeDefinition):
    """The content of an issue type file. Unknown keys are mistakes."""

    model_config = ConfigDict(extra="forbid")

    # A null `fields:` (an empty YAML key) is a mistake too, not "no fields".
    fields: dict[FieldId, CustomFieldFile] = Field(default_factory=dict)


class IssueTypeError(ConfigError):
    """An issue type file that can't be loaded."""


def load_issue_types(
    config: Path | None, workflows: dict[str, Workflow]
) -> dict[str, IssueType]:
    """Loads every issue type in <config>/issuetypes, ordered by id.

    Each must follow one of the workflows. No config directory, or no
    issuetypes directory in it, means no issue types. Raises IssueTypeError
    for the first problem found, naming the file.
    """
    files = load_files(
        config and config / "issuetypes", IssueTypeFile, "issue type", IssueTypeError
    )
    issue_types = {}
    for id, (path, definition) in files.items():
        if definition.workflow not in workflows:
            raise IssueTypeError(
                f"{path}: workflow: there is no workflow {definition.workflow}."
            )
        for field_id, field in definition.fields.items():
            _check_default(path, field_id, field)
        issue_types[id] = IssueType(
            id=id,
            name=definition.name,
            description=definition.description,
            workflow=definition.workflow,
            fields={
                field_id: CustomField(
                    name=field.name or default_name(field_id),
                    type=field.type,
                    required=field.required,
                    default=field.default,
                    hidden=field.hidden,
                )
                for field_id, field in definition.fields.items()
            },
        )
    return issue_types


VALUE_TYPES = {CustomFieldType.str: str, CustomFieldType.int: int}
VALUE_DESCRIPTIONS = {
    CustomFieldType.str: "a string",
    CustomFieldType.int: "an integer",
}


def _check_default(path: Path, field_id: str, field: CustomFieldFile) -> None:
    if field.default is None:
        return
    field_type = CustomFieldType(field.type)
    if type(field.default) is not VALUE_TYPES[field_type]:
        raise IssueTypeError(
            f"{path}: fields.{field_id}.default: the field's type is "
            f"{field_type.value}, so the default must be "
            f"{VALUE_DESCRIPTIONS[field_type]}."
        )


def default_name(field_id: str) -> str:
    """The name of a field without one: steps_to_reproduce → Steps to reproduce."""
    words = field_id.replace("_", " ").replace("-", " ").split()
    return " ".join(words).capitalize()
