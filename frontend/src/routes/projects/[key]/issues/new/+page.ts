import { api, unwrap } from '#lib/api/client.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch, params }) => {
	const [project, issueTypes] = await Promise.all([
		unwrap(
			api.GET('/projects/{projectKey}', { params: { path: { projectKey: params.key } }, fetch })
		),
		unwrap(api.GET('/issuetypes', { fetch }))
	]);
	return { project, issueTypes };
};
