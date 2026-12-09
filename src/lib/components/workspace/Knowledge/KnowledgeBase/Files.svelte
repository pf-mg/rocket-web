<script lang="ts">
	import FileItem from '$lib/components/common/FileItem.svelte';

	interface Props {
		ondelete?: (detail?: any) => void;
		onclick?: (detail?: any) => void;
		selectedFileId?: any;
		files?: any;
		small?: boolean;
	}

	let {
		selectedFileId = null,
		files = [],
		small = false,
		onclick = () => {},
		ondelete = () => {}
	}: Props = $props();
</script>

<div class=" max-h-full flex flex-col w-full">
	{#each files as file}
		<div class="mt-1 px-2">
			<FileItem
				className="w-full"
				colorClassName="{selectedFileId === file.id
					? ' bg-gray-50 dark:bg-gray-850'
					: 'bg-transparent'} hover:bg-gray-50 dark:hover:bg-gray-850 transition"
				{small}
				item={file}
				name={file?.name ?? file?.meta?.name}
				type="file"
				size={file?.size ?? file?.meta?.size ?? ''}
				loading={file.status === 'uploading'}
				dismissible
				onclick={() => {
					if (file.status === 'uploading') {
						return;
					}

					onclick(file.id);
				}}
				ondismiss={() => {
					if (file.status === 'uploading') {
						return;
					}

					ondelete(file.id);
				}}
			/>
		</div>
	{/each}
</div>
