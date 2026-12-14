<script lang="ts">
	import { goto, invalidateAll } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { api, describeProblem, type IssueUpdate } from '#lib/api/client.ts';
	import { moveTargets } from '#lib/board.ts';
	import Comments from '#lib/components/Comments.svelte';
	import ConfirmDialog from '#lib/components/ConfirmDialog.svelte';
	import CopyButton from '#lib/components/CopyButton.svelte';
	import IssueTypeLabel from '#lib/components/IssueTypeLabel.svelte';
	import Markdown from '#lib/components/Markdown.svelte';
	import MarkdownEditor from '#lib/components/MarkdownEditor.svelte';
	import ProjectKey from '#lib/components/ProjectKey.svelte';
	import StageCategory from '#lib/components/StageCategory.svelte';
	import WorkflowDiagram from '#lib/components/WorkflowDiagram.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	let { project, issueType, workflow } = $derived(data);
	// Updated in place after a move; reloading brings back the server's state.
	let issue = $derived(data.issue);

	let stage = $derived(workflow.stages.find((s) => s.id === issue.stage)!);
	let targets = $derived(moveTargets(workflow, issue.stage));
	// Hidden fields are for API clients, not for people.
	let fields = $derived(Object.entries(issueType.fields).filter(([, field]) => !field.hidden));

	let moving = $state(false);
	let message = $state('');

	async function move(to: string) {
		moving = true;
		message = '';
		const { data: updated, error } = await api.PATCH('/issues/{issueKey}', {
			params: { path: { issueKey: issue.key } },
			body: { stage: to }
		});
		moving = false;
		if (error) {
			message = `Not moved. ${describeProblem(error)}`;
			await invalidateAll();
			return;
		}
		issue = updated;
	}

	// Editing: the inputs, starting from the issue. Only what changed is sent.
	type Draft = {
		title: string;
		description: string;
		fields: Record<string, string | number | null>;
	};
	let draft = $state<Draft | null>(null);
	let errors = $state<Record<string, string>>({});
	let saving = $state(false);
	// Images still uploading into the description; saving waits for them.
	let uploading = $state(false);
	let saveMessage = $state('');

	function startEditing() {
		errors = {};
		saveMessage = '';
		draft = {
			title: issue.title,
			description: issue.description,
			fields: Object.fromEntries(fields.map(([id]) => [id, issue.fields[id] ?? null]))
		};
	}

	async function save(event: SubmitEvent) {
		event.preventDefault();
		if (!draft) return;
		const body: IssueUpdate = {};
		if (draft.title !== issue.title) body.title = draft.title;
		if (draft.description !== issue.description) body.description = draft.description;
		const changedFields: NonNullable<IssueUpdate['fields']> = {};
		for (const [id, field] of fields) {
			const input = draft.fields[id];
			// An empty input means no value.
			const value =
				input === '' || input === null || input === undefined
					? null
					: field.type === 'int'
						? Number(input)
						: input;
			if (value !== (issue.fields[id] ?? null)) changedFields[id] = value;
		}
		if (Object.keys(changedFields).length > 0) body.fields = changedFields;
		if (Object.keys(body).length === 0) {
			draft = null;
			return;
		}
		saving = true;
		errors = {};
		saveMessage = '';
		const { data: updated, error } = await api.PATCH('/issues/{issueKey}', {
			params: { path: { issueKey: issue.key } },
			body
		});
		saving = false;
		if (error) {
			const fieldErrors = 'errors' in error ? (error.errors ?? []) : [];
			errors = Object.fromEntries(fieldErrors.map((e) => [e.pointer, e.detail]));
			saveMessage =
				fieldErrors.length > 0 ? 'Please fix the marked fields.' : describeProblem(error);
			return;
		}
		issue = updated;
		draft = null;
	}

	// Deleting.
	let confirmingDelete = $state(false);
	let deleting = $state(false);

	async function deleteIssue() {
		deleting = true;
		const { error } = await api.DELETE('/issues/{issueKey}', {
			params: { path: { issueKey: issue.key } }
		});
		deleting = false;
		confirmingDelete = false;
		if (error) {
			message = `Not deleted. ${describeProblem(error)}`;
			return;
		}
		await goto(resolve('/projects/[key]/issues', { key: project.key }));
	}

	const input =
		'w-full rounded-lg border border-ink-300 bg-white px-3 py-2 font-normal placeholder:text-ink-400 focus:border-violet-600 focus:outline-none aria-invalid:border-error';

	const when = (iso: string) =>
		new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
</script>

<svelte:head><title>{issue.key} {issue.title} · Dooz</title></svelte:head>

<a
	href={resolve('/projects/[key]/issues', { key: project.key })}
	class="text-ink-500 hover:text-ink-950"
>
	← {project.name} board
</a>

<form id="edit-issue" onsubmit={save}></form>

<div class="mt-3 mb-7">
	<div class="flex items-center gap-2.5">
		<ProjectKey key={issue.key} />
		<IssueTypeLabel name={issueType.name} />
		{#if !draft}
			<button type="button" class="btn-secondary ml-auto px-3 py-1.5" onclick={startEditing}>
				Edit
			</button>
		{/if}
	</div>
	{#if draft}
		<label class="mt-3 grid max-w-4xl gap-1.5 font-medium">
			Title
			<input
				form="edit-issue"
				bind:value={draft.title}
				required
				maxlength="500"
				aria-invalid={errors['/title'] ? true : undefined}
				class="{input} font-display text-title font-semibold"
			/>
			{#if errors['/title']}<span class="text-small font-normal text-error">
					{errors['/title']}
				</span>{/if}
		</label>
	{:else}
		<h1 class="page-title mt-2 max-w-4xl">{issue.title}</h1>
	{/if}
</div>

<div class="grid items-start gap-8 lg:grid-cols-[minmax(0,1fr)_24rem]">
	<div class="grid gap-6">
		<section class="rounded-2xl border border-ink-200 bg-white p-6">
			{#if draft}
				<div class="grid gap-1.5">
					<label for="issue-description" class="text-heading font-bold">Description</label>
					<MarkdownEditor
						id="issue-description"
						form="edit-issue"
						bind:value={draft.description}
						bind:uploading
						rows={10}
						class={input}
					/>
				</div>
			{:else}
				<div class="mb-2 flex items-center gap-2">
					<h2 class="text-heading font-bold">Description</h2>
					{#if issue.description}
						<CopyButton text={issue.description} label="Copy description" />
					{/if}
				</div>
				{#if issue.description}
					<Markdown text={issue.description} />
				{:else}
					<p class="text-ink-400">No description.</p>
				{/if}
			{/if}
		</section>

		{#if fields.length > 0}
			<section class="rounded-2xl border border-ink-200 bg-white p-6">
				<h2 class="mb-3 text-heading font-bold">Fields</h2>
				{#if draft}
					<div class="grid gap-4">
						{#each fields as [id, field] (id)}
							{@const error = errors[`/fields/${id}`]}
							<label class="grid gap-1.5 font-medium">
								<span>
									{field.name}
									{#if !field.required}<span class="font-normal text-ink-500">(optional)</span>{/if}
								</span>
								<input
									form="edit-issue"
									type={field.type === 'int' ? 'number' : 'text'}
									step={field.type === 'int' ? 1 : undefined}
									bind:value={draft.fields[id]}
									required={field.required}
									aria-invalid={error ? true : undefined}
									class={input}
								/>
								{#if error}<span class="text-small font-normal text-error">{error}</span>{/if}
							</label>
						{/each}
					</div>
				{:else}
					<dl class="grid grid-cols-[minmax(8rem,max-content)_1fr] gap-x-6 gap-y-2.5">
						{#each fields as [id, field] (id)}
							{@const value = issue.fields[id]}
							<dt class="text-ink-500">{field.name}</dt>
							<dd>
								{#if value === null || value === undefined}
									<span class="text-ink-400">No value</span>
								{:else}
									{value}
								{/if}
							</dd>
						{/each}
					</dl>
				{/if}
			</section>
		{/if}

		{#if draft}
			<div class="flex items-center justify-end gap-3">
				{#if saveMessage}<p class="mr-auto text-error" role="alert">{saveMessage}</p>{/if}
				<button
					type="button"
					class="btn-secondary"
					disabled={saving}
					onclick={() => (draft = null)}
				>
					Cancel
				</button>
				<button form="edit-issue" class="btn-primary" disabled={saving || uploading}>Save</button>
			</div>
		{:else}
			<p class="flex flex-wrap gap-x-1.5 text-small text-ink-500">
				<span>Created {when(issue.createdAt)}</span>
				{#if issue.updatedAt !== issue.createdAt}
					<span>· Updated {when(issue.updatedAt)}</span>
				{/if}
			</p>
		{/if}

		<!-- Keyed: going to another issue starts its comments afresh. -->
		{#key issue.key}
			<Comments issueKey={issue.key} comments={data.comments} />
		{/key}
	</div>

	<aside class="grid gap-4">
		<section class="rounded-2xl border border-ink-200 bg-white p-5" aria-labelledby="stage-heading">
			<h2 id="stage-heading" class="text-small font-medium text-ink-500">Stage</h2>
			<div class="mt-1 flex items-center justify-between gap-3">
				<span class="text-heading font-bold">{stage.name}</span>
				<StageCategory category={stage.category} />
			</div>
			{#if targets.length > 0}
				<p class="mt-4 mb-2 text-small font-medium text-ink-500">Move to</p>
				<div class="flex flex-wrap gap-2">
					{#each targets as target (target.id)}
						<button
							type="button"
							class="btn-secondary px-3 py-1.5"
							disabled={moving}
							onclick={() => move(target.id)}
						>
							→ {target.name}
						</button>
					{/each}
				</div>
			{:else}
				<p class="mt-3 text-small text-ink-500">This stage has no transitions out of it.</p>
			{/if}
			{#if message}<p class="mt-3 text-small text-error" role="alert">{message}</p>{/if}
		</section>

		<div>
			<p class="mb-2 px-1 text-small text-ink-500">
				Workflow
				<a
					href={resolve('/settings/workflows/[id]', { id: workflow.id })}
					class="font-medium text-violet-700 hover:underline"
				>
					{workflow.name}
				</a>
			</p>
			<WorkflowDiagram {workflow} current={issue.stage} />
		</div>

		<button
			type="button"
			class="justify-self-start rounded-lg px-1 py-1 text-small font-semibold text-error hover:underline"
			onclick={() => (confirmingDelete = true)}
		>
			Delete issue…
		</button>
	</aside>
</div>

<ConfirmDialog
	bind:open={confirmingDelete}
	title="Delete {issue.key}?"
	confirmLabel="Delete issue"
	danger
	busy={deleting}
	onconfirm={deleteIssue}
>
	<p>
		<span class="font-medium text-ink-950">{issue.title}</span> will be deleted for good. This cannot
		be undone.
	</p>
</ConfirmDialog>
