<script lang="ts">
	import './layout.css';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import doozer from '#lib/assets/doozer.png';
	import favicon from '#lib/assets/favicon.png';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();

	let path = $derived(page.url.pathname);
	let section = $derived(
		path.startsWith('/settings')
			? 'settings'
			: path.startsWith('/issues') || /^\/projects\/[^/]+\/issues/.test(path)
				? 'issues'
				: 'projects'
	);
</script>

<svelte:head>
	<link rel="icon" type="image/png" href={favicon} />
	<title>Dooz</title>
</svelte:head>

<div class="min-h-screen">
	<header class="flex h-16 items-center gap-10 border-b border-ink-200 bg-white px-10">
		<a href={resolve('/projects')} class="flex items-center gap-2">
			<img src={doozer} alt="" class="size-9" />
			<span class="font-display text-[1.625rem] font-bold text-ink-950">dooz</span>
		</a>
		<nav class="flex gap-1">
			{#each [['projects', 'Projects', resolve('/projects')], ['issues', 'Issues', resolve('/issues')], ['settings', 'Settings', resolve('/settings')]] as [id, label, href] (id)}
				<a
					{href}
					class="rounded-lg px-3 py-1.5 {section === id
						? 'bg-violet-50 font-semibold text-violet-700'
						: 'text-ink-500 hover:text-ink-950'}"
					aria-current={section === id ? 'page' : undefined}
				>
					{label}
				</a>
			{/each}
		</nav>
	</header>

	<main class="px-10 py-9">
		{@render children()}
	</main>
</div>
