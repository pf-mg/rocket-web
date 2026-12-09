<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import { DropdownMenu } from '#lib/components/common/bits/index.ts';
	import { flyAndScale } from '#lib/utils/transitions/index.ts';
	import { getContext } from 'svelte';
	import Dropdown from '#lib/components/common/Dropdown.svelte';
	import GarbageBin from '#lib/components/icons/GarbageBin.svelte';
	import Pencil from '#lib/components/icons/Pencil.svelte';
	import Tooltip from '#lib/components/common/Tooltip.svelte';
	import Tags from '#lib/components/chat/Tags.svelte';
	import Share from '#lib/components/icons/Share.svelte';
	import ArchiveBox from '#lib/components/icons/ArchiveBox.svelte';
	import DocumentDuplicate from '#lib/components/icons/DocumentDuplicate.svelte';
	import ArrowDownTray from '#lib/components/icons/ArrowDownTray.svelte';
	import ArrowUpCircle from '#lib/components/icons/ArrowUpCircle.svelte';
	import EllipsisHorizontal from '#lib/components/icons/EllipsisHorizontal.svelte';

	const i18n = getI18n();

	interface Props {
		ondelete?: (detail?: any) => void;
		onClose?: Function;
		children?: import('svelte').Snippet;
	}

	let { onClose = () => {}, children, ondelete = () => {} }: Props = $props();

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
	<Tooltip content={$i18n.t('More')}>
		{#if children}{@render children()}{:else}<button
				class="self-center w-fit text-sm p-1.5 dark:text-gray-300 dark:hover:text-white hover:bg-black/5 dark:hover:bg-white/5 rounded-xl"
				type="button"
				onclick={(e) => {
					e.stopPropagation();
					show = true;
				}}
			>
				<EllipsisHorizontal className="size-5" />
			</button>
		{/if}
	</Tooltip>

	{#snippet content()}
		<div>
			<DropdownMenu.Content
				class="w-full max-w-[160px] rounded-xl px-1 py-1.5 border border-gray-300/30 dark:border-gray-700/50 z-50 bg-white dark:bg-gray-850 dark:text-white shadow-sm"
				sideOffset={-2}
				side="bottom"
				align="end"
				transition={flyAndScale}
			>
				<DropdownMenu.Item
					class="flex  gap-2  items-center px-3 py-2 text-sm  font-medium cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 rounded-md"
					onclick={() => {
						ondelete();
					}}
				>
					<GarbageBin strokeWidth="2" />
					<div class="flex items-center">{$i18n.t('Delete')}</div>
				</DropdownMenu.Item>
			</DropdownMenu.Content>
		</div>
	{/snippet}
</Dropdown>
