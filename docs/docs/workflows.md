# Workflows

A workflow describes the stages an issue goes through and the transitions
allowed between them (see the [data model](data-model.md#workflow)).
Workflows are not created through the API or the frontend: they are files on
the server, which the backend reads when it starts.

## Where workflow files are read from

Workflow files live in the `workflows` directory of the config directory.
The `DOOZ_CONFIG` environment variable names the config directory:

```text
$DOOZ_CONFIG/
└── workflows/
    ├── software.yaml
    └── support.json
```

```sh
DOOZ_CONFIG=/etc/dooz uv run dooz
```

The backend loads every `*.yaml`, `*.yml` and `*.json` file in
`$DOOZ_CONFIG/workflows`; subdirectories are not searched. Without
`DOOZ_CONFIG`, the backend uses `./config` if that directory exists. The
backend repository has an example in `backend/config/workflows/software.yaml`.

If `DOOZ_CONFIG` names a directory that doesn't exist, the backend does not
start. A config directory without a `workflows` directory just means there
are no workflows.

The files are read once, at startup: restart the backend after changing
them. If any file is invalid, the backend does not start, and the error
names the file and what is wrong with it.

## The workflow id

The file name without its extension is the workflow id, e.g.
`software.yaml` defines the workflow `software`. It must be lowercase
letters, digits, `-` and `_`, at most 64 characters, starting with a letter or
digit. Two files with the same id (`software.yaml` and `software.json`) are an
error.

## File format

```yaml
name: Software development
description: From idea to released code, with a review before it is done.
stages:
  - id: backlog
    name: Backlog
    category: todo
  - id: in-progress
    name: In progress
    category: in_progress
  - id: in-review
    name: In review
    category: in_progress
    properties:
      prompt: |-
        Review the branch {issue.branch} specifically focusing
        on security, performance and maintainability.
  - id: done
    name: Done
    category: done
transitions:
  - { from: backlog, to: in-progress }
  - { from: in-progress, to: backlog }
  - { from: in-progress, to: in-review }
  - { from: in-review, to: in-progress }
  - { from: in-review, to: done }
  - { from: done, to: in-progress }
```

| Field         | Required | Description |
|---------------|----------|-------------|
| `name`        | yes      | Human-readable name, at most 200 characters |
| `description` | no       | Free text |
| `stages`      | yes      | At least one stage, in the order they are shown, e.g. as board columns |
| `transitions` | no       | The allowed moves between stages. Without any, issues cannot change stage |

Each stage has:

| Field      | Description |
|------------|-------------|
| `id`       | Identifies the stage within the workflow. Same rules as the workflow id |
| `name`     | Human-readable name, at most 100 characters |
| `category` | `todo` (work not started), `in_progress` (work going on) or `done` (work finished) |
| `properties` | Optional. Extra information about the stage; see below |

### Stage properties

`properties` maps property names to values, for clients such as add-ons
(a Doozer could read a `prompt`, for instance). Dooz doesn't interpret
them: the API returns them exactly as written, so placeholders such as
`{issue.branch}` are left for the client to fill in.

- A property name is a lowercase letter followed by up to 63 lowercase
  letters, digits, `-` and `_`.
- A value is a string or an integer. Other values (`true`, `2.5`, lists,
  maps, null) are errors, and values are never converted.

Each transition has a `from` and a `to` stage id. Transitions are one-way:
to allow moving back, add the reverse transition too.

Rules:

- Stage ids must be unique within the workflow.
- A transition must connect two different stages of the workflow.
- The same transition cannot be listed twice.
- Unknown keys are errors, in stages and transitions too, so that typos do
  not go unnoticed.

The same format in JSON:

```json
{
  "name": "Simple",
  "stages": [
    { "id": "todo", "name": "To do", "category": "todo" },
    { "id": "done", "name": "Done", "category": "done" }
  ],
  "transitions": [
    { "from": "todo", "to": "done" },
    { "from": "done", "to": "todo" }
  ]
}
```

The format is the `WorkflowDefinition` schema in the API spec
(`api/components/schemas/WorkflowDefinition.yaml`).

## API

| Request                       | Returns |
|-------------------------------|---------|
| `GET /workflows`              | All workflows (id, name, description), ordered by id |
| `GET /workflows/{workflowId}` | One workflow with its stages and transitions |
