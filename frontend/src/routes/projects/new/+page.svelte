<script lang="ts">
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { api, describeProblem, type ProjectCreate } from '#lib/api/client.ts';
	import { suggestKey } from '#lib/project-key.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	// The inputs hold strings; an empty repository is sent as null (no repository).
	let form = $state({ key: '', name: '', description: '', repository: '' });
	let message = $state('');
	// The key follows the name until the user types a key of their own;
	// clearing the key makes it follow the name again.
	let keyEdited = $state(false);

	function setName(name: string) {
		form.name = name;
		if (!keyEdited) form.key = suggestKey(name, data.takenKeys);
	}

	function setKey(key: string) {
		form.key = key.toUpperCase();
		keyEdited = form.key !== '';
		if (!keyEdited) form.key = suggestKey(form.name, data.takenKeys);
	}
	let saving = $state(false);

	async function create(event: SubmitEvent) {
		event.preventDefault();
		saving = true;
		const body: ProjectCreate = { ...form, repository: form.repository.trim() || null };
		const { data: project, error } = await api.POST('/projects', { body });
		saving = false;
		if (error) {
			message = describeProblem(error);
			return;
		}
		await goto(resolve('/projects/[key]/issues', { key: project.key }));
	}

	const input =
		'w-full rounded-lg border border-ink-300 bg-white px-3 py-2 font-normal placeholder:text-ink-400 focus:border-violet-600 focus:outline-none';
</script>

<div class="mx-auto max-w-xl">
	<a href={resolve('/projects')} class="text-ink-500 hover:text-ink-950">← Projects</a>
	<h1 class="page-title mt-2 mb-6">New project</h1>

	<form onsubmit={create} class="grid gap-5 rounded-2xl border border-ink-200 bg-white p-6">
		<label class="grid gap-1.5 font-medium">
			Name
			<input
				bind:value={() => form.name, setName}
				placeholder="Dooz"
				required
				maxlength="200"
				class={input}
			/>
		</label>
		<div class="grid gap-1.5">
			<label class="grid gap-1.5 font-medium">
				Key
				<input
					bind:value={() => form.key, setKey}
					placeholder="DOOZ"
					required
					pattern="[A-Z][A-Z0-9]{'{1,9}'}"
					maxlength="10"
					aria-describedby="key-hint"
					class="{input} font-mono"
				/>
			</label>
			<p id="key-hint" class="text-small text-ink-500">
				{!keyEdited && form.key ? 'Suggested from the name. ' : ''}2–10 letters or digits, starting
				with a letter. Prefix of every issue key, e.g. DOOZ-42. Cannot be changed later.
			</p>
		</div>
		<label class="grid gap-1.5 font-medium">
			<span>Repository <span class="font-normal text-ink-500">(optional)</span></span>
			<input
				bind:value={form.repository}
				placeholder="https://github.com/example/dooz.git"
				class="{input} font-mono"
			/>
		</label>
		<label class="grid gap-1.5 font-medium">
			Description
			<textarea bind:value={form.description} rows="3" class={input}></textarea>
		</label>
		{#if message}<p class="text-error" role="alert">{message}</p>{/if}
		<div class="flex justify-end gap-3">
			<a href={resolve('/projects')} class="btn-secondary">Cancel</a>
			<button disabled={saving} class="btn-primary">Create project</button>
		</div>
	</form>
</div>
