# Dooz backend

FastAPI + SQLite. The API is defined spec-first in [`../api`](../api).

```sh
uv run dooz                        # dev server on :8080, database in ./dooz.db,
                                   # workflows from ./workflows
uv run pytest                      # tests, incl. Schemathesis against the spec
./scripts/generate-models.sh       # after changing the spec
```

## Spec-first workflow

1. Change the spec in `../api`.
2. Run `./scripts/generate-models.sh`. It bundles the spec into
   `openapi.bundled.yaml` (using `redocly`, `npx` or Docker, whichever exists)
   and regenerates the Pydantic models in `src/dooz/api/models.py`.
   Never edit either file by hand; commit both.
3. Implement the routes in `src/dooz/api/` with the generated models. Give each
   route the `operation_id` from the spec.
4. `uv run pytest`: `tests/test_spec.py` fails if the app has operations the
   spec doesn't (or vice versa), and Schemathesis sends generated requests to
   every operation and checks responses against the spec.

Errors are RFC 9457 problem details (`application/problem+json`), see
`src/dooz/api/problems.py`.

## Database migrations

The schema is managed with [Alembic](https://alembic.sqlalchemy.org/).
Migrations live in `src/dooz/migrations/versions/`, and the app applies any
pending ones when it starts, so a database is always up to date.

To change the schema:

1. Change the tables in `src/dooz/db.py`.
2. Generate a migration and read it before committing; autogenerate misses
   some changes, such as renames:
   ```sh
   uv run alembic revision --autogenerate -m "add issue table"
   ```
3. `uv run pytest`: `tests/test_migrations.py` fails if the migrations don't
   produce exactly the schema in `db.py`, or if a downgrade doesn't work.

Other commands (they use `DOOZ_DATABASE_URL`, default `sqlite:///dooz.db`):

```sh
uv run alembic current             # revision of the database
uv run alembic history             # all migrations
uv run alembic downgrade -1        # undo the last migration
```

SQLite can only do a few kinds of `ALTER TABLE`, so migrations run in batch
mode: Alembic recreates the table and copies the data instead.

## Workflows

Workflows are read at startup from the YAML and JSON files in
`$DOOZ_CONFIG/workflows`. `DOOZ_CONFIG` is the config directory, and defaults
to `./config`, which has an example workflow. An invalid file stops the
backend; so does a `DOOZ_CONFIG` that doesn't exist. See
[`docs/docs/workflows.md`](../docs/docs/workflows.md) for the format;
the loader is `src/dooz/workflows.py`.

## Images and videos

`POST /blobs` stores an uploaded image or video in `$DOOZ_STORAGE/blobs`
(default `./storage`); `DOOZ_MAX_UPLOAD_SIZE` limits the size (default
100 MiB). See [`docs/docs/images-and-videos.md`](../docs/docs/images-and-videos.md);
the code is `src/dooz/blobs.py` and `src/dooz/api/blobs.py`.

## Issue types

Issue types are read at startup from `$DOOZ_CONFIG/issuetypes`, after the
workflows, and each must name an existing workflow. See
[`docs/docs/issue-types.md`](../docs/docs/issue-types.md); the loader is
`src/dooz/issuetypes.py`. Both loaders share the file handling in
`src/dooz/config.py`.
