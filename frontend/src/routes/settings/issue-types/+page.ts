import { api, unwrap } from '#lib/api/client.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch }) => {
	// The workflows give the names of the workflows the issue types follow.
	const [issueTypes, workflows] = await Promise.all([
		unwrap(api.GET('/issuetypes', { fetch })),
		unwrap(api.GET('/workflows', { fetch }))
	]);
	return { issueTypes, workflows };
};
