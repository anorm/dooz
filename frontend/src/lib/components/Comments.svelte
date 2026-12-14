<script lang="ts">
	// The comments on an issue, newest first, with the box for a new one at
	// the top. Each comment can be edited or deleted from its ⋯ menu.
	import { untrack } from 'svelte';
	import { api, describeProblem, type Comment } from '#lib/api/client.ts';
	import { rememberAuthor, rememberedAuthor } from '#lib/author.ts';
	import ActionMenu from './ActionMenu.svelte';
	import ConfirmDialog from './ConfirmDialog.svelte';
	import Markdown from './Markdown.svelte';
	import MarkdownEditor from './MarkdownEditor.svelte';

	let { issueKey, comments: initial }: { issueKey: string; comments: Comment[] } = $props();

	// Oldest first, as the API returns them; shown newest first.
	let comments = $state(untrack(() => initial));
	let newestFirst = $derived([...comments].reverse());

	// The new comment.
	let author = $state(rememberedAuthor());
	let changingAuthor = $state(untrack(() => author === ''));
	let body = $state('');
	let uploading = $state(false);
	let posting = $state(false);
	let message = $state('');
	let form = $state<HTMLFormElement>();

	async function post(event: SubmitEvent) {
		event.preventDefault();
		if (!canPost) return;
		posting = true;
		message = '';
		// The author is whoever makes the request: the name goes in the cookie.
		rememberAuthor(author.trim());
		const { data, error } = await api.POST('/issues/{issueKey}/comments', {
			params: { path: { issueKey } },
			body: { body }
		});
		posting = false;
		if (error) {
			message = describeProblem(error);
			return;
		}
		changingAuthor = false;
		comments.push(data);
		body = '';
	}

	let canPost = $derived(author.trim() !== '' && body.trim() !== '' && !uploading && !posting);

	// Ctrl+Enter or ⌘+Enter in the text posts (or saves), as in most comment boxes.
	function submitOnModEnter(event: KeyboardEvent, target?: HTMLFormElement) {
		if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
			event.preventDefault();
			target?.requestSubmit();
		}
	}

	// Editing one comment at a time.
	let editing = $state<{ id: number; body: string; uploading: boolean } | null>(null);
	let editForm = $state<HTMLFormElement>();
	let saving = $state(false);
	let editMessage = $state('');

	function startEditing(comment: Comment) {
		editMessage = '';
		editing = { id: comment.id, body: comment.body, uploading: false };
	}

	async function save(event: SubmitEvent) {
		event.preventDefault();
		if (!editing) return;
		const comment = comments.find((c) => c.id === editing!.id)!;
		if (editing.body === comment.body) {
			editing = null;
			return;
		}
		saving = true;
		editMessage = '';
		const { data, error } = await api.PATCH('/comments/{commentId}', {
			params: { path: { commentId: comment.id } },
			body: { body: editing.body }
		});
		saving = false;
		if (error) {
			editMessage = describeProblem(error);
			return;
		}
		comments[comments.indexOf(comment)] = data;
		editing = null;
	}

	// Deleting, after a confirmation.
	let toDelete = $state<Comment | null>(null);
	let confirming = $state(false);
	let deleting = $state(false);

	function askDelete(comment: Comment) {
		toDelete = comment;
		confirming = true;
	}

	async function deleteComment() {
		if (!toDelete) return;
		const comment = toDelete;
		deleting = true;
		const { error } = await api.DELETE('/comments/{commentId}', {
			params: { path: { commentId: comment.id } }
		});
		deleting = false;
		confirming = false;
		if (error) {
			message = `Not deleted. ${describeProblem(error)}`;
			return;
		}
		comments = comments.filter((c) => c.id !== comment.id);
		if (editing?.id === comment.id) editing = null;
	}

	const input =
		'w-full rounded-lg border border-ink-300 bg-white px-3 py-2 font-normal placeholder:text-ink-400 focus:border-violet-600 focus:outline-none';

	const when = (iso: string) =>
		new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
</script>

<section aria-labelledby="comments-heading" class="grid gap-4">
	<h2 id="comments-heading" class="text-heading font-bold">
		Comments <span class="font-normal text-ink-500 tabular-nums">{comments.length}</span>
	</h2>

	<form
		bind:this={form}
		onsubmit={post}
		class="grid gap-3 rounded-2xl border border-ink-200 bg-white p-5"
	>
		{#if changingAuthor}
			<label class="grid max-w-xs gap-1.5 font-medium">
				Your name
				<input
					bind:value={author}
					required
					maxlength="100"
					autocomplete="name"
					class={input}
					aria-describedby="author-hint"
				/>
			</label>
			<p id="author-hint" class="-mt-1.5 text-small text-ink-500">
				Shown with your comments. Remembered in this browser with a cookie.
			</p>
		{:else}
			<p class="text-small text-ink-500">
				Commenting as <strong class="font-semibold text-ink-950">{author}</strong>
				<button
					type="button"
					class="ml-1 font-medium text-violet-700 hover:underline"
					onclick={() => (changingAuthor = true)}
				>
					Change
				</button>
			</p>
		{/if}
		<label for="new-comment" class="sr-only">New comment</label>
		<MarkdownEditor
			id="new-comment"
			bind:value={body}
			bind:uploading
			rows={4}
			placeholder="Write a comment…"
			onkeydown={(e: KeyboardEvent) => submitOnModEnter(e, form)}
			class={input}
		/>
		<div class="flex items-center justify-end gap-3">
			{#if message}<p class="mr-auto text-error" role="alert">{message}</p>{/if}
			<button class="btn-primary" disabled={!canPost}>Comment</button>
		</div>
	</form>

	{#each newestFirst as comment (comment.id)}
		<article
			class="rounded-2xl border border-ink-200 bg-white p-5"
			aria-labelledby="comment-{comment.id}-by"
		>
			<header class="mb-2 flex items-center gap-2.5">
				<span
					aria-hidden="true"
					class="flex size-7 shrink-0 items-center justify-center rounded-full bg-violet-100 text-small font-bold text-violet-800"
				>
					{comment.author.trim()[0].toUpperCase()}
				</span>
				<span id="comment-{comment.id}-by" class="font-semibold">{comment.author}</span>
				<time datetime={comment.createdAt} class="text-small text-ink-500">
					{when(comment.createdAt)}
				</time>
				{#if comment.updatedAt !== comment.createdAt}
					<span class="text-small text-ink-500" title="Edited {when(comment.updatedAt)}">
						· edited
					</span>
				{/if}
				{#if editing?.id !== comment.id}
					<ActionMenu
						label="Actions for comment by {comment.author}"
						items={[
							{ label: 'Edit', onselect: () => startEditing(comment) },
							{ label: 'Delete…', danger: true, onselect: () => askDelete(comment) }
						]}
						class="ml-auto"
					/>
				{/if}
			</header>
			{#if editing?.id === comment.id}
				<form bind:this={editForm} onsubmit={save} class="grid gap-3">
					<label for="edit-comment-{comment.id}" class="sr-only">Comment</label>
					<MarkdownEditor
						id="edit-comment-{comment.id}"
						bind:value={editing.body}
						bind:uploading={editing.uploading}
						onkeydown={(e: KeyboardEvent) => submitOnModEnter(e, editForm)}
						rows={4}
						class={input}
					/>
					<div class="flex items-center justify-end gap-3">
						{#if editMessage}<p class="mr-auto text-error" role="alert">{editMessage}</p>{/if}
						<button
							type="button"
							class="btn-secondary"
							disabled={saving}
							onclick={() => (editing = null)}
						>
							Cancel
						</button>
						<button
							class="btn-primary"
							disabled={saving || editing.uploading || editing.body.trim() === ''}
						>
							Save
						</button>
					</div>
				</form>
			{:else}
				<Markdown text={comment.body} />
			{/if}
		</article>
	{/each}
</section>

<ConfirmDialog
	bind:open={confirming}
	title="Delete this comment?"
	confirmLabel="Delete comment"
	danger
	busy={deleting}
	onconfirm={deleteComment}
>
	{#if toDelete}
		The comment by <strong>{toDelete.author}</strong> from {when(toDelete.createdAt)} will be deleted.
		This cannot be undone.
	{/if}
</ConfirmDialog>
