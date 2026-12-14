<script lang="ts">
	// An issue on the board. Click it to open the issue, or drag it to another
	// column. Its actions are in a menu, opened with the ⋯ button or by
	// right-clicking the card.
	import { tick } from 'svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import type { Issue } from '#lib/api/client.ts';
	import IssueTypeLabel from './IssueTypeLabel.svelte';

	let {
		issue,
		typeName,
		stageName,
		dragging = false,
		ondragstart,
		ondragend,
		ondelete
	}: {
		issue: Issue;
		typeName: string;
		stageName: string;
		dragging?: boolean;
		ondragstart: (event: DragEvent) => void;
		ondragend: () => void;
		ondelete: () => void;
	} = $props();

	// Where the open menu is, in viewport coordinates; null when closed.
	let menu = $state<{ x: number; y: number } | null>(null);
	let menuElement = $state<HTMLElement>();
	let button = $state<HTMLButtonElement>();
	const menuId = $props.id();

	async function openAt(x: number, y: number) {
		menu = { x, y };
		await tick();
		menuElement?.querySelector<HTMLElement>('[role=menuitem]')?.focus();
	}

	function openFromButton() {
		if (menu) return close();
		const r = button!.getBoundingClientRect();
		// Below the button, right edges aligned (the menu is 10rem wide).
		void openAt(r.right - 160, r.bottom + 4);
	}

	function close(refocus = false) {
		menu = null;
		if (refocus) button?.focus();
	}

	let href = $derived(resolve('/issues/[key]', { key: issue.key }));

	// A click on the card opens the issue (the title is the link, for the
	// keyboard). Browsers don't send a click after a drag.
	function openIssue(event: MouseEvent) {
		if ((event.target as HTMLElement).closest('a, button')) return;
		void goto(href);
	}

	function run(action: () => void) {
		close();
		action();
	}
</script>

<svelte:window
	onpointerdown={(e: PointerEvent) => {
		if (menu && !menuElement?.contains(e.target as Node)) close();
	}}
	onscroll={() => close()}
	onresize={() => close()}
/>

<!-- The click on the card is a mouse shortcut: keyboard users have the title link. -->
<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
<article
	draggable="true"
	{ondragstart}
	{ondragend}
	oncontextmenu={(e) => {
		e.preventDefault();
		void openAt(e.clientX, e.clientY);
	}}
	onclick={openIssue}
	class="group relative cursor-grab rounded-xl border border-ink-200 bg-white p-3.5 shadow-xs transition select-none [-webkit-user-drag:element] hover:border-violet-300 active:cursor-grabbing {dragging
		? 'rotate-1 opacity-60'
		: ''}"
	aria-label="{issue.key}: {issue.title}"
>
	<p class="pr-6 leading-snug">
		<IssueTypeLabel name={typeName} />
		<!-- draggable=false: dragging the title drags the card, not the link. -->
		<a {href} draggable="false" class="ml-1 font-medium text-ink-950 hover:text-violet-700">
			{issue.title}
		</a>
	</p>
	<div class="mt-2.5 flex items-baseline justify-between gap-2">
		<span class="font-mono text-small text-ink-500">{issue.key}</span>
		<span class="truncate text-small text-ink-500">{stageName}</span>
	</div>

	<button
		bind:this={button}
		type="button"
		class="absolute top-2.5 right-2.5 z-10 rounded-md px-1.5 leading-6 font-bold text-ink-500 opacity-0 group-hover:opacity-100 hover:bg-ink-100 hover:text-ink-950 focus-visible:opacity-100 {menu
			? 'bg-ink-100 opacity-100'
			: ''}"
		aria-label="Actions for {issue.key}"
		aria-haspopup="menu"
		aria-expanded={menu !== null}
		aria-controls={menu ? menuId : undefined}
		onclick={openFromButton}
	>
		⋯
	</button>
</article>

{#if menu}
	<div
		bind:this={menuElement}
		id={menuId}
		role="menu"
		tabindex="-1"
		aria-label="Actions for {issue.key}"
		class="fixed z-20 w-40 rounded-lg border border-ink-200 bg-white py-1 shadow-lg"
		style:left="{menu.x}px"
		style:top="{menu.y}px"
		onkeydown={(e) => {
			if (e.key === 'Escape' || e.key === 'Tab') close(e.key === 'Escape');
		}}
	>
		<button
			type="button"
			role="menuitem"
			class="w-full px-3 py-1.5 text-left font-medium text-error hover:bg-ink-50 focus:bg-ink-50 focus:outline-none"
			onclick={() => run(ondelete)}
		>
			Delete…
		</button>
	</div>
{/if}
