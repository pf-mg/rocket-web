<script lang="ts">
	import RecursiveFolder from './RecursiveFolder.svelte';
	let { folders = $bindable({}), onimport, onupdate, onchange } = $props();

	// Get the list of folders that have no parent, sorted by name alphabetically
	let folderList = $derived(
		Object.keys(folders)
			.filter((key) => folders[key].parent_id === null)
			.sort((a, b) =>
				folders[a].name.localeCompare(folders[b].name, undefined, {
					numeric: true,
					sensitivity: 'base'
				})
			)
	);
</script>

{#each folderList as folderId (folderId)}
	<RecursiveFolder
		className=""
		bind:folders
		{folderId}
		onimport={(detail: any) => {
			onimport?.(detail);
		}}
		onupdate={(detail: any) => {
			onupdate?.(detail);
		}}
		onchange={(detail: any) => {
			onchange?.(detail);
		}}
	/>
{/each}
