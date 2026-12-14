"""Errors as RFC 9457 problem details (application/problem+json)."""

from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from dooz.api.models import FieldError, Problem, ValidationProblem

PROBLEM_JSON = "application/problem+json"


class InvalidRequest(Exception):
    """A request that is well-formed but breaks a rule the models can't express."""

    def __init__(self, errors: list[FieldError]) -> None:
        self.errors = errors


def problem_responses(*statuses: int) -> dict[int | str, dict]:
    """Documents error responses on a route, for FastAPI's own OpenAPI output."""
    return {
        status: {
            "model": ValidationProblem if status == 422 else Problem,
            "content": {PROBLEM_JSON: {}},
        }
        for status in statuses
    }


def _response(problem: Problem) -> JSONResponse:
    return JSONResponse(
        problem.model_dump(mode="json", exclude_none=True),
        status_code=problem.status,
        media_type=PROBLEM_JSON,
    )


def _pointer(loc: tuple[int | str, ...]) -> str:
    # FastAPI prefixes body errors with "body"; the pointer is into the body.
    parts = loc[1:] if loc and loc[0] == "body" else loc
    return "".join(f"/{part}" for part in parts)


def _validation_problem(errors: list[FieldError]) -> JSONResponse:
    return _response(
        ValidationProblem(
            title="Invalid request",
            status=422,
            detail="The request is not valid.",
            errors=errors,
        )
    )


def install(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        title = HTTPStatus(exc.status_code).phrase
        detail = exc.detail if exc.detail != title else None
        response = _response(
            Problem(title=title, status=exc.status_code, detail=detail)
        )
        if exc.headers:
            response.headers.update(exc.headers)
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return _validation_problem(
            [
                FieldError(pointer=_pointer(tuple(e["loc"])), detail=e["msg"])
                for e in exc.errors()
            ]
        )

    @app.exception_handler(InvalidRequest)
    async def invalid_request(request: Request, exc: InvalidRequest) -> JSONResponse:
        return _validation_problem(exc.errors)
