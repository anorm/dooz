<script lang="ts">
	// An issue type's name as a small label. Issue types are config, so they
	// share one style: the name, not a colour, tells them apart.
	let { name }: { name: string } = $props();
</script>

<span
	class="rounded-md bg-ink-100 px-1.5 py-0.5 text-small font-semibold whitespace-nowrap text-ink-700"
>
	{name}
</span>
