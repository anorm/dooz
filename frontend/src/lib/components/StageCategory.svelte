<script lang="ts">
	import type { StageCategory } from '#lib/api/client.ts';

	// Always a text label, so the category never depends on colour alone.
	const STYLES: Record<StageCategory, { label: string; classes: string }> = {
		todo: { label: 'To do', classes: 'bg-ink-100 text-ink-700' },
		in_progress: { label: 'In progress', classes: 'bg-violet-100 text-violet-700' },
		done: { label: 'Done', classes: 'bg-violet-700 text-white' }
	};

	let { category }: { category: StageCategory } = $props();
	let style = $derived(STYLES[category]);
</script>

<span class="rounded-md px-2 py-0.5 text-small font-semibold {style.classes}">{style.label}</span>
