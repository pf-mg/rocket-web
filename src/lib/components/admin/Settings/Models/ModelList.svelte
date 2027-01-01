<script lang="ts">
	import { modelLabel } from '#lib/utils/modelLabel.ts';
	import { getI18n } from '#lib/i18n/context.ts';
	import Sortable from 'sortablejs';

	import { getContext, onMount } from 'svelte';
	const i18n = getI18n();

	import { models } from '#lib/stores/index.ts';
	import Tooltip from '#lib/components/common/Tooltip.svelte';
	import EllipsisVertical from '#lib/components/icons/EllipsisVertical.svelte';

	let { modelIds = $bindable([]) } = $props();

	let sortable: any = null;
	let modelListElement = $state<any>(null);

	const positionChangeHandler = () => {
		const modelList = Array.from(modelListElement.children).map((child) =>
			(child as HTMLElement).id.replace('model-item-', '')
		);

		modelIds = modelList;
	};

	const init = () => {
		if (sortable) {
			sortable.destroy();
		}

		if (modelListElement) {
			sortable = Sortable.create(modelListElement, {
				animation: 150,
				handle: '.item-handle',
				onUpdate: async (event: any) => {
					positionChangeHandler();
				}
			});
		}
	};
	$effect.pre(() => {
		if (modelIds) {
			init();
		}
	});
</script>

{#if modelIds.length > 0}
	<div class="flex flex-col -translate-x-1" bind:this={modelListElement}>
		{#each modelIds as modelId, modelIdx (modelId)}
			<div class=" flex gap-2 w-full justify-between items-center" id="model-item-{modelId}">
				<Tooltip content={modelId} placement="top-start">
					<div class="flex items-center gap-1">
						<EllipsisVertical className="size-4 cursor-move item-handle" />

						<div class=" text-sm flex-1 py-1 rounded-lg">
							{#if $models.find((model) => model.id === modelId)}
								{modelLabel($models.find((model) => model.id === modelId))}
							{:else}
								{modelId}
							{/if}
						</div>
					</div>
				</Tooltip>
			</div>
		{/each}
	</div>
{:else}
	<div class="text-gray-500 text-xs text-center py-2">
		{$i18n.t('No models found')}
	</div>
{/if}
