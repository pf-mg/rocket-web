<script lang="ts">
	import { modelLabel } from '#lib/utils/modelLabel.ts';
	import { safeImageSrc } from '#lib/utils/rocketRender.ts';
	import { WEBUI_BASE_URL } from '#lib/constants.ts';
	import { Handle, Position, type NodeProps } from '@xyflow/svelte';

	import ProfileImage from '../Messages/ProfileImage.svelte';
	import Tooltip from '#lib/components/common/Tooltip.svelte';
	import Heart from '#lib/components/icons/Heart.svelte';

	let { data }: any = $props();

	// Mutating data.message is not reactive (the nodes live in $state.raw), hence the local state.
	// svelte-ignore state_referenced_locally
	let favorite = $state(!!data?.message?.favorite);
</script>

<div
	class="px-4 py-3 shadow-md rounded-xl dark:bg-black bg-white border dark:border-gray-900 w-60 h-20 group"
>
	<Tooltip
		content={data?.message?.error ? data.message.error.content : data.message.content}
		
		allowHTML={false}
	>
		{#if data.message.role === 'user'}
			<div class="flex w-full">
				<ProfileImage
					src={safeImageSrc(data.user?.profile_image_url, '/user.png')}
					className={'size-5 -translate-y-[1px]'}
				/>
				<div class="ml-2">
					<div class=" flex justify-between items-center">
						<div class="text-xs text-black dark:text-white font-medium line-clamp-1">
							{data?.user?.name ?? 'User'}
						</div>
					</div>

					{#if data?.message?.error}
						<div class="text-red-500 line-clamp-2 text-xs mt-0.5">{data.message.error.content}</div>
					{:else}
						<div class="text-gray-500 line-clamp-2 text-xs mt-0.5">{data.message.content}</div>
					{/if}
				</div>
			</div>
		{:else}
			<div class="flex w-full">
				<ProfileImage
					src={safeImageSrc(data?.model?.info?.meta?.profile_image_url, '')}
					className={'size-5 -translate-y-[1px]'}
				/>

				<div class="ml-2">
					<div class=" flex justify-between items-center">
						<div class="text-xs text-black dark:text-white font-medium line-clamp-1">
							{data?.model
		? modelLabel(data.model)
		: data?.message?.model
			? modelLabel({ id: data.message.model })
			: 'Assistant'}
						</div>

						<button
							class={favorite ? '' : 'invisible group-hover:visible'}
							onclick={() => {
								favorite = !favorite;
								data.message.favorite = favorite;
							}}
						>
							<Heart
								className="size-3 {favorite
									? 'fill-red-500 stroke-red-500'
									: 'hover:fill-red-500 hover:stroke-red-500'} "
								strokeWidth="2.5"
							/>
						</button>
					</div>

					{#if data?.message?.error}
						<div class="text-red-500 line-clamp-2 text-xs mt-0.5">
							{data.message.error.content}
						</div>
					{:else}
						<div class="text-gray-500 line-clamp-2 text-xs mt-0.5">{data.message.content}</div>
					{/if}
				</div>
			</div>
		{/if}
	</Tooltip>
	<Handle type="target" position={Position.Top} class="w-2 rounded-full dark:bg-gray-900" />
	<Handle type="source" position={Position.Bottom} class="w-2 rounded-full dark:bg-gray-900" />
</div>
