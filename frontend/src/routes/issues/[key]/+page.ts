import { api, unwrap } from '#lib/api/client.ts';
import { rememberProject } from '#lib/current-project.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch, params }) => {
	const issue = await unwrap(
		api.GET('/issues/{issueKey}', { params: { path: { issueKey: params.key } }, fetch })
	);
	const [project, issueType, comments] = await Promise.all([
		unwrap(
			api.GET('/projects/{projectKey}', { params: { path: { projectKey: issue.project } }, fetch })
		),
		unwrap(
			api.GET('/issuetypes/{issueTypeId}', { params: { path: { issueTypeId: issue.type } }, fetch })
		),
		unwrap(
			api.GET('/issues/{issueKey}/comments', { params: { path: { issueKey: issue.key } }, fetch })
		)
	]);
	const workflow = await unwrap(
		api.GET('/workflows/{workflowId}', {
			params: { path: { workflowId: issueType.workflow } },
			fetch
		})
	);
	rememberProject(project.key);
	return { issue, project, issueType, workflow, comments };
};
