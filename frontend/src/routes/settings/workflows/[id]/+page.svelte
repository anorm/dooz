<script lang="ts">
	import { resolve } from '$app/paths';
	import StageCategory from '#lib/components/StageCategory.svelte';
	import WorkflowDiagram from '#lib/components/WorkflowDiagram.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	let workflow = $derived(data.workflow);
	// The stages that have properties, with them as [name, value] pairs.
	let withProperties = $derived(
		workflow.stages
			.map((stage) => ({ stage, properties: Object.entries(stage.properties ?? {}) }))
			.filter(({ properties }) => properties.length > 0)
	);
</script>

<svelte:head><title>{workflow.name} · Workflows · Dooz</title></svelte:head>

<a href={resolve('/settings/workflows')} class="text-ink-500 hover:text-ink-950">← Workflows</a>
<div class="mt-2 flex items-baseline gap-3">
	<h2 class="text-title font-bold">{workflow.name}</h2>
	<span class="font-mono text-small text-ink-500">{workflow.id}</span>
</div>
{#if workflow.description}
	<p class="mt-1 max-w-3xl text-ink-500">{workflow.description}</p>
{/if}

<div class="mt-6">
	<WorkflowDiagram {workflow} />
</div>

{#if withProperties.length > 0}
	<h3 class="mt-8 mb-1 text-heading font-bold">Stage properties</h3>
	<p class="mb-3 max-w-3xl text-ink-500">
		Extra information for clients such as add-ons. Dooz shows them as written in the workflow file.
	</p>
	<div class="grid gap-4">
		{#each withProperties as { stage, properties } (stage.id)}
			<section
				class="rounded-2xl border border-ink-200 bg-white p-5"
				aria-labelledby="stage-{stage.id}"
			>
				<div class="mb-3 flex items-center gap-3">
					<h4 id="stage-{stage.id}" class="font-bold">{stage.name}</h4>
					<StageCategory category={stage.category} />
					<span class="font-mono text-small text-ink-500">{stage.id}</span>
				</div>
				<dl class="grid grid-cols-[minmax(8rem,max-content)_1fr] gap-x-6 gap-y-3">
					{#each properties as [name, value] (name)}
						<dt class="font-mono text-small text-ink-500">{name}</dt>
						<dd>
							{#if typeof value === 'number'}
								<span class="font-mono">{value}</span>
							{:else}
								<pre
									class="rounded-lg bg-ink-50 px-3 py-2 font-mono text-small whitespace-pre-wrap text-ink-800">{value}</pre>
							{/if}
						</dd>
					{/each}
				</dl>
			</section>
		{/each}
	</div>
{/if}
