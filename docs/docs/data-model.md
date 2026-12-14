# Conceptual data model

The conceptual data model describes the Dooz concepts. It is not a technical
database description but a mental model of functionality. All surfaces will
be modeled using this. This includes API, frontend, functional documentation
and so on.

## Agents

Dooz is built to let people work together with a horde of AI agents, called
*Doozers*. Some stages in a workflow are performed by humans and others by
Doozers. Comments, images and attachments are how humans and Doozers
communicate about an issue.

Dooz itself does not know about agents. Doozers are a separate add-on that
works through the Dooz API, the same way any other client does. Dooz must
therefore be fully usable without agents, and the model contains no
agent-specific concepts.

## Overview

```mermaid
classDiagram
    Project --> Issue : has
    Issue --> IssueType : has type
    IssueType --> Workflow : follows
    IssueType --> CustomField : defines
    Workflow --> Stage : has
    Stage --> Stage : can transition to
    Issue --> Stage : is in
    Issue --> User : assigned to
    Issue --> User : reported by
    Issue --> Comment : has
    Issue --> Attachment : has
    Issue --> Label : tagged with
    Issue --> Issue : can relate to
    Issue --> CustomField : has value for
    Issue --> ActivityEntry : history
    Comment --> User : written by
    ActivityEntry --> User : performed by
```

Global concepts (shared by all projects): **IssueType**, **Workflow**,
**Stage**, **CustomField** and **User**.

Hard-coded concepts (part of Dooz itself, not configurable): **relation
types**, **stage categories**.

## Project

A project is a software project whose code lives in a single git repository.

| Attribute      | Description                                          |
|----------------|------------------------------------------------------|
| Key            | Short uppercase identifier, used as issue key prefix |
| Name           | Human-readable name                                  |
| Description    | Free text                                            |
| Repository     | The git repository the project corresponds to. Optional |

Rules:

- A project has at most one git repository. The repository can be added,
  changed or removed later.
- Projects cannot be nested, archived or moved.
- All users can see all projects. Project membership and roles may come later.

## Issue

An issue is a unit of work in a project.

| Attribute      | Description                                               |
|----------------|-----------------------------------------------------------|
| Key            | Unique human-readable id: `<project key>-<number>`, e.g. `DOOZ-42` |
| Title          | Short summary                                             |
| Description    | Markdown, with images and videos (see [Images and videos](images-and-videos.md)) |
| Type           | The issue type. Decides the workflow and the custom fields |
| Stage          | The stage the issue is currently in                       |
| Reporter       | The user who created the issue                            |
| Assignee       | The user working on the issue. Zero or one                |
| Priority       | How important the issue is                                |
| Labels         | Zero or more labels                                       |
| Created at     | When the issue was created                                |
| Updated at     | When the issue was last changed                           |

Rules:

- An issue belongs to exactly one project and can never be moved to
  another project.
- An issue has at most one assignee.
- An issue is always in exactly one stage, and that stage belongs to the
  workflow of the issue's type.
- A new issue starts in the first stage of its workflow.
- An issue can only change stage through a transition defined in the
  workflow.
- The number in an issue key counts up per project, starting at 1, and is
  never reused, not even after the issue is deleted.
- An issue can be deleted. Deleting is permanent.
- An issue's type cannot be changed.
- A new issue gets the default of every custom field it is not given a
  value for. A required field must have a value when the issue is created,
  and cannot be emptied later.
- When the backend starts, every issue must have an issue type that exists
  and be in a stage of its workflow; otherwise the backend does not start.
  This is how a stage, or an issue type, cannot be removed while issues use
  it.

### Comment

A comment is a message on an issue. Comments must support images.

| Attribute  | Description                     |
|------------|---------------------------------|
| Author     | Who wrote the comment: whoever made the request that created it. Until Dooz has users, that is the name in the request's `dooz_author` cookie; the frontend asks for it once and keeps it in the cookie |
| Body       | Markdown, with images and videos (see [Images and videos](images-and-videos.md)) |
| Created at | When the comment was written    |
| Updated at | When the body was last edited; the same as *Created at* if it never was |

- A comment's body can be edited; its author cannot.
- A comment can be deleted. Deleting an issue deletes its comments.

### Attachment

A file attached to an issue.

### Label

A tag used to group and filter issues.

### Issue relation

A typed, directed link from one issue to another. The relation types are
hard-coded in Dooz.

### Activity entry

A record of a change to an issue: who changed what, and when. Every change
to an issue (stage, assignee, fields, comments, relations, …) produces an
activity entry. The history of an issue is the list of its activity entries.

## Issue type

An issue type, such as *Bug* or *Feature*, classifies issues. Issue types are
global and shared by all projects.

| Attribute     | Description                                  |
|---------------|----------------------------------------------|
| Id            | Identifies the issue type                    |
| Name          | E.g. *Bug*, *Feature*, *Task*                |
| Description   | Free text                                    |
| Workflow      | The workflow issues of this type follow      |
| Custom fields | Extra fields that issues of this type have   |

Issue types are defined in YAML or JSON files on the server, not through the
API. See [Issue types](issue-types.md) for the file format.

Rules:

- An issue type follows exactly one workflow.
- Several issue types can share the same workflow.

### Custom field

An extra field that an issue type defines, such as *Steps to reproduce* or
*Severity* on a *Bug*. Each issue of that type has a value for the field.

| Attribute | Description                                              |
|-----------|----------------------------------------------------------|
| Id        | Identifies the field within its issue type               |
| Name      | E.g. *Steps to reproduce*                                |
| Type      | *Text* or *Whole number*                                 |
| Required  | Whether the value can be empty                           |
| Default   | The value a new issue gets when none is given. Optional  |
| Hidden    | Whether people see the field. Hidden fields are still in the API |

Custom fields are ordered, and are defined in the issue type's file. A
custom field belongs to one issue type: fields with the same id in two issue
types are separate fields and can be defined differently.

## Workflow

A workflow describes the stages an issue goes through, and which moves
between stages are allowed. Workflows are global.

A workflow is a directed graph: the stages are the nodes and the transitions
are the edges.

Workflows are defined in YAML or JSON files on the server, not through the
API. See [Workflows](workflows.md) for the file format.

Rules:

- A stage cannot be removed from a workflow while any issue is in it. Those
  issues must be transitioned to another stage first. The backend refuses
  to start if it finds an issue in a stage that no longer exists.

### Stage

A step in a workflow, such as *Open*, *In progress* or *Done*.

| Attribute | Description                                         |
|-----------|-----------------------------------------------------|
| Id        | Identifies the stage within its workflow            |
| Name      | E.g. *In progress*                                  |
| Category  | *To do*, *In progress* or *Done* (hard-coded)       |
| Properties | Extra information for clients, e.g. a prompt. Not interpreted by Dooz |

The stages of a workflow are ordered, e.g. as columns on a board. The
category says what kind of stage it is, so that Dooz can tell work not
started, work going on and finished work apart across different workflows.

### Transition

An allowed move from one stage to another within the same workflow.

Rules on transitions (e.g. who may perform them, required fields, side
effects) are tbd.

## User

A person using Dooz.

A user relates to an issue as:

- **Reporter**: the user who created the issue.
- **Assignee**: the user working on the issue.
