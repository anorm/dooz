<script lang="ts">
	import { resolve } from '$app/paths';
	import EmptyState from '#lib/components/EmptyState.svelte';
	import ProjectKey from '#lib/components/ProjectKey.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<div class="mx-auto max-w-xl">
	<h1 class="page-title">Issues</h1>
	<p class="mt-1 mb-6 text-ink-500">Choose a project to see its board.</p>

	{#if data.projects.length === 0}
		<EmptyState title="No projects yet">
			<a
				href={resolve('/projects/new')}
				class="font-semibold text-violet-600 hover:text-violet-700"
			>
				Create the first one
			</a>
		</EmptyState>
	{:else}
		<ul class="divide-y divide-ink-200 rounded-2xl border border-ink-200 bg-white">
			{#each data.projects as project (project.key)}
				<li>
					<a
						href={resolve('/projects/[key]/issues', { key: project.key })}
						class="flex items-center gap-3 px-5 py-4 hover:bg-violet-50"
					>
						<ProjectKey key={project.key} />
						<span class="font-semibold">{project.name}</span>
					</a>
				</li>
			{/each}
		</ul>
	{/if}
</div>
