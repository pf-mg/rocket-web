<script lang="ts">
	import { getI18n } from '#lib/i18n/context.ts';
	import { DropdownMenu } from '#lib/components/common/bits/index.ts';
	import { flyAndScale } from '#lib/utils/transitions/index.ts';
	import { getContext } from 'svelte';

	const i18n = getI18n();

	import Dropdown from '#lib/components/common/Dropdown.svelte';
	import GarbageBin from '#lib/components/icons/GarbageBin.svelte';
	import Pencil from '#lib/components/icons/Pencil.svelte';
	import Tooltip from '#lib/components/common/Tooltip.svelte';
	import Download from '#lib/components/icons/Download.svelte';
	interface Props {
		onclose?: () => void;
		onrename?: () => void;
		onexport?: () => void;
		ondelete?: () => void;
		children?: import('svelte').Snippet;
	}

	let { onclose, onrename, onexport, ondelete, children }: Props = $props();

	let show = $state(false);
</script>

<Dropdown
	bind:show
	onchange={(e) => {
		if (e === false) {
			onclose?.();
		}
	}}
>
	<Tooltip content={$i18n.t('More')}>
		{@render children?.()}
	</Tooltip>

	{#snippet content()}
		<div>
			<DropdownMenu.Content
				class="w-full max-w-[160px] rounded-lg px-1 py-1.5  z-50 bg-white dark:bg-gray-850 dark:text-white shadow-lg"
				sideOffset={-2}
				side="bottom"
				align="start"
				transition={flyAndScale}
			>
				<DropdownMenu.Item
					class="flex gap-2 items-center px-3 py-1.5 text-sm  cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 rounded-md"
					onclick={() => {
						onrename?.();
					}}
				>
					<Pencil strokeWidth="2" />
					<div class="flex items-center">{$i18n.t('Rename')}</div>
				</DropdownMenu.Item>

				<DropdownMenu.Item
					class="flex gap-2 items-center px-3 py-1.5 text-sm  cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 rounded-md"
					onclick={() => {
						onexport?.();
					}}
				>
					<Download strokeWidth="2" />

					<div class="flex items-center">{$i18n.t('Export')}</div>
				</DropdownMenu.Item>

				<DropdownMenu.Item
					class="flex  gap-2  items-center px-3 py-1.5 text-sm  cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 rounded-md"
					onclick={() => {
						ondelete?.();
					}}
				>
					<GarbageBin strokeWidth="2" />
					<div class="flex items-center">{$i18n.t('Delete')}</div>
				</DropdownMenu.Item>
			</DropdownMenu.Content>
		</div>
	{/snippet}
</Dropdown>
