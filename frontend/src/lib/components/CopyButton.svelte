<script lang="ts">
	// An icon button that copies a text to the clipboard, then shows a check
	// mark (and announces "Copied" to screen readers) for a moment.
	let {
		text,
		label,
		class: className = ''
	}: {
		text: string;
		/** Accessible name, e.g. "Copy repository URL". */
		label: string;
		class?: string;
	} = $props();

	let status = $state<'idle' | 'copied' | 'failed'>('idle');
	let timer: ReturnType<typeof setTimeout> | undefined;

	async function copy() {
		try {
			await writeText(text);
			status = 'copied';
		} catch {
			status = 'failed';
		}
		clearTimeout(timer);
		timer = setTimeout(() => (status = 'idle'), 2000);
	}

	// navigator.clipboard exists only on https and localhost; elsewhere (Dooz
	// served over plain http on a LAN) fall back to the old copy command.
	async function writeText(value: string) {
		if (navigator.clipboard) return navigator.clipboard.writeText(value);
		const area = document.createElement('textarea');
		area.value = value;
		area.style.position = 'fixed';
		area.style.opacity = '0';
		document.body.append(area);
		area.select();
		const ok = document.execCommand('copy');
		area.remove();
		if (!ok) throw new Error('Copy failed');
	}
</script>

<button
	type="button"
	onclick={copy}
	aria-label={label}
	title={status === 'copied' ? 'Copied' : status === 'failed' ? 'Could not copy' : label}
	class="inline-flex size-6 shrink-0 items-center justify-center rounded-md text-ink-500 hover:bg-ink-100 hover:text-ink-950 {className}"
>
	<svg
		viewBox="0 0 16 16"
		class="size-3.5"
		fill="none"
		stroke="currentColor"
		stroke-width="1.5"
		stroke-linecap="round"
		stroke-linejoin="round"
		aria-hidden="true"
	>
		{#if status === 'copied'}
			<path d="M3 8.5l3 3 7-7" />
		{:else if status === 'failed'}
			<path d="M4 4l8 8M12 4l-8 8" />
		{:else}
			<rect x="5.5" y="5.5" width="8" height="8" rx="1.5" />
			<path d="M10.5 5.5V3.5a1 1 0 0 0-1-1h-6a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2" />
		{/if}
	</svg>
</button>
<span class="sr-only" role="status">
	{status === 'copied' ? 'Copied' : status === 'failed' ? 'Could not copy' : ''}
</span>
