<script>
	import { onMount } from 'svelte';
	import { config, models, settings } from '#lib/stores/index.ts';
	import { getModels } from '#lib/apis/index.ts';
	import Models from '#lib/components/workspace/Models.svelte';

	onMount(async () => {
		await Promise.all([
			(async () => {
				models.set(await getModels(localStorage.token));
			})()
		]);
	});
</script>

{#if $models !== null}
	<Models />
{/if}
