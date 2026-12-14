<script lang="ts" module>
	/** A menu item: a link (href) or an action (onselect). */
	export type MenuItem = {
		label: string;
		href?: string;
		onselect?: () => void;
		/** Shown in the error colour, for destructive actions. */
		danger?: boolean;
	};
</script>

<script lang="ts">
	// A ⋯ button that opens a menu of actions below it. Escape closes the
	// menu and refocuses the button; clicking elsewhere, scrolling or Tab
	// closes it too. Position the button with `class`.
	import { tick } from 'svelte';

	let {
		label,
		items,
		class: className = ''
	}: {
		/** Accessible name of the button and menu, e.g. "Actions for DOOZ". */
		label: string;
		items: MenuItem[];
		class?: string;
	} = $props();

	// Where the open menu is, in viewport coordinates; null when closed.
	let menu = $state<{ x: number; y: number } | null>(null);
	let menuElement = $state<HTMLElement>();
	let button = $state<HTMLButtonElement>();
	const menuId = $props.id();

	async function toggle() {
		if (menu) return close();
		const r = button!.getBoundingClientRect();
		// Below the button, right edges aligned (the menu is 10rem wide).
		menu = { x: r.right - 160, y: r.bottom + 4 };
		await tick();
		menuElement?.querySelector<HTMLElement>('[role=menuitem]')?.focus();
	}

	function close(refocus = false) {
		menu = null;
		if (refocus) button?.focus();
	}

	const itemClass =
		'block w-full px-3 py-1.5 text-left font-medium hover:bg-ink-50 focus:bg-ink-50 focus:outline-none';
</script>

<svelte:window
	onpointerdown={(e: PointerEvent) => {
		if (menu && !menuElement?.contains(e.target as Node) && !button?.contains(e.target as Node))
			close();
	}}
	onscroll={() => close()}
	onresize={() => close()}
/>

<button
	bind:this={button}
	type="button"
	class="rounded-md px-1.5 leading-6 font-bold text-ink-500 hover:bg-ink-100 hover:text-ink-950 {menu
		? 'bg-ink-100 opacity-100'
		: ''} {className}"
	aria-label={label}
	aria-haspopup="menu"
	aria-expanded={menu !== null}
	aria-controls={menu ? menuId : undefined}
	onclick={toggle}
>
	⋯
</button>

{#if menu}
	<div
		bind:this={menuElement}
		id={menuId}
		role="menu"
		tabindex="-1"
		aria-label={label}
		class="fixed z-20 w-40 rounded-lg border border-ink-200 bg-white py-1 shadow-lg"
		style:left="{menu.x}px"
		style:top="{menu.y}px"
		onkeydown={(e) => {
			if (e.key === 'Escape' || e.key === 'Tab') close(e.key === 'Escape');
		}}
	>
		{#each items as item (item.label)}
			{#if item.href}
				<!-- The caller passes a resolved href. -->
				<!-- eslint-disable svelte/no-navigation-without-resolve -->
				<a
					href={item.href}
					role="menuitem"
					class="{itemClass} {item.danger ? 'text-error' : 'text-ink-950'}"
					onclick={() => close()}
				>
					{item.label}
				</a>
				<!-- eslint-enable svelte/no-navigation-without-resolve -->
			{:else}
				<button
					type="button"
					role="menuitem"
					class="{itemClass} {item.danger ? 'text-error' : 'text-ink-950'}"
					onclick={() => {
						close();
						item.onselect?.();
					}}
				>
					{item.label}
				</button>
			{/if}
		{/each}
	</div>
{/if}
