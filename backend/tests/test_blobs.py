from collections.abc import Iterator
from pathlib import Path

import pytest
from conftest import make_app
from fastapi.testclient import TestClient

from dooz.blobs import Storage, max_upload_size, sniff, storage_dir
from dooz.config import ConfigError

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><circle r="4"/></svg>'


@pytest.fixture
def storage(tmp_path: Path) -> Path:
    return tmp_path / "storage"


@pytest.fixture
def client(storage: Path) -> Iterator[TestClient]:
    with TestClient(make_app(storage)) as client:
        yield client


def upload(client: TestClient, content, **headers: str):
    return client.post("/blobs", content=content, headers=headers)


def files(directory: Path) -> list[str]:
    return sorted(p.name for p in directory.iterdir())


# Upload and get


def test_upload_and_get(client: TestClient, storage: Path) -> None:
    response = upload(client, PNG, **{"content-type": "image/png"})
    assert response.status_code == 201
    blob = response.json()
    name = files(storage / "blobs")[0]
    assert blob == {"url": f"/blobs/{name}", "contentType": "image/png", "size": 108}
    assert name.endswith(".png") and len(name) == 64 + 4
    assert response.headers["location"] == blob["url"]

    served = client.get(blob["url"])
    assert served.status_code == 200
    assert served.content == PNG
    assert served.headers["content-type"] == "image/png"
    assert served.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert served.headers["x-content-type-options"] == "nosniff"
    assert "sandbox" in served.headers["content-security-policy"]


def test_the_content_type_header_is_ignored(client: TestClient) -> None:
    response = upload(client, SVG, **{"content-type": "image/png"})
    assert response.json()["contentType"] == "image/svg+xml"
    assert response.json()["url"].endswith(".svg")


def test_the_same_content_gets_the_same_url(client: TestClient, storage: Path) -> None:
    first = upload(client, PNG).json()["url"]
    assert upload(client, PNG).json()["url"] == first
    assert len(files(storage / "blobs")) == 1
    assert upload(client, PNG + b"x").json()["url"] != first


def test_range_requests_for_video(client: TestClient) -> None:
    url = upload(client, PNG).json()["url"]
    response = client.get(url, headers={"range": "bytes=0-3"})
    assert response.status_code == 206
    assert response.content == PNG[:4]


@pytest.mark.parametrize(
    "name",
    [
        "0" * 64 + ".png",  # well-formed, but not stored
        "nope.png",
        "..%2F..%2Fetc%2Fpasswd",
        "0" * 64 + ".exe",
    ],
)
def test_get_unknown_blob(client: TestClient, name: str) -> None:
    response = client.get(f"/blobs/{name}")
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"


# Accepted and refused types


@pytest.mark.parametrize(
    ("head", "extension"),
    [
        (b"\xff\xd8\xff\xe0\x00\x10JFIF", "jpg"),
        (PNG, "png"),
        (b"GIF87a\x01\x00", "gif"),
        (b"GIF89a\x01\x00", "gif"),
        (b"RIFF\x24\x00\x00\x00WEBPVP8 ", "webp"),
        (b"\x00\x00\x00\x20ftypisom\x00\x00\x02\x00", "mp4"),
        (b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00", "mp4"),
        (b"\x1a\x45\xdf\xa3\x9f\x42\x86\x81\x01\x42\x82\x84webm\x42\x87", "webm"),
        (SVG, "svg"),
        (b'<?xml version="1.0" encoding="UTF-8"?>\n' + SVG, "svg"),
        (b"\xef\xbb\xbf  <!-- Made by hand -->\n" + SVG, "svg"),
        (
            b'<?xml version="1.0"?>\n<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN"'
            b' "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">\n' + SVG,
            "svg",
        ),
        (b"<svg>", "svg"),
    ],
)
def test_sniff_accepted(head: bytes, extension: str) -> None:
    assert sniff(head) == extension


@pytest.mark.parametrize(
    "head",
    [
        b"",
        b"Hello, world",
        b"%PDF-1.7",
        b"<html><body><svg></svg></body></html>",
        b"<svgx>",
        b"<!-- unterminated <svg>",
        b"\x00\x00\x00\x14ftypqt  \x00\x00\x02\x00",  # QuickTime (MOV)
        b"\x00\x00\x00\x18ftypheic\x00\x00\x00\x00",  # HEIC
        b"\x00\x00\x00\x1cftypavif\x00\x00\x00\x00",  # AVIF
        b"\x1a\x45\xdf\xa3\xa3\x42\x86\x81\x01\x42\x82\x88matroska",  # MKV
        b"RIFF\x24\x00\x00\x00WAVEfmt ",
    ],
)
def test_sniff_refused(head: bytes) -> None:
    assert sniff(head) is None


def test_refused_upload_leaves_nothing(client: TestClient, storage: Path) -> None:
    response = upload(client, b"%PDF-1.7 not an image", **{"content-type": "image/png"})
    assert response.status_code == 415
    assert (
        "Accepted: JPEG, PNG, GIF, WebP, SVG, MP4 and WebM."
        in response.json()["detail"]
    )
    assert files(storage / "blobs") == []
    assert files(storage / "tmp") == []


def test_empty_upload(client: TestClient) -> None:
    assert upload(client, b"").status_code == 415


# Size limit


def small_client(storage: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("DOOZ_MAX_UPLOAD_SIZE", "100")
    return TestClient(make_app(storage))


def test_too_large_by_content_length(
    storage: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with small_client(storage, monkeypatch) as client:
        response = upload(client, PNG)
        assert response.status_code == 413
        assert response.json()["detail"] == "The file is larger than 100 bytes."
        assert upload(client, PNG[:100]).status_code == 201


def test_too_large_while_streaming(
    storage: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Without a Content-Length (a chunked upload), the limit applies as the
    # body arrives, and the partial file is removed.
    def chunks() -> Iterator[bytes]:
        yield PNG[:60]
        yield PNG[60:]

    with small_client(storage, monkeypatch) as client:
        response = upload(client, chunks())
        assert response.status_code == 413
        assert files(storage / "tmp") == []
        assert files(storage / "blobs") == []


def test_max_upload_size_setting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DOOZ_MAX_UPLOAD_SIZE", raising=False)
    assert max_upload_size() == 100 * 1024 * 1024
    monkeypatch.setenv("DOOZ_MAX_UPLOAD_SIZE", "5000000")
    assert max_upload_size() == 5_000_000
    for bad in ("0", "-1", "10MB", "1.5"):
        monkeypatch.setenv("DOOZ_MAX_UPLOAD_SIZE", bad)
        with pytest.raises(ConfigError, match="DOOZ_MAX_UPLOAD_SIZE"):
            max_upload_size()


def test_large_limits_are_described_in_mib(tmp_path: Path) -> None:
    from dooz.blobs import too_large

    assert too_large(100 * 1024 * 1024).detail == "The file is larger than 100 MiB."
    assert too_large(1536).detail == "The file is larger than 1.5 KiB."


# Storage directory


def test_storage_dir_setting(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("DOOZ_STORAGE", raising=False)
    assert storage_dir() == Path("storage")
    monkeypatch.setenv("DOOZ_STORAGE", str(tmp_path / "x"))
    assert storage_dir() == tmp_path / "x"


def test_storage_directory_is_created(tmp_path: Path) -> None:
    Storage(tmp_path / "a" / "b", 10)
    assert files(tmp_path / "a" / "b") == ["blobs", "tmp"]
