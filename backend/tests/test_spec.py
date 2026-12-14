"""Checks that the app implements the OpenAPI spec in api/."""

import schemathesis
import yaml
from conftest import SPEC, make_app
from schemathesis.specs.openapi.checks import positive_data_acceptance

METHODS = {"get", "put", "post", "patch", "delete", "head", "options"}


def operations(spec: dict) -> dict[tuple[str, str], str]:
    return {
        (method, path): op["operationId"]
        for path, item in spec["paths"].items()
        for method, op in item.items()
        if method in METHODS
    }


def test_app_has_exactly_the_operations_in_the_spec() -> None:
    spec = yaml.safe_load(SPEC.read_text())
    assert operations(make_app().openapi()) == operations(spec)


schema = schemathesis.openapi.from_path(SPEC)
schema.app = make_app()


@schema.parametrize()
def test_app_conforms_to_spec(case: schemathesis.Case) -> None:
    excluded = []
    if case.operation.label == "POST /blobs":
        # Any bytes match the spec, but only images and videos are accepted
        # (415), which the spec can't express.
        excluded.append(positive_data_acceptance)
    # Who is making the request (the AuthorCookie security scheme).
    case.call_and_validate(
        excluded_checks=excluded, headers={"Cookie": "dooz_author=Schemathesis"}
    )
