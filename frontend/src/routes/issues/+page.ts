import { redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { api, unwrap } from '#lib/api/client.ts';
import { rememberedProject } from '#lib/current-project.ts';
import type { PageLoad } from './$types';

// Issues are shown for one project at a time: the last one visited, or the
// one the user picks here.
export const load: PageLoad = async ({ fetch }) => {
	const key = rememberedProject();
	if (key) redirect(307, resolve('/projects/[key]/issues', { key }));
	return { projects: await unwrap(api.GET('/projects', { fetch })) };
};
