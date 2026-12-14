<script lang="ts">
	import { resolve } from '$app/paths';
	import ActionMenu from '#lib/components/ActionMenu.svelte';
	import EmptyState from '#lib/components/EmptyState.svelte';
	import ProjectKey from '#lib/components/ProjectKey.svelte';
	import RepositoryUrl from '#lib/components/RepositoryUrl.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<div class="mb-7 flex items-end justify-between">
	<div>
		<h1 class="page-title">Projects</h1>
		<p class="mt-1 text-ink-500 tabular-nums">
			{data.projects.length}
			{data.projects.length === 1 ? 'project' : 'projects'}
		</p>
	</div>
	<a href={resolve('/projects/new')} class="btn-primary">+ New project</a>
</div>

{#if data.projects.length === 0}
	<EmptyState title="No projects yet">
		Create one for each git repository the Doozers should work on.
		<div class="mt-5">
			<a href={resolve('/projects/new')} class="btn-primary">+ New project</a>
		</div>
	</EmptyState>
{:else}
	<div class="grid grid-cols-[repeat(auto-fill,minmax(340px,1fr))] gap-5">
		{#each data.projects as project (project.key)}
			<!-- The name link covers the card, so that the whole card opens the
			     project; the ⋯ button sits above it. -->
			<article
				class="group relative flex min-h-56 flex-col rounded-2xl border border-ink-200 bg-white p-6 transition hover:border-violet-300 hover:shadow-md hover:shadow-violet-100"
			>
				<div class="flex items-center gap-3 pr-8">
					<ProjectKey key={project.key} />
					<a
						href={resolve('/projects/[key]/issues', { key: project.key })}
						class="truncate text-heading font-bold after:absolute after:inset-0 after:rounded-2xl focus-visible:outline-none focus-visible:after:outline-2 focus-visible:after:outline-violet-600"
					>
						{project.name}
					</a>
				</div>
				<ActionMenu
					label="Actions for {project.key}"
					items={[{ label: 'Edit', href: resolve('/projects/[key]/edit', { key: project.key }) }]}
					class="absolute top-5 right-5 z-10"
				/>
				<p class="mt-3 mb-4 line-clamp-3 text-ink-500">
					{project.description || 'No description.'}
				</p>
				{#if project.repository}
					<RepositoryUrl url={project.repository} class="mt-auto" />
				{:else}
					<p class="mt-auto text-small text-ink-400">No repository</p>
				{/if}
			</article>
		{/each}

		<a
			href={resolve('/projects/new')}
			class="flex min-h-56 flex-col items-center justify-center gap-1 rounded-2xl border-2 border-dashed border-ink-300 text-ink-500 hover:border-violet-400 hover:text-violet-700"
		>
			<span class="text-4xl text-violet-400">+</span>
			<span class="font-semibold">New project</span>
			<span class="text-small">One project per git repository</span>
		</a>
	</div>
{/if}
