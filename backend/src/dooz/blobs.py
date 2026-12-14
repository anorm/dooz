"""Uploaded images and videos ("blobs"), stored as files on disk.

DOOZ_STORAGE names the directory the backend keeps files in (./storage by
default). It is created if it doesn't exist:

    $DOOZ_STORAGE/
        blobs/      one file per blob, named <sha256>.<extension>
        tmp/        uploads in progress

A blob's type is determined from its content, never from what the client
says, and only the types in TYPES are accepted. DOOZ_MAX_UPLOAD_SIZE is the
largest upload in bytes (100 MiB by default).
"""

import hashlib
import os
import re
import uuid
from collections.abc import AsyncIterable
from pathlib import Path

from dooz.config import ConfigError

DEFAULT_STORAGE_DIR = Path("storage")
DEFAULT_MAX_UPLOAD_SIZE = 100 * 1024 * 1024

# Extension → media type.
TYPES = {
    "jpg": "image/jpeg",
    "png": "image/png",
    "gif": "image/gif",
    "webp": "image/webp",
    "svg": "image/svg+xml",
    "mp4": "video/mp4",
    "webm": "video/webm",
}
NAME_PATTERN = re.compile(r"^[0-9a-f]{64}\.(" + "|".join(TYPES) + r")$")

# How much of a file sniff() looks at.
HEAD_SIZE = 64 * 1024

# MP4 brands (the ftyp box). Not QuickTime ("qt  "), HEIC or AVIF, which
# share the container but aren't MP4 video browsers can play.
MP4_BRANDS = {
    b"isom", b"iso2", b"iso3", b"iso4", b"iso5", b"iso6", b"iso7", b"iso8",
    b"iso9", b"mp41", b"mp42", b"avc1", b"M4V ", b"dash", b"mmp4", b"MSNV",
}  # fmt: skip

# An SVG document: an optional XML declaration, comments and a doctype, then
# the <svg> root element.
SVG_START = re.compile(
    rb"\A(?:\xef\xbb\xbf)?\s*(?:<\?xml[^>]*\?>\s*)?"
    rb"(?:(?:<!--.*?-->|<!DOCTYPE\s+svg[^>\[]*(?:\[.*?\])?\s*>)\s*)*"
    rb"<svg[\s>/]",
    re.DOTALL,
)


class BlobError(Exception):
    """An upload that can't be stored. status is the HTTP status for it."""

    def __init__(self, status: int, detail: str) -> None:
        self.status = status
        self.detail = detail


def storage_dir() -> Path:
    """The storage directory, from DOOZ_STORAGE."""
    return Path(os.environ.get("DOOZ_STORAGE") or DEFAULT_STORAGE_DIR)


def max_upload_size() -> int:
    """The largest upload in bytes, from DOOZ_MAX_UPLOAD_SIZE."""
    setting = os.environ.get("DOOZ_MAX_UPLOAD_SIZE")
    if not setting:
        return DEFAULT_MAX_UPLOAD_SIZE
    if not setting.isdigit() or int(setting) == 0:
        raise ConfigError(
            f"DOOZ_MAX_UPLOAD_SIZE must be a positive number of bytes, not {setting!r}."
        )
    return int(setting)


def sniff(head: bytes) -> str | None:
    """The extension for a file that starts with head, or None if not accepted."""
    if head.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    if head[4:8] == b"ftyp" and head[8:12] in MP4_BRANDS:
        return "mp4"
    # EBML (Matroska) with the "webm" document type, near the start.
    if head.startswith(b"\x1a\x45\xdf\xa3") and b"\x42\x82\x84webm" in head[:64]:
        return "webm"
    if SVG_START.match(head):
        return "svg"
    return None


class Storage:
    """The blobs in a storage directory."""

    def __init__(self, directory: Path, max_size: int) -> None:
        self.blobs = directory / "blobs"
        self.tmp = directory / "tmp"
        self.max_size = max_size
        self.blobs.mkdir(parents=True, exist_ok=True)
        self.tmp.mkdir(exist_ok=True)

    def path(self, name: str) -> Path | None:
        """The file of the blob with this name, or None if there is none."""
        if not NAME_PATTERN.match(name):
            return None
        path = self.blobs / name
        return path if path.is_file() else None

    async def store(self, chunks: AsyncIterable[bytes]) -> tuple[str, int]:
        """Stores an upload; returns the blob's name and size.

        Raises BlobError if it is too large or not an accepted type.
        """
        digest = hashlib.sha256()
        size = 0
        head = b""
        tmp = self.tmp / uuid.uuid4().hex
        try:
            with tmp.open("wb") as file:
                async for chunk in chunks:
                    size += len(chunk)
                    if size > self.max_size:
                        raise too_large(self.max_size)
                    if len(head) < HEAD_SIZE:
                        head += chunk[: HEAD_SIZE - len(head)]
                    digest.update(chunk)
                    file.write(chunk)
            extension = sniff(head)
            if extension is None:
                raise BlobError(
                    415,
                    "Not an accepted image or video. Accepted: JPEG, PNG, GIF, "
                    "WebP, SVG, MP4 and WebM.",
                )
            name = f"{digest.hexdigest()}.{extension}"
            # The same content has the same name, so an existing file is
            # replaced by an identical one.
            tmp.replace(self.blobs / name)
            return name, size
        finally:
            tmp.unlink(missing_ok=True)


def too_large(max_size: int) -> BlobError:
    return BlobError(413, f"The file is larger than {_format_size(max_size)}.")


def _format_size(size: int) -> str:
    for unit in ("bytes", "KiB", "MiB"):
        if size < 1024 or unit == "MiB":
            return f"{size:g} {unit}" if unit == "bytes" else f"{size:.3g} {unit}"
        size /= 1024
    raise AssertionError
