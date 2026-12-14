<script lang="ts">
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import doozers from '#lib/assets/doozers.png';
</script>

<div class="mx-auto flex max-w-md flex-col items-center py-12 text-center">
	<img src={doozers} alt="" class="size-36 opacity-80 grayscale-50" />
	<p class="mt-4 font-mono text-small font-bold text-ink-500">{page.status}</p>
	<h1 class="page-title mt-1">{page.error?.message}</h1>
	<a href={resolve('/projects')} class="mt-6 font-semibold text-violet-600 hover:text-violet-700">
		Back to projects
	</a>
</div>
