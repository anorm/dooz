import { redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import type { PageLoad } from './$types';

// A project has no page of its own: it opens on its issues.
export const load: PageLoad = ({ params }) =>
	redirect(307, resolve('/projects/[key]/issues', { key: params.key }));
