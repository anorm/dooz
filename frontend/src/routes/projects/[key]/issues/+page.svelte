<script lang="ts">
	import { invalidateAll } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { api, describeProblem, type Issue, type Stage } from '#lib/api/client.ts';
	import { CATEGORIES, dropZones } from '#lib/board.ts';
	import ConfirmDialog from '#lib/components/ConfirmDialog.svelte';
	import EmptyState from '#lib/components/EmptyState.svelte';
	import IssueCard from '#lib/components/IssueCard.svelte';
	import ProjectKey from '#lib/components/ProjectKey.svelte';
	import RepositoryUrl from '#lib/components/RepositoryUrl.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	let project = $derived(data.project);

	// Moves show at once, before the server answers; reloading the page
	// brings back the server's state.
	let issues = $derived(data.issues);
	let typeFilter = $state<string | null>(null);
	let message = $state('');

	let typeNames = $derived(new Map(data.issueTypes.map((t) => [t.id, t.name])));
	let workflowOf = $derived(
		new Map(data.issueTypes.map((t) => [t.id, data.workflows.find((w) => w.id === t.workflow)!]))
	);
	function stageOf(issue: Issue): Stage {
		return workflowOf.get(issue.type)!.stages.find((s) => s.id === issue.stage)!;
	}

	let columns = $derived(
		CATEGORIES.map((category) => ({
			...category,
			issues: issues
				.filter(
					(i) => (!typeFilter || i.type === typeFilter) && stageOf(i).category === category.id
				)
				.sort((a, b) => a.number - b.number)
		}))
	);

	// Dragging: the issue being dragged, and its drop zones: one for each
	// stage it can move to, in the column of that stage's category.
	let dragged = $state<Issue | null>(null);
	let zones = $derived(dragged ? dropZones(workflowOf.get(dragged.type)!, dragged.stage) : null);
	// The stage of the drop zone under the pointer.
	let over = $state<string | null>(null);

	// The zones appear a moment after the drag starts: changing the page
	// during dragstart makes some browsers cancel the drag.
	let startTimer: ReturnType<typeof setTimeout> | undefined;

	function startDrag(issue: Issue, event: DragEvent) {
		event.dataTransfer?.setData('text/plain', issue.key);
		if (event.dataTransfer) event.dataTransfer.effectAllowed = 'move';
		startTimer = setTimeout(() => (dragged = issue));
	}

	function endDrag() {
		clearTimeout(startTimer);
		dragged = null;
		over = null;
	}

	async function move(issue: Issue, stage: string) {
		message = '';
		const replace = (next: Issue) => (issues = issues.map((i) => (i.key === next.key ? next : i)));
		replace({ ...issue, stage });
		const { data: updated, error } = await api.PATCH('/issues/{issueKey}', {
			params: { path: { issueKey: issue.key } },
			body: { stage }
		});
		if (error) {
			replace(issue);
			message = `${issue.key} was not moved. ${describeProblem(error)}`;
			// The board may be out of date, e.g. moved elsewhere: reload it.
			await invalidateAll();
			return;
		}
		replace(updated);
	}

	// Deleting: the issue waiting for confirmation.
	let toDelete = $state<Issue | null>(null);
	let confirming = $state(false);
	let deleting = $state(false);

	function askDelete(issue: Issue) {
		toDelete = issue;
		confirming = true;
	}

	async function deleteIssue() {
		if (!toDelete) return;
		const issue = toDelete;
		deleting = true;
		message = '';
		const { error } = await api.DELETE('/issues/{issueKey}', {
			params: { path: { issueKey: issue.key } }
		});
		deleting = false;
		confirming = false;
		if (error) {
			message = `${issue.key} was not deleted. ${describeProblem(error)}`;
			await invalidateAll();
			return;
		}
		issues = issues.filter((i) => i.key !== issue.key);
	}
</script>

<svelte:head><title>{project.key} issues · Dooz</title></svelte:head>

<div class="mb-6 flex flex-wrap items-center gap-x-6 gap-y-4">
	<div class="min-w-0">
		<div class="flex items-center gap-3">
			<ProjectKey key={project.key} />
			<h1 class="page-title">{project.name}</h1>
		</div>
		{#if project.repository}
			<RepositoryUrl url={project.repository} class="mt-1" />
		{/if}
	</div>
	{#if data.issueTypes.length > 1}
		<div class="flex flex-wrap gap-2" role="group" aria-label="Show issue types">
			{#each [{ id: null, name: 'All types' }, ...data.issueTypes] as type (type.id)}
				<button
					type="button"
					aria-pressed={typeFilter === type.id}
					onclick={() => (typeFilter = type.id)}
					class="rounded-full border px-4 py-1.5 font-medium {typeFilter === type.id
						? 'border-violet-700 bg-violet-700 text-white'
						: 'border-ink-300 bg-white text-ink-700 hover:border-ink-400'}"
				>
					{type.name}
				</button>
			{/each}
		</div>
	{/if}
	{#if data.issueTypes.length > 0}
		<a
			href={resolve('/projects/[key]/issues/new', { key: project.key })}
			class="btn-primary ml-auto"
		>
			+ Issue
		</a>
	{/if}
</div>

{#if message}
	<p class="mb-4 rounded-lg border border-error/30 bg-white px-4 py-2 text-error" role="alert">
		{message}
	</p>
{/if}

{#if data.issueTypes.length === 0}
	<EmptyState title="No issue types yet">
		Issues need an issue type. Put issue type files in
		<code class="font-mono">$DOOZ_CONFIG/issuetypes</code> on the server and restart the backend.
	</EmptyState>
{:else}
	<div class="grid grid-cols-3 gap-4">
		{#each columns as column (column.id)}
			<h2
				class="flex items-baseline justify-between px-1.5 text-small font-semibold tracking-wider text-ink-600 uppercase"
			>
				{column.name}
				<span class="font-normal text-ink-400 tabular-nums">{column.issues.length}</span>
			</h2>
		{/each}
		{#each columns as column (column.id)}
			{@const columnZones = zones?.get(column.id) ?? []}
			{@const home = dragged !== null && stageOf(dragged).category === column.id}
			<div
				role="list"
				aria-label="{column.name}: {column.issues.length} issues"
				class="flex min-h-48 flex-col gap-2.5 rounded-2xl bg-ink-100 p-2.5 transition {dragged &&
				columnZones.length === 0 &&
				!home
					? 'opacity-40'
					: ''}"
			>
				{#if columnZones.length > 0}
					<!-- Drop zones for the stages the dragged issue can move to. -->
					<div class="grid gap-2" role="group" aria-label="Move {dragged?.key} to">
						{#each columnZones as stage (stage.id)}
							<div
								role="region"
								aria-label="Drop to move to {stage.name}"
								class="flex min-h-16 items-center justify-center rounded-xl border-2 px-3 text-center font-semibold transition {over ===
								stage.id
									? 'border-violet-600 bg-violet-100 text-violet-800'
									: 'border-dashed border-violet-400 bg-violet-50 text-violet-700'}"
								ondragover={(e) => {
									e.preventDefault();
									if (e.dataTransfer) e.dataTransfer.dropEffect = 'move';
									over = stage.id;
								}}
								ondragleave={() => {
									if (over === stage.id) over = null;
								}}
								ondrop={(e) => {
									e.preventDefault();
									const issue = dragged;
									endDrag();
									if (issue) void move(issue, stage.id);
								}}
							>
								→ {stage.name}
							</div>
						{/each}
					</div>
				{/if}
				{#each column.issues as issue (issue.key)}
					<div role="listitem">
						<IssueCard
							{issue}
							typeName={typeNames.get(issue.type) ?? issue.type}
							stageName={stageOf(issue).name}
							dragging={dragged?.key === issue.key}
							ondragstart={(e: DragEvent) => startDrag(issue, e)}
							ondragend={endDrag}
							ondelete={() => askDelete(issue)}
						/>
					</div>
				{/each}
				{#if column.issues.length === 0 && columnZones.length === 0}
					<p class="py-2 text-center text-small text-ink-400">No issues</p>
				{/if}
			</div>
		{/each}
	</div>
{/if}

<ConfirmDialog
	bind:open={confirming}
	title="Delete {toDelete?.key}?"
	confirmLabel="Delete issue"
	danger
	busy={deleting}
	onconfirm={deleteIssue}
>
	<p>
		<span class="font-medium text-ink-950">{toDelete?.title}</span> will be deleted for good. This cannot
		be undone.
	</p>
</ConfirmDialog>
