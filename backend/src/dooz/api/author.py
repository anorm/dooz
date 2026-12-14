"""Who is making a request: until Dooz has users, a name in the dooz_author
cookie (the AuthorCookie security scheme in the spec). Real authentication
will replace this module; the endpoints that use it stay the same."""

from typing import Annotated
from urllib.parse import unquote

from fastapi import Cookie, Depends, HTTPException
from pydantic import StringConstraints, TypeAdapter, ValidationError

COOKIE = "dooz_author"

# The same rule as CommentAuthor in the spec, checked by the same engine as
# the response models.
_NAME = TypeAdapter(
    Annotated[
        str,
        StringConstraints(min_length=1, max_length=100, pattern=r"[^\s\u0085﻿]"),
    ]
)


def current_author(
    cookie: Annotated[str | None, Cookie(alias=COOKIE, include_in_schema=False)] = None,
) -> str:
    """The name of whoever makes the request; 401 if there is none."""
    if not cookie:
        raise HTTPException(401, f"Who are you? Set your name in the {COOKIE} cookie.")
    try:
        # Percent-encoded, so that any name fits in a cookie.
        return _NAME.validate_python(unquote(cookie, errors="strict"))
    except (UnicodeDecodeError, ValidationError):
        raise HTTPException(
            401,
            f"The {COOKIE} cookie must be a percent-encoded name of 1–100 "
            "characters, not only whitespace.",
        ) from None


Author = Annotated[str, Depends(current_author)]
