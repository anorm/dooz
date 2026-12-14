<script lang="ts">
	// Markdown text, with images and videos (see #lib/markdown.ts).
	import { renderMarkdown } from '#lib/markdown.ts';

	let { text, class: className = '' }: { text: string; class?: string } = $props();
	let html = $derived(renderMarkdown(text));
</script>

<!-- Safe: renderMarkdown never passes raw HTML through. -->
<!-- eslint-disable-next-line svelte/no-at-html-tags -->
<div class="markdown {className}">{@html html}</div>
