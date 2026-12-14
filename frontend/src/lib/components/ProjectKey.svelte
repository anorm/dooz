<script lang="ts">
	// A project key as a violet label (visual design: violet-700 on violet-100).
	let { key }: { key: string } = $props();
</script>

<span class="rounded-md bg-violet-100 px-2 py-1 font-mono text-small font-bold text-violet-700">
	{key}
</span>
