<script lang="ts">
	import { untrack } from 'svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { api, describeProblem, type IssueCreate, type IssueType } from '#lib/api/client.ts';
	import MarkdownEditor from '#lib/components/MarkdownEditor.svelte';
	import ProjectKey from '#lib/components/ProjectKey.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	let project = $derived(data.project);

	// The form starts from the first issue type; choosing a type resets the fields.
	let typeId = $state(untrack(() => data.issueTypes[0]?.id ?? ''));
	let issueType = $derived(data.issueTypes.find((t) => t.id === typeId));
	let title = $state('');
	let description = $state('');
	// Inputs for the visible custom fields, by field id, starting at their
	// defaults. Hidden fields are left out, so they get their default.
	let values = $state<Record<string, string | number | null>>(
		untrack(() => initialValues(data.issueTypes[0]))
	);
	let visibleFields = $derived(
		Object.entries(issueType?.fields ?? {}).filter(([, field]) => !field.hidden)
	);

	let errors = $state<Record<string, string>>({});
	let message = $state('');
	let saving = $state(false);
	// Images still uploading into the description; creating waits for them.
	let uploading = $state(false);

	function initialValues(type: IssueType | undefined) {
		return Object.fromEntries(
			Object.entries(type?.fields ?? {}).map(([id, field]) => [id, field.default ?? null])
		);
	}

	function chooseType(id: string) {
		typeId = id;
		values = initialValues(data.issueTypes.find((t) => t.id === id));
		errors = {};
	}

	async function create(event: SubmitEvent) {
		event.preventDefault();
		if (!issueType) return;
		saving = true;
		message = '';
		errors = {};
		const fields: IssueCreate['fields'] = {};
		for (const [id, field] of visibleFields) {
			const value = values[id];
			// An empty input means no value.
			fields[id] =
				value === '' || value === undefined ? null : field.type === 'int' ? Number(value) : value;
		}
		const { data: issue, error } = await api.POST('/projects/{projectKey}/issues', {
			params: { path: { projectKey: project.key } },
			body: { title, description, type: issueType.id, fields }
		});
		saving = false;
		if (error) {
			const fieldErrors = 'errors' in error ? (error.errors ?? []) : [];
			errors = Object.fromEntries(fieldErrors.map((e) => [e.pointer, e.detail]));
			message = fieldErrors.length > 0 ? 'Please fix the marked fields.' : describeProblem(error);
			return;
		}
		await goto(resolve('/projects/[key]/issues', { key: issue.project }));
	}

	const input =
		'w-full rounded-lg border border-ink-300 bg-white px-3 py-2 font-normal placeholder:text-ink-400 focus:border-violet-600 focus:outline-none aria-invalid:border-error';
</script>

<svelte:head><title>New issue · {project.key} · Dooz</title></svelte:head>

<div class="mx-auto max-w-xl">
	<a
		href={resolve('/projects/[key]/issues', { key: project.key })}
		class="text-ink-500 hover:text-ink-950"
	>
		← Board
	</a>
	<div class="mt-2 mb-6 flex items-center gap-3">
		<ProjectKey key={project.key} />
		<h1 class="page-title">New issue</h1>
	</div>

	<form onsubmit={create} class="grid gap-5 rounded-2xl border border-ink-200 bg-white p-6">
		<fieldset class="grid gap-1.5">
			<legend class="mb-1.5 font-medium">Type</legend>
			<div class="flex flex-wrap gap-2">
				{#each data.issueTypes as type (type.id)}
					<label
						class="cursor-pointer rounded-full border px-4 py-1.5 font-medium has-checked:border-violet-700 has-checked:bg-violet-700 has-checked:text-white has-focus-visible:outline-2 has-focus-visible:outline-violet-600 {typeId !==
						type.id
							? 'border-ink-300 text-ink-700 hover:border-ink-400'
							: ''}"
					>
						<input
							type="radio"
							name="type"
							value={type.id}
							checked={typeId === type.id}
							onchange={() => chooseType(type.id)}
							class="sr-only"
						/>
						{type.name}
					</label>
				{/each}
			</div>
			{#if issueType?.description}
				<span class="text-small text-ink-500">{issueType.description}</span>
			{/if}
			{#if errors['/type']}<span class="text-small text-error">{errors['/type']}</span>{/if}
		</fieldset>

		<label class="grid gap-1.5 font-medium">
			Title
			<input
				bind:value={title}
				required
				maxlength="500"
				aria-invalid={errors['/title'] ? true : undefined}
				class={input}
			/>
			{#if errors['/title']}<span class="text-small font-normal text-error">
					{errors['/title']}
				</span>{/if}
		</label>

		<div class="grid gap-1.5">
			<label for="new-issue-description" class="font-medium">Description</label>
			<MarkdownEditor
				id="new-issue-description"
				bind:value={description}
				bind:uploading
				class={input}
			/>
		</div>

		{#each visibleFields as [id, field] (`${typeId}/${id}`)}
			{@const error = errors[`/fields/${id}`]}
			<label class="grid gap-1.5 font-medium">
				<span>
					{field.name}
					{#if !field.required}<span class="font-normal text-ink-500">(optional)</span>{/if}
				</span>
				{#if field.type === 'int'}
					<input
						type="number"
						step="1"
						bind:value={values[id]}
						required={field.required}
						aria-invalid={error ? true : undefined}
						class={input}
					/>
				{:else}
					<input
						bind:value={values[id]}
						required={field.required}
						aria-invalid={error ? true : undefined}
						class={input}
					/>
				{/if}
				{#if error}<span class="text-small font-normal text-error">{error}</span>{/if}
			</label>
		{/each}

		{#if message}<p class="text-error" role="alert">{message}</p>{/if}
		<div class="flex justify-end gap-3">
			<a href={resolve('/projects/[key]/issues', { key: project.key })} class="btn-secondary">
				Cancel
			</a>
			<button disabled={saving || uploading || !issueType} class="btn-primary">Create issue</button>
		</div>
	</form>
</div>
