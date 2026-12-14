import { api, unwrap } from '#lib/api/client.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch }) => ({
	projects: await unwrap(api.GET('/projects', { fetch }))
});
