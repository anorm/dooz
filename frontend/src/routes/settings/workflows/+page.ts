import { api, unwrap } from '#lib/api/client.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch }) => ({
	workflows: await unwrap(api.GET('/workflows', { fetch }))
});
