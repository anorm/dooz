import { api, unwrap } from '#lib/api/client.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch, params }) => ({
	project: await unwrap(
		api.GET('/projects/{projectKey}', { fetch, params: { path: { projectKey: params.key } } })
	)
});
