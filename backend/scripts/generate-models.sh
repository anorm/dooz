#!/usr/bin/env bash
# Regenerates the Pydantic models from the OpenAPI spec in ../api.
#
# The spec is kept in the "redocly split" layout, which datamodel-codegen
# cannot read, so it is bundled into one file first. The bundled spec is
# committed too: the tests check the app against it.
set -euo pipefail

backend="$(cd "$(dirname "$0")/.." && pwd)"
api="$(cd "$backend/../api" && pwd)"
bundled="$backend/openapi.bundled.yaml"
models="$backend/src/dooz/api/models.py"

if command -v redocly >/dev/null; then
  redocly bundle "$api/openapi.yaml" -o "$bundled"
elif command -v npx >/dev/null; then
  npx --yes @redocly/cli bundle "$api/openapi.yaml" -o "$bundled"
else
  docker run --rm -v "$api":/spec -v "$backend":/out -w /spec \
    redocly/cli bundle openapi.yaml -o /out/openapi.bundled.yaml
fi

cd "$backend"
uv run datamodel-codegen \
  --input "$bundled" \
  --input-file-type openapi \
  --output "$models" \
  --output-model-type pydantic_v2.BaseModel \
  --target-python-version 3.13 \
  --use-annotated \
  --collapse-root-models \
  --strict-nullable \
  --use-standard-collections \
  --use-union-operator \
  --disable-timestamp \
  --formatters ruff-format
