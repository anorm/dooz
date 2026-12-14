<script lang="ts">
	import { resolve } from '$app/paths';
	import EmptyState from '#lib/components/EmptyState.svelte';
	import type { CustomField } from '#lib/api/client.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	let workflowNames = $derived(new Map(data.workflows.map((w) => [w.id, w.name])));

	const TYPE_LABELS: Record<CustomField['type'], string> = { str: 'Text', int: 'Whole number' };
</script>

<svelte:head><title>Issue types · Dooz</title></svelte:head>

<h2 class="text-title font-bold">Issue types</h2>
<p class="mt-1 mb-6 max-w-3xl text-ink-500">
	Issue types such as Bug or Feature are shared by all projects, and each follows a workflow. They
	are defined in YAML or JSON files on the server.
</p>

{#if data.issueTypes.length === 0}
	<EmptyState title="No issue types yet">
		Put issue type files in <code class="font-mono">$DOOZ_CONFIG/issuetypes</code> on the server and restart
		the backend.
	</EmptyState>
{:else}
	<ul class="divide-y divide-ink-200 rounded-2xl border border-ink-200 bg-white">
		{#each data.issueTypes as issueType (issueType.id)}
			{@const fields = Object.entries(issueType.fields)}
			<li class="flex items-start gap-6 px-5 py-4">
				<div class="min-w-0 flex-1">
					<div class="flex items-baseline gap-3">
						<span class="text-heading font-bold">{issueType.name}</span>
						<span class="font-mono text-small text-ink-500">{issueType.id}</span>
					</div>
					{#if issueType.description}
						<p class="mt-0.5 truncate text-ink-500">{issueType.description}</p>
					{/if}
					{#if fields.length === 0}
						<p class="mt-2 text-small text-ink-400">No custom fields</p>
					{:else}
						<ul class="mt-2 flex flex-wrap gap-1.5" aria-label="Custom fields">
							{#each fields as [id, field] (id)}
								<li
									class="flex items-baseline gap-1.5 rounded-md bg-ink-100 px-2 py-0.5 text-small"
									title={id}
								>
									<span class="font-medium text-ink-800">{field.name}</span>
									<span class="text-ink-500">{TYPE_LABELS[field.type]}</span>
									{#if field.required}
										<span class="font-medium text-violet-700">Required</span>
									{/if}
									{#if field.default !== null}
										<span class="text-ink-500">
											Default <span class="font-mono text-ink-700">
												{JSON.stringify(field.default)}
											</span>
										</span>
									{/if}
									{#if field.hidden}
										<span class="font-medium text-ink-500 italic">Hidden</span>
									{/if}
								</li>
							{/each}
						</ul>
					{/if}
				</div>
				<div class="shrink-0 text-right">
					<p class="text-small text-ink-500">Workflow</p>
					<a
						href={resolve('/settings/workflows/[id]', { id: issueType.workflow })}
						class="font-medium text-violet-700 hover:text-violet-900 hover:underline"
					>
						{workflowNames.get(issueType.workflow) ?? issueType.workflow} →
					</a>
				</div>
			</li>
		{/each}
	</ul>
{/if}
