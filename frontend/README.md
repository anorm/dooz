# Dooz frontend

SvelteKit, built as a static single-page app (`adapter-static`, `ssr = false`)
that talks to the FastAPI backend. Tailwind for styling.

```sh
npm install
npm run dev          # http://localhost:5173, proxies /api to the backend on :8080
npm run check        # type check
npm run lint
npm run build        # static site in build/
```

Start the backend first (`cd ../backend && uv run dooz`). Set `DOOZ_API_URL`
to proxy to a backend elsewhere.

## API client

The API is defined spec-first in [`../api`](../api).
`src/lib/api/schema.d.ts` holds TypeScript types generated from it, and
`src/lib/api/client.ts` exports `api`, an
[openapi-fetch](https://openapi-ts.dev/openapi-fetch/) client typed by them:

```ts
const { data, error } = await api.POST('/projects', { body: { key, name, repository } });
```

In load functions, `unwrap(api.GET(...))` returns the data or throws a
SvelteKit error showing the problem details from the backend.

After changing the spec, run `npm run gen:api` and commit `schema.d.ts`.
`npm run check:api` fails if it is out of date.

The frontend reaches the API at `/api`, and the dev server strips that
prefix. In production, the reverse proxy in front of Dooz must do the same.
