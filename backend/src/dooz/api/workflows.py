"""The /workflows endpoints. See api/paths/workflows*.yaml."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Request

from dooz.api.models import Workflow, WorkflowSummary
from dooz.api.problems import problem_responses

router = APIRouter(prefix="/workflows", tags=["Workflows"])

WorkflowId = Annotated[str, Path(alias="workflowId", description="The workflow id.")]


def _workflows(request: Request) -> dict[str, Workflow]:
    return request.app.state.workflows


@router.get("", operation_id="listWorkflows", summary="List workflows")
def list_workflows(request: Request) -> list[WorkflowSummary]:
    return [
        WorkflowSummary(id=w.id, name=w.name, description=w.description)
        for w in _workflows(request).values()
    ]


@router.get(
    "/{workflowId}",
    operation_id="getWorkflow",
    summary="Get a workflow",
    responses=problem_responses(404),
)
def get_workflow(workflow_id: WorkflowId, request: Request) -> Workflow:
    workflow = _workflows(request).get(workflow_id)
    if workflow is None:
        raise HTTPException(404, f"Workflow {workflow_id} does not exist.")
    return workflow
