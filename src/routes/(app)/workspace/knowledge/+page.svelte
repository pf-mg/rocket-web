<script>
	import { onMount } from 'svelte';
	import { knowledge } from '#lib/stores/index.ts';

	import { getKnowledgeBases } from '#lib/apis/knowledge/index.ts';
	import Knowledge from '#lib/components/workspace/Knowledge.svelte';

	onMount(async () => {
		await Promise.all([
			(async () => {
				knowledge.set(await getKnowledgeBases(localStorage.token));
			})()
		]);
	});
</script>

{#if $knowledge !== null}
	<Knowledge />
{/if}
