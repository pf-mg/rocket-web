<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import { DropdownMenu } from '#lib/components/common/bits/index.ts';
	import { flyAndScale } from '#lib/utils/transitions/index.ts';
	import { getContext } from 'svelte';
	import Dropdown from '#lib/components/common/Dropdown.svelte';
	import Tooltip from '#lib/components/common/Tooltip.svelte';
	import ArrowUpCircle from '#lib/components/icons/ArrowUpCircle.svelte';
	import BarsArrowUp from '#lib/components/icons/BarsArrowUp.svelte';
	import FolderOpen from '#lib/components/icons/FolderOpen.svelte';
	import ArrowPath from '#lib/components/icons/ArrowPath.svelte';

	const i18n = getI18n();

	interface Props {
		onsync?: (detail?: any) => void;
		onupload?: (detail?: any) => void;
		onClose?: Function;
	}

	let { onClose = () => {}, onupload = () => {}, onsync = () => {} }: Props = $props();

	let show = $state(false);
</script>

<Dropdown
	bind:show
	onchange={(e) => {
		if (e === false) {
			onClose();
		}
	}}
	align="end"
>
	<Tooltip content={$i18n.t('Add Content')}>
		<button aria-label={$i18n.t('Add Content')}
			class=" p-1.5 rounded-xl hover:bg-gray-100 dark:bg-gray-850 dark:hover:bg-gray-800 transition font-medium text-sm flex items-center space-x-1"
			onclick={(e) => {
				e.stopPropagation();
				show = true;
			}}
		>
			<svg
				xmlns="http://www.w3.org/2000/svg"
				viewBox="0 0 16 16"
				fill="currentColor"
				class="w-4 h-4"
			>
				<path
					d="M8.75 3.75a.75.75 0 0 0-1.5 0v3.5h-3.5a.75.75 0 0 0 0 1.5h3.5v3.5a.75.75 0 0 0 1.5 0v-3.5h3.5a.75.75 0 0 0 0-1.5h-3.5v-3.5Z"
				/>
			</svg>
		</button>
	</Tooltip>

	{#snippet content()}
		<div>
			<DropdownMenu.Content
				class="w-full max-w-44 rounded-xl p-1 z-50 bg-white dark:bg-gray-850 dark:text-white shadow-sm"
				sideOffset={4}
				side="bottom"
				align="end"
				transition={flyAndScale}
			>
				<DropdownMenu.Item
					class="flex  gap-2  items-center px-3 py-2 text-sm  cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 rounded-md"
					onclick={() => {
						onupload({ type: 'files' });
					}}
				>
					<ArrowUpCircle strokeWidth="2" />
					<div class="flex items-center">{$i18n.t('Upload files')}</div>
				</DropdownMenu.Item>

				<DropdownMenu.Item
					class="flex  gap-2  items-center px-3 py-2 text-sm  cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 rounded-md"
					onclick={() => {
						onupload({ type: 'directory' });
					}}
				>
					<FolderOpen strokeWidth="2" />
					<div class="flex items-center">{$i18n.t('Upload directory')}</div>
				</DropdownMenu.Item>

				<Tooltip
					content={$i18n.t(
						'This option will delete all existing files in the collection and replace them with newly uploaded files.'
					)}
					className="w-full"
				>
					<DropdownMenu.Item
						class="flex  gap-2  items-center px-3 py-2 text-sm  cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 rounded-md"
						onclick={() => {
							onsync({ type: 'directory' });
						}}
					>
						<ArrowPath strokeWidth="2" />
						<div class="flex items-center">{$i18n.t('Sync directory')}</div>
					</DropdownMenu.Item>
				</Tooltip>

				<DropdownMenu.Item
					class="flex  gap-2  items-center px-3 py-2 text-sm  cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 rounded-md"
					onclick={() => {
						onupload({ type: 'text' });
					}}
				>
					<BarsArrowUp strokeWidth="2" />
					<div class="flex items-center">{$i18n.t('Add text content')}</div>
				</DropdownMenu.Item>
			</DropdownMenu.Content>
		</div>
	{/snippet}
</Dropdown>
