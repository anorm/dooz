<script lang="ts">
	import { resolve } from '$app/paths';
	import EmptyState from '#lib/components/EmptyState.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head><title>Workflows · Dooz</title></svelte:head>

<h2 class="text-title font-bold">Workflows</h2>
<p class="mt-1 mb-6 max-w-3xl text-ink-500">
	A workflow is the set of stages an issue goes through and the transitions allowed between them.
	Workflows are shared by all projects, and are defined in YAML or JSON files on the server.
</p>

{#if data.workflows.length === 0}
	<EmptyState title="No workflows yet">
		Put workflow files in <code class="font-mono">$DOOZ_CONFIG/workflows</code> on the server and restart
		the backend.
	</EmptyState>
{:else}
	<ul class="divide-y divide-ink-200 rounded-2xl border border-ink-200 bg-white">
		{#each data.workflows as workflow (workflow.id)}
			<li>
				<a
					href={resolve('/settings/workflows/[id]', { id: workflow.id })}
					class="flex items-center gap-4 px-5 py-4 hover:bg-violet-50"
				>
					<div class="min-w-0 flex-1">
						<div class="flex items-baseline gap-3">
							<span class="text-heading font-bold">{workflow.name}</span>
							<span class="font-mono text-small text-ink-500">{workflow.id}</span>
						</div>
						{#if workflow.description}
							<p class="mt-0.5 truncate text-ink-500">{workflow.description}</p>
						{/if}
					</div>
					<span class="text-violet-600" aria-hidden="true">→</span>
				</a>
			</li>
		{/each}
	</ul>
{/if}
