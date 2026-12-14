<script lang="ts">
	// A project's repository URL, shortened, with a button that copies the
	// full URL.
	import CopyButton from './CopyButton.svelte';

	let { url, class: className = '' }: { url: string; class?: string } = $props();

	/** "https://github.com/alv/dooz.git" → "github.com/alv/dooz" */
	let short = $derived(url.replace(/^[a-z+]+:\/\//, '').replace(/\.git$/, ''));
</script>

<div class="flex min-w-0 items-center gap-1 {className}">
	<p class="truncate font-mono text-small text-ink-500" title={url}>⎇ {short}</p>
	<!-- relative z-10: above a link that covers its card. -->
	<CopyButton text={url} label="Copy repository URL" class="relative z-10" />
</div>
