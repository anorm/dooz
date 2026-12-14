<script lang="ts">
	// A modal confirmation, on the native <dialog>: it keeps focus inside,
	// and Escape or Cancel closes it without confirming.
	import type { Snippet } from 'svelte';

	let {
		open = $bindable(false),
		title,
		confirmLabel,
		danger = false,
		busy = false,
		onconfirm,
		children
	}: {
		open?: boolean;
		title: string;
		confirmLabel: string;
		/** Style the confirm button as destructive. */
		danger?: boolean;
		/** Disable the buttons, e.g. while the action runs. */
		busy?: boolean;
		onconfirm: () => void;
		children: Snippet;
	} = $props();

	let dialog: HTMLDialogElement;
	const titleId = $props.id();

	$effect(() => {
		if (open && !dialog.open) dialog.showModal();
		if (!open && dialog.open) dialog.close();
	});
</script>

<dialog
	bind:this={dialog}
	aria-labelledby={titleId}
	onclose={() => (open = false)}
	class="m-auto w-full max-w-md rounded-2xl border border-ink-200 bg-white p-6 text-ink-950 shadow-xl backdrop:bg-ink-950/40"
>
	<h2 id={titleId} class="text-title font-bold">{title}</h2>
	<div class="mt-2 text-ink-600">{@render children()}</div>
	<div class="mt-6 flex justify-end gap-3">
		<button type="button" class="btn-secondary" disabled={busy} onclick={() => (open = false)}>
			Cancel
		</button>
		<button
			type="button"
			class={danger ? 'btn-danger' : 'btn-primary'}
			disabled={busy}
			onclick={onconfirm}
		>
			{confirmLabel}
		</button>
	</div>
</dialog>
