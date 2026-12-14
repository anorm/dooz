import { error } from '@sveltejs/kit';
import createClient from 'openapi-fetch';
import type { components, paths } from './schema.d.ts';

/** Typed client for the Dooz API. Types come from api/openapi.yaml (`npm run gen:api`). */
/** Where the browser reaches the API (the dev server and deployments proxy it). */
export const API_BASE = '/api';

export const api = createClient<paths>({ baseUrl: API_BASE });

type Schemas = components['schemas'];
export type Project = Schemas['Project'];
export type ProjectCreate = Schemas['ProjectCreate'];
export type ProjectUpdate = Schemas['ProjectUpdate'];
export type Problem = Schemas['Problem'];
export type ValidationProblem = Schemas['ValidationProblem'];
export type WorkflowSummary = Schemas['WorkflowSummary'];
export type Workflow = Schemas['Workflow'];
export type Issue = Schemas['Issue'];
export type IssueCreate = Schemas['IssueCreate'];
export type IssueUpdate = Schemas['IssueUpdate'];
export type IssueType = Schemas['IssueType'];
export type CustomField = Schemas['CustomField'];
export type Stage = Schemas['Stage'];
export type StageCategory = Schemas['StageCategory'];
export type BlobInfo = Schemas['Blob'];
export type Comment = Schemas['Comment'];

/** A one-line message for an error response. */
export function describeProblem(problem: Problem | ValidationProblem): string {
	const fields = 'errors' in problem ? (problem.errors ?? []) : [];
	if (fields.length > 0) {
		return fields
			.map((e) => (e.pointer ? `${e.pointer.slice(1)}: ${e.detail}` : e.detail))
			.join('; ');
	}
	return problem.detail ?? problem.title;
}

/**
 * Returns the data of a successful response, or throws a SvelteKit error that
 * shows the problem. Meant for load functions; also covers statuses the spec
 * doesn't list, such as 500. Not for operations that answer 204 No Content.
 */
export async function unwrap<T>(
	request: Promise<{ data?: T; error?: unknown; response: Response }>
): Promise<T> {
	const { data, error: problem, response } = await request;
	if (data === undefined) {
		const message = problem ? describeProblem(problem as Problem) : response.statusText;
		error(response.status, message);
	}
	return data;
}
