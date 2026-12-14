# Images and videos

Text in Dooz, an issue's description and comments, is
[Markdown](https://commonmark.org/help/). Images and videos are uploaded
files ("blobs") that the text links to.

## In the frontend

Paste or drop an image or video into a description or a comment, or use
*choose files* under it. The file is uploaded and a link is inserted at the cursor:

```markdown
![Login error](/blobs/bf2f63d5e2af236c50d3909d62301b0ce224807bed8cb85fe1c7fc155cd71054.png)
```

The text can't be saved until uploads are done, and *Preview* shows it as
it will look. A link to an MP4 or WebM
file is shown as a video player. Raw HTML in the text is shown as text, not
run.

## Through the API

Upload the file as the request body; the response has its URL:

```sh
curl --data-binary @screenshot.png -H 'Content-Type: application/octet-stream' \
  http://localhost:8080/blobs
# {"url": "/blobs/bf2f…054.png", "contentType": "image/png", "size": 48213}
```

- **Types:** JPEG, PNG, GIF, WebP, SVG, MP4 and WebM. The type is decided
  from the file's content; the Content-Type header and the file name are
  ignored. Anything else is refused with 415.
- **The URL is relative to the API's base URL.** Put it in the text as it
  is. To fetch the file, a client joins it to the base URL it uses for the
  API: the frontend reaches `/api/blobs/…`, a client that talks to the
  backend directly reaches `http://localhost:8080/blobs/…`.
- **The file name is the SHA-256 of the content.** Uploading the same file
  twice gives the same URL, and files never change, so they are served with
  a long cache lifetime.
- Files are served with headers that stop scripts from running, so an SVG
  can't attack whoever opens it.
- Files are never deleted, even when no text links to them any more.

## Storage

The backend keeps files on disk, in the directory named by `DOOZ_STORAGE`
(`./storage` by default), which is created if it doesn't exist:

```text
$DOOZ_STORAGE/
├── blobs/      one file per blob: <sha256>.<extension>
└── tmp/        uploads in progress
```

Back up the `blobs` directory together with the database.

`DOOZ_MAX_UPLOAD_SIZE` is the largest file in bytes; the default is
104857600 (100 MiB). Larger uploads are refused with 413.
