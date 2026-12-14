import { api, unwrap } from '#lib/api/client.ts';
import type { PageLoad } from './$types';

// The existing projects, so that the suggested key isn't one in use.
export const load: PageLoad = async ({ fetch }) => ({
	takenKeys: (await unwrap(api.GET('/projects', { fetch }))).map((p) => p.key)
});
