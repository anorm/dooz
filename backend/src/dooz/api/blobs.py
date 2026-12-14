"""Uploading and serving images and videos (see dooz.blobs)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from fastapi.responses import FileResponse, JSONResponse

from dooz.api.models import Blob
from dooz.api.problems import problem_responses
from dooz.blobs import TYPES, BlobError, Storage, too_large

router = APIRouter(tags=["Blobs"])

# Served files can't run scripts or load anything, even when opened
# directly: an uploaded SVG could otherwise attack whoever opens it.
SAFE_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; "
    "img-src data:; sandbox",
    "X-Content-Type-Options": "nosniff",
    # The name is the content's hash: the content never changes.
    "Cache-Control": "public, max-age=31536000, immutable",
}


def get_storage(request: Request) -> Storage:
    return request.app.state.storage


StorageDep = Annotated[Storage, Depends(get_storage)]


@router.post(
    "/blobs",
    status_code=201,
    operation_id="uploadBlob",
    responses=problem_responses(413, 415),
)
async def upload_blob(request: Request, storage: StorageDep) -> JSONResponse:
    # The body is the file itself, read as it arrives.
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > storage.max_size:
        raise HTTPException(413, too_large(storage.max_size).detail)
    try:
        name, size = await storage.store(request.stream())
    except BlobError as e:
        raise HTTPException(e.status, e.detail) from None
    blob = Blob(
        url=f"/blobs/{name}", contentType=TYPES[name.rsplit(".", 1)[1]], size=size
    )
    return JSONResponse(
        blob.model_dump(mode="json", by_alias=True),
        status_code=201,
        headers={"Location": blob.url},
    )


@router.get(
    "/blobs/{blobName}",
    operation_id="getBlob",
    response_class=FileResponse,
    responses=problem_responses(404),
)
def get_blob(
    # Not validated here: a name that isn't a blob's is a 404, not a 422.
    blob_name: Annotated[str, Path(alias="blobName")],
    storage: StorageDep,
) -> FileResponse:
    path = storage.path(blob_name)
    if path is None:
        raise HTTPException(404, f"Blob {blob_name} does not exist.")
    return FileResponse(
        path,
        media_type=TYPES[path.suffix[1:]],
        headers=SAFE_HEADERS,
        content_disposition_type="inline",
    )
