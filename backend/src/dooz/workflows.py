"""Workflows, loaded from YAML and JSON files.

Every *.yaml, *.yml and *.json file in the workflows directory of the config
directory (see dooz.config) defines one workflow. The file name without the
extension is the workflow id.
"""

from collections import Counter
from pathlib import Path
from typing import Annotated

from pydantic import ConfigDict, Field, JsonValue, StringConstraints

from dooz.api.models import Stage, Transition, Workflow, WorkflowDefinition
from dooz.config import ConfigError, load_files

PropertyName = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]{0,63}$")]


class StageFile(Stage):
    """A stage in a workflow file. Unknown keys are mistakes."""

    model_config = ConfigDict(extra="forbid")

    # Any value, never converted (true is not 1): _check_properties checks
    # the types, with a clearer message.
    properties: dict[PropertyName, JsonValue] = Field(default_factory=dict)


class TransitionFile(Transition):
    """A transition in a workflow file. Unknown keys are mistakes."""

    model_config = ConfigDict(extra="forbid")


class WorkflowFile(WorkflowDefinition):
    """The content of a workflow file. Unknown keys are mistakes."""

    model_config = ConfigDict(extra="forbid")

    stages: Annotated[list[StageFile], Field(min_length=1)]
    transitions: list[TransitionFile] = Field(default_factory=list)


class WorkflowError(ConfigError):
    """A workflow file that can't be loaded."""


def load_workflows(config: Path | None) -> dict[str, Workflow]:
    """Loads every workflow in <config>/workflows, ordered by id.

    No config directory, or no workflows directory in it, means no workflows.
    Raises WorkflowError for the first problem found, naming the file.
    """
    files = load_files(
        config and config / "workflows", WorkflowFile, "workflow", WorkflowError
    )
    workflows = {}
    for id, (path, definition) in files.items():
        _check_graph(path, definition)
        _check_properties(path, definition)
        workflows[id] = Workflow(id=id, **definition.model_dump(by_alias=True))
    return workflows


def _check_graph(path: Path, definition: WorkflowDefinition) -> None:
    stage_ids = [stage.id for stage in definition.stages]
    duplicates = sorted(id for id, n in Counter(stage_ids).items() if n > 1)
    if duplicates:
        raise WorkflowError(f"{path}: duplicate stage ids: {', '.join(duplicates)}.")
    known = set(stage_ids)
    seen = set()
    for i, transition in enumerate(definition.transitions):
        where = f"{path}: transitions[{i}]"
        for end in (transition.from_, transition.to):
            if end not in known:
                raise WorkflowError(f"{where}: there is no stage {end}.")
        if transition.from_ == transition.to:
            raise WorkflowError(f"{where}: a stage cannot transition to itself.")
        if (transition.from_, transition.to) in seen:
            raise WorkflowError(
                f"{where}: duplicate transition {transition.from_} → {transition.to}."
            )
        seen.add((transition.from_, transition.to))


def _check_properties(path: Path, definition: WorkflowFile) -> None:
    for i, stage in enumerate(definition.stages):
        for name, value in stage.properties.items():
            if type(value) not in (str, int):
                raise WorkflowError(
                    f"{path}: stages[{i}].properties.{name}: must be a string or "
                    "an integer."
                )
