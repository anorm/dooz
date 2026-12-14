<script lang="ts">
	// A Markdown text area that takes images and videos: paste or drop them,
	// or pick them with the button. Each file is uploaded and a link to it is
	// inserted at the cursor, e.g. ![Screenshot](/blobs/….png).
	import { tick } from 'svelte';
	import { api, describeProblem, type BlobInfo } from '#lib/api/client.ts';
	import Markdown from './Markdown.svelte';

	let {
		value = $bindable(),
		uploading = $bindable(false),
		id,
		form,
		rows = 6,
		placeholder,
		onkeydown,
		class: className = ''
	}: {
		value: string;
		/** Whether files are still uploading; don't save until they are done. */
		uploading?: boolean;
		id?: string;
		/** The id of the form the text area belongs to, if it is outside it. */
		form?: string;
		rows?: number;
		placeholder?: string;
		/** Key presses in the text area, e.g. for a shortcut that submits. */
		onkeydown?: (event: KeyboardEvent) => void;
		class?: string;
	} = $props();

	// The types the backend accepts.
	const ACCEPT = 'image/jpeg,image/png,image/gif,image/webp,image/svg+xml,video/mp4,video/webm';

	let textarea = $state<HTMLTextAreaElement>();
	let picker = $state<HTMLInputElement>();
	let pending = $state(0);
	let message = $state('');
	let dragging = $state(false);
	let placeholders = 0;
	const uid = $props.id();
	const hintId = `${uid}-hint`;

	// Write or Preview. The text area stays in the page while previewing
	// (hidden), so that it still belongs to its form.
	let mode = $state<'write' | 'preview'>('write');
	// The preview is as tall as the text area was, so the page doesn't jump.
	let previewHeight = $state(0);
	let tabs = $state<Record<string, HTMLButtonElement>>({});

	async function show(next: 'write' | 'preview', focusTab = false) {
		if (next === mode) return;
		if (next === 'preview') previewHeight = textarea?.offsetHeight ?? 0;
		mode = next;
		await tick();
		if (focusTab) tabs[next]?.focus();
		else if (next === 'write') textarea?.focus();
	}

	// Arrow keys move between the tabs, as in any tab list.
	function ontabkeydown(event: KeyboardEvent) {
		if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
		event.preventDefault();
		const next =
			event.key === 'Home'
				? 'write'
				: event.key === 'End'
					? 'preview'
					: mode === 'write'
						? 'preview'
						: 'write';
		void show(next, true);
	}

	$effect(() => {
		uploading = pending > 0;
	});

	async function upload(file: File): Promise<BlobInfo> {
		const { data, error } = await api.POST('/blobs', {
			// The body is the file itself.
			body: file as unknown as string,
			bodySerializer: (body) => body,
			headers: { 'content-type': 'application/octet-stream' }
		});
		if (error) throw new Error(describeProblem(error));
		return data;
	}

	/** Inserts text at the cursor (replacing any selection). */
	async function insert(text: string) {
		const el = textarea!;
		const start = el.selectionStart ?? value.length;
		const end = el.selectionEnd ?? value.length;
		const before = value.slice(0, start);
		// Images go on a line of their own.
		const prefix = before === '' || before.endsWith('\n') ? '' : '\n';
		value = before + prefix + text + value.slice(end);
		await tick();
		const caret = start + prefix.length + text.length;
		el.setSelectionRange(caret, caret);
	}

	async function addFiles(files: File[]) {
		message = '';
		await Promise.all(
			files.map(async (file) => {
				const alt = file.name.replace(/\.[^.]*$/, '').replace(/[[\]\\]/g, '') || 'Image';
				// A placeholder marks the spot while the file uploads.
				const placeholder = `![Uploading ${alt}… (${++placeholders})]()`;
				await insert(placeholder + '\n');
				pending++;
				try {
					const blob = await upload(file);
					value = value.replace(placeholder, `![${alt}](${blob.url})`);
				} catch (e) {
					value = value.replace(placeholder + '\n', '').replace(placeholder, '');
					message = `Could not upload ${file.name}: ${(e as Error).message}`;
				} finally {
					pending--;
				}
			})
		);
	}

	function onpaste(event: ClipboardEvent) {
		const files = [...(event.clipboardData?.files ?? [])];
		if (files.length === 0) return; // plain text: the normal paste
		event.preventDefault();
		void addFiles(files);
	}

	function ondrop(event: DragEvent) {
		dragging = false;
		const files = [...(event.dataTransfer?.files ?? [])];
		if (files.length === 0) return; // dragged text: the normal drop
		event.preventDefault();
		void addFiles(files);
	}

	function hasFiles(event: DragEvent) {
		return event.dataTransfer?.types.includes('Files') ?? false;
	}
</script>

<div class="grid gap-1.5">
	<div role="tablist" aria-label="Editor mode" class="flex gap-1">
		{#each [['write', 'Write'], ['preview', 'Preview']] as const as [value, label] (value)}
			<button
				bind:this={tabs[value]}
				type="button"
				role="tab"
				id="{uid}-tab-{value}"
				aria-selected={mode === value}
				aria-controls="{uid}-panel-{value}"
				tabindex={mode === value ? 0 : -1}
				onclick={() => show(value)}
				onkeydown={ontabkeydown}
				class="rounded-md px-2.5 py-1 text-small font-semibold {mode === value
					? 'bg-violet-100 text-violet-800'
					: 'text-ink-500 hover:bg-ink-100 hover:text-ink-950'}"
			>
				{label}
			</button>
		{/each}
	</div>
	<div
		id="{uid}-panel-preview"
		role="tabpanel"
		aria-labelledby="{uid}-tab-preview"
		hidden={mode !== 'preview'}
		class="overflow-auto rounded-lg border border-ink-200 bg-white px-3 py-2"
		style:min-height="{previewHeight}px"
	>
		{#if mode === 'preview'}
			{#if value.trim()}
				<Markdown text={value} />
			{:else}
				<p class="text-ink-400">Nothing to preview.</p>
			{/if}
		{/if}
	</div>
	<div
		id="{uid}-panel-write"
		role="tabpanel"
		aria-labelledby="{uid}-tab-write"
		hidden={mode !== 'write'}
		class="grid"
	>
		<textarea
			{id}
			bind:this={textarea}
			bind:value
			{form}
			{rows}
			{placeholder}
			{onkeydown}
			{onpaste}
			{ondrop}
			ondragover={(e) => {
				if (!hasFiles(e)) return;
				e.preventDefault();
				dragging = true;
			}}
			ondragleave={() => (dragging = false)}
			aria-describedby={hintId}
			class="{className} {dragging ? 'border-violet-600 bg-violet-50' : ''}"></textarea>
	</div>
	<div id={hintId} class="flex flex-wrap items-center gap-x-1 text-small font-normal text-ink-500">
		<span class:invisible={mode !== 'write'}>
			Markdown. Paste or drop images and videos, or <button
				type="button"
				class="font-medium text-violet-700 hover:underline"
				onclick={() => picker?.click()}
			>
				choose files
			</button>.
		</span>
		{#if pending > 0}
			<span class="ml-auto" role="status">
				Uploading {pending}
				{pending === 1 ? 'file' : 'files'}…
			</span>
		{/if}
	</div>
	{#if message}<p class="text-small font-normal text-error" role="alert">{message}</p>{/if}
	<input
		bind:this={picker}
		type="file"
		accept={ACCEPT}
		multiple
		hidden
		onchange={(e) => {
			const input = e.currentTarget;
			void addFiles([...(input.files ?? [])]);
			input.value = '';
		}}
	/>
</div>
