import { isHttpError } from '@sveltejs/kit';
import { api, unwrap } from '#lib/api/client.ts';
import { forgetProject, rememberProject } from '#lib/current-project.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch, params }) => {
	const path = { projectKey: params.key };
	try {
		const [project, issues, issueTypes] = await Promise.all([
			unwrap(api.GET('/projects/{projectKey}', { params: { path }, fetch })),
			unwrap(api.GET('/projects/{projectKey}/issues', { params: { path }, fetch })),
			unwrap(api.GET('/issuetypes', { fetch }))
		]);
		rememberProject(project.key);
		// The full workflows (stages and transitions) of the issue types.
		const workflowIds = [...new Set(issueTypes.map((t) => t.workflow))].sort();
		const workflows = await Promise.all(
			workflowIds.map((workflowId) =>
				unwrap(api.GET('/workflows/{workflowId}', { params: { path: { workflowId } }, fetch }))
			)
		);
		return { project, issues, issueTypes, workflows };
	} catch (e) {
		// Don't keep sending the Issues menu item to a project that is gone.
		if (isHttpError(e, 404)) forgetProject(params.key);
		throw e;
	}
};
