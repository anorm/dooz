<script lang="ts">
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { api, describeProblem, type ProjectUpdate } from '#lib/api/client.ts';
	import ProjectKey from '#lib/components/ProjectKey.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	let project = $derived(data.project);

	// The inputs hold strings; an empty repository is sent as null (no
	// repository). The key can't change: it is part of every issue key.
	// svelte-ignore state_referenced_locally
	let form = $state({
		name: data.project.name,
		description: data.project.description,
		repository: data.project.repository ?? ''
	});
	let message = $state('');
	let saving = $state(false);

	async function save(event: SubmitEvent) {
		event.preventDefault();
		// Send only what changed.
		const body: ProjectUpdate = {};
		if (form.name !== project.name) body.name = form.name;
		if (form.description !== project.description) body.description = form.description;
		const repository = form.repository.trim() || null;
		if (repository !== (project.repository ?? null)) body.repository = repository;
		if (Object.keys(body).length > 0) {
			saving = true;
			const { error } = await api.PATCH('/projects/{projectKey}', {
				params: { path: { projectKey: project.key } },
				body
			});
			saving = false;
			if (error) {
				message = describeProblem(error);
				return;
			}
		}
		await goto(resolve('/projects'));
	}

	const input =
		'w-full rounded-lg border border-ink-300 bg-white px-3 py-2 font-normal placeholder:text-ink-400 focus:border-violet-600 focus:outline-none';
</script>

<svelte:head><title>Edit {project.name} · Dooz</title></svelte:head>

<div class="mx-auto max-w-xl">
	<a href={resolve('/projects')} class="text-ink-500 hover:text-ink-950">← Projects</a>
	<h1 class="page-title mt-2 mb-6">Edit project</h1>

	<form onsubmit={save} class="grid gap-5 rounded-2xl border border-ink-200 bg-white p-6">
		<label class="grid gap-1.5 font-medium">
			Name
			<input bind:value={form.name} placeholder="Dooz" required maxlength="200" class={input} />
		</label>
		<div class="grid gap-1.5">
			<span class="font-medium">Key</span>
			<span><ProjectKey key={project.key} /></span>
			<p class="text-small text-ink-500">Cannot be changed: it is part of every issue key.</p>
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
			<button disabled={saving} class="btn-primary">Save</button>
		</div>
	</form>
</div>
