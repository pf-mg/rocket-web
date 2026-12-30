<script lang="ts">
	import { modelLabel } from '#lib/utils/modelLabel.ts';
	import { getI18n } from '#lib/i18n/context.ts';
	import { safeImageSrc } from '#lib/utils/rocketRender.ts';
	import { getContext } from 'svelte';
	const i18n = getI18n();

	import Cog6 from '#lib/components/icons/Cog6.svelte';
	import ArenaModelModal from './ArenaModelModal.svelte';
	let { model, onedit = () => {}, ondelete = () => {} } = $props();

	let showModel = $state(false);
</script>

<ArenaModelModal
	bind:show={showModel}
	edit={true}
	{model}
	onsubmit={async (detail: any) => {
		onedit(detail);
	}}
	ondelete={async () => {
		ondelete();
	}}
/>

<div class="py-0.5">
	<div class="flex justify-between items-center mb-1">
		<div class="flex flex-col flex-1">
			<div class="flex gap-2.5 items-center">
				<img
					src={safeImageSrc(model.meta.profile_image_url)}
					alt={modelLabel(model)}
					class="size-8 rounded-full object-cover shrink-0"
				/>

				<div class="w-full flex flex-col">
					<div class="flex items-center gap-1">
						<div class="shrink-0 line-clamp-1">
							{modelLabel(model)}
						</div>
					</div>

					<div class="flex items-center gap-1">
						<div class=" text-xs w-full text-gray-500 bg-transparent line-clamp-1">
							{model?.meta?.description ?? model.id}
						</div>
					</div>
				</div>
			</div>
		</div>

		<div class="flex items-center">
			<button
				class="self-center w-fit text-sm p-1.5 dark:text-gray-300 dark:hover:text-white hover:bg-black/5 dark:hover:bg-white/5 rounded-xl"
				type="button"
				onclick={() => {
					showModel = true;
				}}
			>
				<Cog6 />
			</button>
		</div>
	</div>
</div>
