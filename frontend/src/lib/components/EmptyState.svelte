<script lang="ts">
	import type { Snippet } from 'svelte';
	import doozers from '#lib/assets/doozers.png';

	let { title, children }: { title: string; children?: Snippet } = $props();
</script>

<div
	class="flex flex-col items-center rounded-2xl border-2 border-dashed border-ink-300 px-6 py-12 text-center"
>
	<img src={doozers} alt="" class="size-28" />
	<p class="mt-4 font-display text-title font-semibold text-ink-950">{title}</p>
	{#if children}
		<div class="mt-1 text-ink-500">{@render children()}</div>
	{/if}
</div>
