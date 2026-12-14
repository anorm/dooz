<script lang="ts">
	// A Mermaid flowchart of a workflow's stages and transitions.
	import type { Workflow } from '#lib/api/client.ts';
	import { CURRENT_MARKER, workflowFlowchart } from '#lib/workflow-diagram.ts';
	import StageCategory from './StageCategory.svelte';

	/** current: the id of a stage to highlight, e.g. the stage an issue is in. */
	let { workflow, current }: { workflow: Workflow; current?: string } = $props();

	const uid = $props.id();
	let svg = $state('');
	let failed = $state(false);
	// A string, so the chart is only redrawn when it actually changes.
	let source = $derived(workflowFlowchart(workflow, current));
	let renders = 0;

	$effect(() => {
		const text = source;
		let cancelled = false;
		void (async () => {
			try {
				// Loaded on demand: Mermaid is large and only needed here.
				const { default: mermaid } = await import('mermaid');
				mermaid.initialize({
					startOnLoad: false,
					securityLevel: 'strict',
					theme: 'base',
					fontFamily: "'Inter Variable', ui-sans-serif, system-ui, sans-serif",
					themeVariables: { lineColor: '#746b8a', fontSize: '14px' },
					flowchart: { curve: 'basis', padding: 12 }
				});
				// A new id each time: Mermaid removes any element that already has
				// the id, which would be the chart on screen.
				const result = await mermaid.render(`workflow-diagram-${uid}-${++renders}`, text);
				if (!cancelled) {
					svg = result.svg;
					failed = false;
				}
			} catch (e) {
				console.error('Cannot draw the workflow diagram', e);
				if (!cancelled) failed = true;
			}
		})();
		return () => {
			cancelled = true;
		};
	});
</script>

<figure class="rounded-2xl border border-ink-200 bg-white p-6">
	{#if failed}
		<p class="text-ink-500">The diagram could not be drawn.</p>
	{:else if svg}
		<div
			class="flex justify-center overflow-x-auto [&_svg]:h-auto [&_svg]:max-w-full"
			role="img"
			aria-label="Flowchart of the stages of {workflow.name} and the transitions between them{current
				? `, with the current stage, ${workflow.stages.find((s) => s.id === current)?.name}, marked`
				: ''}"
		>
			<!-- eslint-disable-next-line svelte/no-at-html-tags -- Mermaid output, rendered with securityLevel 'strict' from escaped names -->
			{@html svg}
		</div>
	{:else}
		<div class="h-32 animate-pulse rounded-lg bg-ink-50"></div>
	{/if}
	<figcaption class="mt-4 flex flex-wrap items-center gap-3 text-small text-ink-500">
		Stage categories:
		<StageCategory category="todo" />
		<StageCategory category="in_progress" />
		<StageCategory category="done" />
		{#if current}
			<span class="flex items-center gap-1.5">
				<span
					class="rounded-md border-2 border-spark px-1.5 font-bold text-ink-700"
					aria-hidden="true"
				>
					{CURRENT_MARKER}
				</span>
				Current stage
			</span>
		{/if}
		<span class="ml-auto">Arrows show the allowed moves.</span>
	</figcaption>
</figure>
