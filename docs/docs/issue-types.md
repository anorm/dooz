# Issue types

An issue type, such as *Bug* or *Feature*, classifies issues and decides the
workflow they follow (see the [data model](data-model.md#issue-type)). Like
[workflows](workflows.md), issue types are not created through the API or the
frontend: they are files on the server, which the backend reads when it
starts.

## Where issue type files are read from

Issue type files live in the `issuetypes` directory of the config directory,
next to the workflows:

```text
$DOOZ_CONFIG/
├── workflows/
│   └── software.yaml
└── issuetypes/
    ├── bug.yaml
    └── feature.yaml
```

The backend loads every `*.yaml`, `*.yml` and `*.json` file in
`$DOOZ_CONFIG/issuetypes`; subdirectories are not searched. See
[Workflows](workflows.md#where-workflow-files-are-read-from) for how the
config directory is found. The backend repository has examples in
`backend/config/issuetypes/`.

The files are read once, at startup: restart the backend after changing
them. If any file is invalid, the backend does not start, and the error
names the file and what is wrong with it.

## The issue type id

The file name without its extension is the issue type id, e.g. `bug.yaml`
defines the issue type `bug`. The rules are the same as for workflow ids:
lowercase letters, digits, `-` and `_`, at most 64 characters, starting with
a letter or digit, and no two files with the same id.

## File format

```yaml
name: Bug
description: Something that doesn't work as it should.
workflow: software
fields:
  steps_to_reproduce:
    required: true
  severity:
    name: Severity (1-5)
    type: int
    default: 3
  triage_notes:
    default: ''
    hidden: true
```

| Field         | Required | Description |
|---------------|----------|-------------|
| `name`        | yes      | Human-readable name, at most 200 characters |
| `description` | no       | Free text |
| `workflow`    | yes      | The id of the workflow that issues of this type follow. The workflow must exist |
| `fields`      | no       | The [custom fields](#custom-fields) of the issue type |

Unknown keys are errors, so that typos do not go unnoticed. Several issue
types can follow the same workflow.

## Custom fields

`fields` maps each custom field's id to its settings. The fields are shown
in the order they are listed.

| Setting    | Default | Description |
|------------|---------|-------------|
| `name`     | Made from the id: `steps_to_reproduce` → *Steps to reproduce* | Human-readable name, at most 100 characters |
| `type`     | `str`   | `str` for text, `int` for a whole number |
| `required` | `false` | Whether every issue of the type must have a value for the field |
| `default`  | none    | The value a new issue gets when none is given. Must match `type`: a string for `str`, an integer for `int` |
| `hidden`   | `false` | Whether the frontend leaves the field out of its issue views |

A default is never converted: `default: 5` on a `str` field is an error
(write `default: '5'`), and so are `true` and `2.5` on an `int` field.
Without a default, a new issue has no value for the field. A required field
with a default is always filled in.

A hidden field is still part of the API, and can be read and set through
it. That makes it useful for values that clients such as Doozers keep
on an issue, but that people don't need to see.

A field id is a lowercase letter followed by up to 63 lowercase letters,
digits, `-` and `_`. It only has to be unique within its issue type: two
issue types can each have a field with the same id, and the two fields are
unrelated, so all their settings can differ.

A field that uses all the defaults still needs an empty map, because in
YAML `severity:` with nothing after it means null:

```yaml
fields:
  severity: {}
```

The same format in JSON:

```json
{
  "name": "Chore",
  "workflow": "simple",
  "fields": { "estimate": { "name": "Estimate (hours)", "type": "int" } }
}
```

The format is the `IssueTypeDefinition` schema in the API spec
(`api/components/schemas/IssueTypeDefinition.yaml`).

## API

| Request                          | Returns |
|----------------------------------|---------|
| `GET /issuetypes`                | All issue types, ordered by id |
| `GET /issuetypes/{issueTypeId}`  | One issue type |

In the API, every custom field has all its settings filled in, with the
defaults applied. `default` is `null` when the field has none:

```json
"fields": {
  "steps_to_reproduce": {
    "name": "Steps to reproduce", "type": "str", "required": true,
    "default": null, "hidden": false
  },
  "severity": {
    "name": "Severity (1-5)", "type": "int", "required": false,
    "default": 3, "hidden": false
  }
}
```
