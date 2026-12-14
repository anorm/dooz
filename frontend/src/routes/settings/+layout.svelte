<script lang="ts">
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();

	const items = [
		{ href: resolve('/settings/issue-types'), label: 'Issue types' },
		{ href: resolve('/settings/workflows'), label: 'Workflows' }
	];
</script>

<h1 class="page-title mb-7">Settings</h1>

<div class="flex gap-10">
	<nav class="flex w-48 flex-none flex-col gap-1">
		{#each items as item (item.href)}
			{@const active = page.url.pathname.startsWith(item.href)}
			<a
				href={item.href}
				class="rounded-lg px-3 py-2 {active
					? 'bg-violet-50 font-semibold text-violet-700'
					: 'text-ink-600 hover:bg-ink-100 hover:text-ink-950'}"
				aria-current={active ? 'page' : undefined}
			>
				{item.label}
			</a>
		{/each}
	</nav>
	<section class="min-w-0 flex-1">
		{@render children()}
	</section>
</div>
