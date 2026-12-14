import { api, unwrap } from '#lib/api/client.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch, params }) => ({
	workflow: await unwrap(
		api.GET('/workflows/{workflowId}', { params: { path: { workflowId: params.id } }, fetch })
	)
});
